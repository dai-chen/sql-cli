#!/usr/bin/env python3
"""
Test script to verify UnifiedQueryBridge accessibility via Py4J gateway.

This script demonstrates how the UnifiedQueryBridge class can be accessed
from Python using the existing gateway infrastructure.

NOTE: This is a demonstration script. It requires:
1. The shadowJar to be built: ./gradlew shadowJar
2. The gateway server to be running
3. An OpenSearch cluster at localhost:9200
"""

from py4j.java_gateway import JavaGateway, GatewayParameters


def test_unified_query_bridge_access():
    """
    Demonstrates accessing UnifiedQueryBridge via the Py4J gateway.
    """
    print("=" * 80)
    print("Testing UnifiedQueryBridge Accessibility via Py4J Gateway")
    print("=" * 80)
    
    try:
        # Connect to the gateway (assumes gateway is already running)
        print("\n1. Connecting to Py4J gateway on port 25333...")
        gateway = JavaGateway(gateway_parameters=GatewayParameters(port=25333))
        print("   ✓ Connected to gateway")
        
        # Access the UnifiedQueryBridge class from the JVM
        print("\n2. Accessing UnifiedQueryBridge class from JVM...")
        bridge_class = gateway.jvm.UnifiedQueryBridge
        print(f"   ✓ UnifiedQueryBridge class accessible: {bridge_class}")
        
        # Create an instance of UnifiedQueryBridge
        print("\n3. Creating UnifiedQueryBridge instance...")
        bridge = bridge_class()
        print(f"   ✓ UnifiedQueryBridge instance created: {bridge}")
        
        # Initialize the bridge (this would connect to OpenSearch)
        print("\n4. Initializing bridge with OpenSearch connection...")
        print("   (This would connect to localhost:9200)")
        # Uncomment to actually initialize:
        # success = bridge.initialize("localhost", 9200, "http", None, None)
        # print(f"   ✓ Initialization {'succeeded' if success else 'failed'}")
        
        print("\n5. Bridge methods available:")
        # List available methods
        methods = [m for m in dir(bridge) if not m.startswith('_')]
        for method in methods[:10]:  # Show first 10 methods
            print(f"   - {method}")
        
        print("\n" + "=" * 80)
        print("SUCCESS: UnifiedQueryBridge is accessible via Py4J gateway!")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("\nNote: This test requires:")
        print("  1. Gateway server to be running (java -jar opensearchsqlcli-all.jar Gateway)")
        print("  2. UnifiedQueryBridge class to be in the JAR")
        print("  3. Port 25333 to be available")
        return False


def test_existing_gateway_entry_point():
    """
    Demonstrates accessing the existing Gateway entry point.
    """
    print("\n" + "=" * 80)
    print("Testing Existing Gateway Entry Point")
    print("=" * 80)
    
    try:
        # Connect to the gateway
        print("\n1. Connecting to gateway...")
        gateway = JavaGateway(gateway_parameters=GatewayParameters(port=25333))
        print("   ✓ Connected")
        
        # Access the entry point (Gateway instance)
        print("\n2. Accessing Gateway entry point...")
        entry_point = gateway.entry_point
        print(f"   ✓ Entry point accessible: {entry_point}")
        
        # List available methods on the entry point
        print("\n3. Gateway entry point methods:")
        methods = [m for m in dir(entry_point) if not m.startswith('_')]
        for method in methods[:10]:
            print(f"   - {method}")
        
        print("\n" + "=" * 80)
        print("SUCCESS: Gateway entry point is accessible!")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        return False


if __name__ == "__main__":
    print("\nPy4J Gateway Access Verification")
    print("=" * 80)
    print("\nThis script verifies that the UnifiedQueryBridge class")
    print("will be accessible from Python via the Py4J gateway.")
    print("\nPrerequisites:")
    print("  - Gateway server must be running")
    print("  - shadowJar must be built with UnifiedQueryBridge")
    print("=" * 80)
    
    # Test existing gateway entry point
    test_existing_gateway_entry_point()
    
    # Test UnifiedQueryBridge access
    test_unified_query_bridge_access()
    
    print("\n" + "=" * 80)
    print("Verification Complete")
    print("=" * 80)
