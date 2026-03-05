#!/bin/bash

# Integration Test Runner for PromptShrink Docker Compose
# This script runs the Docker Compose integration tests

set -e

echo "=========================================="
echo "PromptShrink Integration Test Runner"
echo "=========================================="
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running"
    echo "Please start Docker and try again"
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Error: docker-compose is not installed"
    echo "Please install docker-compose and try again"
    exit 1
fi

# Check if pytest is installed
if ! python -c "import pytest" 2>/dev/null; then
    echo "⚠️  Warning: pytest is not installed"
    echo "Installing test dependencies..."
    pip install -r tests/requirements.txt
fi

# Check for port conflicts
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Warning: Port 8000 is already in use"
    echo "Please stop any services using port 8000"
    exit 1
fi

if lsof -Pi :3000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Warning: Port 3000 is already in use"
    echo "Please stop any services using port 3000"
    exit 1
fi

# Clean up any existing containers
echo "🧹 Cleaning up existing containers..."
docker-compose down -v > /dev/null 2>&1 || true

echo ""
echo "🚀 Starting integration tests..."
echo ""

# Run the tests
if pytest tests/test_docker_compose_integration.py -v "$@"; then
    echo ""
    echo "✅ All integration tests passed!"
    exit 0
else
    echo ""
    echo "❌ Some integration tests failed"
    echo ""
    echo "To view service logs:"
    echo "  docker-compose logs backend"
    echo "  docker-compose logs frontend"
    echo ""
    echo "To clean up:"
    echo "  docker-compose down -v"
    exit 1
fi
