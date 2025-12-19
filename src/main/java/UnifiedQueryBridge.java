/*
 * Copyright OpenSearch Contributors
 * SPDX-License-Identifier: Apache-2.0
 */

import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.ResultSetMetaData;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.apache.calcite.rel.RelNode;
import org.apache.calcite.schema.Table;
import org.apache.calcite.schema.impl.AbstractSchema;
import org.apache.hc.client5.http.auth.AuthScope;
import org.apache.hc.client5.http.auth.UsernamePasswordCredentials;
import org.apache.hc.client5.http.impl.auth.BasicCredentialsProvider;
import org.apache.hc.core5.http.HttpHost;
import org.opensearch.client.RestClient;
import org.opensearch.client.RestClientBuilder;
import org.opensearch.client.RestHighLevelClient;
import org.opensearch.sql.api.UnifiedQueryContext;
import org.opensearch.sql.api.UnifiedQueryPlanner;
import org.opensearch.sql.api.compiler.UnifiedQueryCompiler;
import org.opensearch.sql.common.setting.Settings;
import org.opensearch.sql.executor.QueryType;
import org.opensearch.common.unit.TimeValue;
import org.opensearch.sql.opensearch.client.OpenSearchClient;
import org.opensearch.sql.opensearch.client.OpenSearchRestClient;
import org.opensearch.sql.opensearch.storage.OpenSearchIndex;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Java bridge component that provides a simplified interface for executing PPL queries using the
 * unified query API. This class is designed to be called from Python via Py4J, providing a clean
 * integration point between the CLI's Python code and the Java-based unified query engine.
 */
public class UnifiedQueryBridge {
  private static final Logger logger = LoggerFactory.getLogger(UnifiedQueryBridge.class);

  private UnifiedQueryContext context;
  private UnifiedQueryPlanner planner;
  private UnifiedQueryCompiler compiler;
  private RestHighLevelClient restClient;

  /**
   * Initializes the unified query bridge with connection to OpenSearch.
   *
   * @param host OpenSearch host (e.g., "localhost")
   * @param port OpenSearch port (e.g., 9200)
   * @param protocol Protocol to use ("http" or "https")
   * @param username Username for authentication (can be null)
   * @param password Password for authentication (can be null)
   * @return true if initialization succeeded, false otherwise
   */
  public boolean initialize(
      String host, int port, String protocol, String username, String password) {
    try {
      logger.info(
          "Initializing UnifiedQueryBridge with {}://{}:{}", protocol, host, port);

      // Create REST client for OpenSearch
      boolean useHttps = "https".equalsIgnoreCase(protocol);
      HttpHost httpHost = new HttpHost(useHttps ? "https" : "http", host, port);
      RestClientBuilder builder = RestClient.builder(httpHost);

      // Add authentication if provided
      if (username != null && password != null) {
        BasicCredentialsProvider credentialsProvider = new BasicCredentialsProvider();
        credentialsProvider.setCredentials(
            new AuthScope(httpHost),
            new UsernamePasswordCredentials(username, password.toCharArray()));
        builder.setHttpClientConfigCallback(
            httpClientBuilder ->
                httpClientBuilder.setDefaultCredentialsProvider(credentialsProvider));
      }

      restClient = new RestHighLevelClient(builder);

      // Create UnifiedQueryContext with OpenSearch schema
      String catalogName = "opensearch";
      context =
          UnifiedQueryContext.builder()
              .language(QueryType.PPL)
              .catalog(catalogName, createDynamicSchema())
              .defaultNamespace(catalogName)
              .setting("plugins.query.size_limit", 200)
              .setting("plugins.query.buckets", 1000)
              .setting("search.max_buckets", 65535)
              .setting("plugins.query.field_type_tolerance", true)
              .setting("plugins.sql.cursor.keep_alive", TimeValue.timeValueMinutes(1))  // Required for cursor-based pagination
              .setting("plugins.calcite.enabled", true)
              .setting("plugins.calcite.pushdown.enabled", false)  // Disable pushdown for compatibility with OpenSearch clusters without Calcite expression engine
              .setting("plugins.calcite.pushdown.rowcount.estimation.factor", 0.9)
              .build();

      // Initialize planner and compiler
      planner = new UnifiedQueryPlanner(context);
      compiler = new UnifiedQueryCompiler(context);

      logger.info("UnifiedQueryBridge initialized successfully");
      return true;

    } catch (Exception e) {
      logger.error("Failed to initialize UnifiedQueryBridge", e);
      return false;
    }
  }

  /**
   * Executes a PPL query using the unified query API.
   *
   * @param pplQuery The PPL query string to execute
   * @return List of maps representing the result rows, where each map contains column name to
   *     value mappings
   * @throws Exception if query execution fails
   */
  public List<Map<String, Object>> executeQuery(String pplQuery) throws Exception {
    logger.info("========================================");
    logger.info("UNIFIED QUERY API: Executing PPL query: {}", pplQuery);
    logger.info("========================================");

    try {
      // Plan the query (convert PPL to Calcite logical plan)
      logger.info("Step 1: Planning query using UnifiedQueryPlanner...");
      RelNode logicalPlan = planner.plan(pplQuery);
      
      // Log the Calcite logical plan to prove unified API is being used
      logger.info("Step 2: Calcite Logical Plan (RelNode) generated:");
      logger.info("----------------------------------------");
      logger.info("Plan: {}", logicalPlan.explain());
      logger.info("----------------------------------------");
      logger.info("Plan type: {}", logicalPlan.getClass().getName());
      logger.info("Row type: {}", logicalPlan.getRowType());

      // Compile the logical plan to a PreparedStatement
      logger.info("Step 3: Compiling logical plan using UnifiedQueryCompiler...");
      try (PreparedStatement statement = compiler.compile(logicalPlan)) {
        logger.info("Step 4: Executing compiled query via JDBC...");
        
        // Execute the query
        ResultSet resultSet = statement.executeQuery();

        // Convert ResultSet to List<Map<String, Object>>
        logger.info("Step 5: Converting ResultSet to List<Map>...");
        List<Map<String, Object>> results = convertResultSetToList(resultSet);

        logger.info("========================================");
        logger.info("UNIFIED QUERY API: Query executed successfully!");
        logger.info("Returned {} rows", results.size());
        logger.info("========================================");
        return results;
      }

    } catch (Exception e) {
      logger.error("========================================");
      logger.error("UNIFIED QUERY API: Failed to execute query: {}", pplQuery, e);
      logger.error("========================================");
      throw new Exception("Query execution failed: " + e.getMessage(), e);
    }
  }

  /**
   * Converts a JDBC ResultSet to a List of Maps for easy consumption by Python.
   *
   * @param resultSet The JDBC ResultSet to convert
   * @return List of maps where each map represents a row with column names as keys
   * @throws Exception if conversion fails
   */
  private List<Map<String, Object>> convertResultSetToList(ResultSet resultSet) throws Exception {
    List<Map<String, Object>> results = new ArrayList<>();
    ResultSetMetaData metaData = resultSet.getMetaData();
    int columnCount = metaData.getColumnCount();

    while (resultSet.next()) {
      Map<String, Object> row = new HashMap<>();
      for (int i = 1; i <= columnCount; i++) {
        String columnName = metaData.getColumnName(i);
        Object value = resultSet.getObject(i);
        row.put(columnName, value);
      }
      results.add(row);
    }

    return results;
  }

  /**
   * Creates a dynamic schema that creates OpenSearchIndex on-demand for any table name. This
   * allows querying any index without pre-registering it.
   *
   * @return AbstractSchema that dynamically creates OpenSearchIndex instances
   */
  private AbstractSchema createDynamicSchema() {
    return new AbstractSchema() {
      private final OpenSearchClient osClient = new OpenSearchRestClient(restClient);

      @Override
      protected Map<String, Table> getTableMap() {
        return new HashMap<>() {
          @Override
          public Table get(Object key) {
            if (!super.containsKey(key)) {
              String indexName = (String) key;
              super.put(indexName, new OpenSearchIndex(osClient, context.getSettings(), indexName));
            }
            return super.get(key);
          }
        };
      }
    };
  }

  /**
   * Closes the REST client and releases resources.
   */
  public void close() {
    if (restClient != null) {
      try {
        restClient.close();
        logger.info("UnifiedQueryBridge closed successfully");
      } catch (Exception e) {
        logger.error("Error closing REST client", e);
      }
    }
  }
}
