#!/bin/bash

# Test script for end-to-end integration testing
# This script tests the CLI with unified API integration

set -e

echo "=========================================="
echo "CLI Unified API Integration Test"
echo "=========================================="
echo ""

# Activate virtual environment
cd "$(dirname "$0")"
source venv/bin/activate

echo "1. Testing simple PPL query with head command..."
echo "Query: source=accounts | head 5"
echo ""
opensearchsql -e http://localhost:9200 -q "source=accounts | head 5"
echo ""
echo "✓ Test 1 passed"
echo ""

echo "2. Testing PPL query with fields selection..."
echo "Query: source=accounts | fields account_number, firstname, lastname | head 3"
echo ""
opensearchsql -e http://localhost:9200 -q "source=accounts | fields account_number, firstname, lastname | head 3"
echo ""
echo "✓ Test 2 passed"
echo ""

echo "3. Testing PPL query with where clause..."
echo "Query: source=accounts | where age > 30 | head 5"
echo ""
opensearchsql -e http://localhost:9200 -q "source=accounts | where age > 30 | head 5"
echo ""
echo "✓ Test 3 passed"
echo ""

echo "4. Testing JSON output format..."
echo "Query: source=accounts | head 2"
echo ""
opensearchsql -e http://localhost:9200 -f json -q "source=accounts | head 2"
echo ""
echo "✓ Test 4 passed"
echo ""

echo "5. Testing CSV output format..."
echo "Query: source=accounts | fields account_number, firstname | head 3"
echo ""
opensearchsql -e http://localhost:9200 -f csv -q "source=accounts | fields account_number, firstname | head 3"
echo ""
echo "✓ Test 5 passed"
echo ""

echo "=========================================="
echo "All tests passed successfully!"
echo "=========================================="
