"""
Unified Query Executor

Provides a Python interface to the unified query API for executing PPL queries.
Uses the existing Py4J gateway infrastructure to communicate with the Java-based
UnifiedQueryBridge.
"""

from py4j.java_gateway import JavaGateway, GatewayParameters
from rich.console import Console
from .sql_library_manager import sql_library_manager

# Create a console instance for rich formatting
console = Console()


class UnifiedQueryExecutor:
    """
    Executor for PPL queries using the unified query API.
    
    This class provides a simplified interface for executing PPL queries through
    the unified query compiler API, which handles query planning, transpilation,
    and execution using the Calcite-based query engine.
    """

    def __init__(self, host, port, protocol="http", username=None, password=None, gateway_port=25333):
        """
        Initialize the unified query executor.
        
        Args:
            host: OpenSearch host (e.g., "localhost")
            port: OpenSearch port (e.g., 9200)
            protocol: Protocol to use ("http" or "https")
            username: Username for authentication (optional)
            password: Password for authentication (optional)
            gateway_port: Port for the Py4J gateway (default: 25333)
        """
        self.host = host
        self.port = port
        self.protocol = protocol
        self.username = username
        self.password = password
        self.gateway_port = gateway_port
        
        self.gateway = None
        self.bridge = None
        self.initialized = False
        self.error_message = None

    def _connect_gateway(self):
        """
        Connect to the Java gateway.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            # Start the SQL Library server if it's not already running
            if not sql_library_manager.started:
                if not sql_library_manager.start():
                    self.error_message = "Failed to start SQL Library gateway"
                    return False

            # Connect to the gateway
            self.gateway = JavaGateway(
                gateway_parameters=GatewayParameters(port=self.gateway_port)
            )
            return True
            
        except Exception as e:
            self.error_message = f"Failed to connect to gateway: {str(e)}"
            return False

    def initialize(self):
        """
        Initialize the unified query bridge with OpenSearch connection.
        
        Returns:
            bool: True if initialization successful, False otherwise
        """
        if self.initialized:
            return True

        try:
            # Connect to the gateway
            if not self._connect_gateway():
                return False

            # Create UnifiedQueryBridge instance via Py4J
            self.bridge = self.gateway.jvm.UnifiedQueryBridge()
            
            # Initialize the bridge with OpenSearch connection parameters
            success = self.bridge.initialize(
                self.host,
                self.port,
                self.protocol,
                self.username,
                self.password
            )
            
            if not success:
                self.error_message = "UnifiedQueryBridge initialization failed"
                return False

            self.initialized = True
            return True
            
        except Exception as e:
            self.error_message = f"Failed to initialize unified query executor: {str(e)}"
            return False

    def execute_ppl(self, query):
        """
        Execute a PPL query using the unified query API.
        
        Args:
            query: The PPL query string to execute
            
        Returns:
            List[Dict]: List of dictionaries representing result rows, where each
                       dictionary contains column name to value mappings.
                       Returns None if execution fails.
        """
        if not self.initialized:
            if not self.initialize():
                console.print(
                    f"[bold red]ERROR:[/bold red] [red]{self.error_message}[/red]"
                )
                return None

        try:
            # Execute query through the Java bridge
            java_results = self.bridge.executeQuery(query)
            
            # Convert Java List<Map<String, Object>> to Python list of dicts
            results = []
            for java_row in java_results:
                # Convert Java Map to Python dict
                row = {}
                for key in java_row.keySet():
                    value = java_row.get(key)
                    # Convert Java objects to Python types
                    row[key] = self._convert_java_value(value)
                results.append(row)
            
            return results
            
        except Exception as e:
            self.error_message = f"Query execution failed: {str(e)}"
            console.print(
                f"[bold red]ERROR:[/bold red] [red]{self.error_message}[/red]"
            )
            return None

    def _convert_java_value(self, value):
        """
        Convert Java objects to Python types.
        
        Args:
            value: Java object to convert
            
        Returns:
            Python equivalent of the Java value
        """
        if value is None:
            return None
        
        # Handle common Java types
        # Py4J automatically converts most primitives, but we handle special cases
        try:
            # Check if it's a Java collection
            if hasattr(value, 'iterator'):
                # Convert Java collections to Python lists
                return [self._convert_java_value(item) for item in value]
            
            # For most cases, Py4J handles the conversion automatically
            return value
            
        except Exception:
            # If conversion fails, return as-is
            return value

    def close(self):
        """
        Clean up resources and close connections.
        """
        if self.bridge:
            try:
                self.bridge.close()
            except Exception as e:
                console.print(
                    f"[yellow]Warning: Error closing bridge: {str(e)}[/yellow]"
                )
        
        self.bridge = None
        self.gateway = None
        self.initialized = False
