# Docker Compose Integration Tests

This directory contains integration tests for the PromptShrink Docker Compose deployment.

## Overview

The integration tests verify that:
- Services start correctly with `docker-compose up`
- Inter-service communication works between frontend and backend
- Health check endpoint responds correctly
- Frontend can reach backend API
- Port mappings are configured correctly
- Environment variables are set properly
- Service dependencies work as expected
- Docker networking is configured correctly

## Requirements

- Docker and Docker Compose installed
- Python 3.11+ with pytest and requests libraries
- No services running on ports 8000 (backend) or 3000 (frontend)

## Installation

Install test dependencies:

```bash
pip install pytest requests
```

## Running the Tests

### Run all integration tests:

```bash
pytest tests/test_docker_compose_integration.py -v
```

### Run specific test classes:

```bash
# Test service startup
pytest tests/test_docker_compose_integration.py::TestDockerComposeStartup -v

# Test health check endpoint
pytest tests/test_docker_compose_integration.py::TestHealthCheckEndpoint -v

# Test inter-service communication
pytest tests/test_docker_compose_integration.py::TestInterServiceCommunication -v
```

### Run with detailed output:

```bash
pytest tests/test_docker_compose_integration.py -v -s
```

### Run quick verification test only:

```bash
pytest tests/test_docker_compose_integration.py::test_quick_docker_compose_check -v
```

## Test Structure

### DockerComposeManager

Helper class that manages the Docker Compose lifecycle:
- `start_services()`: Starts services with `docker-compose up -d --build`
- `wait_for_health()`: Waits for backend to become healthy
- `stop_services()`: Stops and removes services with `docker-compose down -v`
- `get_service_logs()`: Retrieves logs from a specific service

### Test Classes

1. **TestDockerComposeStartup**: Verifies services start correctly
2. **TestHealthCheckEndpoint**: Tests the `/health` endpoint
3. **TestInterServiceCommunication**: Tests frontend-backend communication
4. **TestDockerComposeConfiguration**: Validates configuration settings
5. **TestServiceDependencies**: Tests service dependency ordering
6. **TestDockerComposeNetworking**: Validates Docker network setup

## Test Execution Flow

1. **Setup** (module-scoped fixture):
   - Starts Docker Compose services
   - Waits for backend health check to pass
   - Waits for frontend to be ready

2. **Test Execution**:
   - Runs all test cases
   - Services remain running between tests

3. **Teardown**:
   - Stops and removes all services
   - Cleans up volumes

## Timeouts

- Service startup: 180 seconds
- Health check wait: 120 seconds (40 attempts × 3 seconds)
- Individual HTTP requests: 5-10 seconds
- Service shutdown: 60 seconds

## Troubleshooting

### Services fail to start

Check Docker logs:
```bash
docker-compose logs backend
docker-compose logs frontend
```

### Port conflicts

Ensure ports 8000 and 3000 are not in use:
```bash
lsof -i :8000
lsof -i :3000
```

### Health check timeout

Increase wait time in the fixture or check backend logs:
```bash
docker-compose logs backend
```

### Tests fail intermittently

- Increase delays in `wait_for_health()` method
- Check system resources (CPU, memory, disk)
- Ensure Docker has sufficient resources allocated

### Clean up after failed tests

If tests fail and services are still running:
```bash
docker-compose down -v
```

## CI/CD Integration

To run these tests in CI/CD pipelines:

```bash
# Install dependencies
pip install pytest requests

# Run tests with timeout
timeout 300 pytest tests/test_docker_compose_integration.py -v

# Clean up
docker-compose down -v
```

## Notes

- Tests use module-scoped fixtures to avoid restarting services for each test
- Services are automatically cleaned up after all tests complete
- Tests verify both functional and performance requirements
- CORS headers are checked to ensure frontend-backend communication works
- Health check performance is validated (< 100ms requirement)

## Requirements Validated

These tests validate the following requirements:
- **10.3**: Docker Compose orchestration
- **10.4**: Services start with docker-compose up
- **10.5**: Frontend accessible via browser
- **20.1**: Health check endpoint exists
- **20.2**: Health check returns 200
- **20.3**: Health check returns correct JSON format
- **20.4**: Health check responds within 100ms
- **22.5**: CORS headers present in responses
