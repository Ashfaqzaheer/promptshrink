#!/bin/bash
# End-to-End Integration Test Runner
# 
# This script runs all end-to-end integration tests for PromptShrink
# including complete workflow tests, retry logic tests, error propagation tests,
# and configuration hot-reload tests.

set -e  # Exit on error

echo "========================================="
echo "PromptShrink E2E Integration Tests"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the correct directory
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}Error: docker-compose.yml not found. Please run from project root.${NC}"
    exit 1
fi

# Function to run tests
run_tests() {
    local test_file=$1
    local test_name=$2
    
    echo -e "${YELLOW}Running: ${test_name}${NC}"
    echo "----------------------------------------"
    
    if cd backend && python -m pytest "../${test_file}" -v -s; then
        echo -e "${GREEN}✓ ${test_name} passed${NC}"
        echo ""
        return 0
    else
        echo -e "${RED}✗ ${test_name} failed${NC}"
        echo ""
        return 1
    fi
}

# Track test results
FAILED_TESTS=()

# Run E2E compression workflow tests
if ! run_tests "tests/test_e2e_compression_workflow.py" "E2E Compression Workflow Tests"; then
    FAILED_TESTS+=("E2E Compression Workflow Tests")
fi

# Run Docker Compose integration tests (optional, requires Docker)
echo -e "${YELLOW}Docker Compose Integration Tests (optional)${NC}"
echo "----------------------------------------"
echo "These tests require Docker and will start/stop containers."
read -p "Run Docker Compose tests? (y/n) " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    if ! run_tests "tests/test_docker_compose_integration.py" "Docker Compose Integration Tests"; then
        FAILED_TESTS+=("Docker Compose Integration Tests")
    fi
else
    echo "Skipping Docker Compose tests"
    echo ""
fi

# Summary
echo "========================================="
echo "Test Summary"
echo "========================================="

if [ ${#FAILED_TESTS[@]} -eq 0 ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}Failed tests:${NC}"
    for test in "${FAILED_TESTS[@]}"; do
        echo -e "${RED}  - ${test}${NC}"
    done
    exit 1
fi
