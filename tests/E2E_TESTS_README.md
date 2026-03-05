# End-to-End Integration Tests

This directory contains comprehensive end-to-end integration tests for the PromptShrink application.

## Overview

The E2E tests validate the complete compression workflow from frontend to backend, including:

1. **Complete Compression Workflow** - Tests all components working together
2. **Retry Logic** - Tests automatic retry with lower compression levels
3. **Error Propagation** - Tests error handling from provider to frontend
4. **Configuration Hot-Reload** - Tests dynamic configuration updates

## Test Files

### `test_e2e_compression_workflow.py`

Comprehensive end-to-end tests covering:

#### Complete Compression Workflow Tests
- `test_complete_workflow_with_all_components` - Validates all components integrate correctly
- `test_workflow_with_different_content_types` - Tests content detection and skill loading
- `test_workflow_with_different_compression_levels` - Tests all compression levels

#### Retry Logic Tests
- `test_retry_from_aggressive_to_balanced` - Tests downgrade from aggressive to balanced
- `test_retry_from_balanced_to_light` - Tests downgrade from balanced to light
- `test_warning_flag_when_light_fails_validation` - Tests warning flag when no more retries
- `test_maximum_retry_limit` - Tests maximum of 2 retry attempts
- `test_no_retry_when_validation_passes` - Tests no retry when validation passes

#### Error Propagation Tests
- `test_invalid_api_key_error_propagation` - Tests invalid API key error handling
- `test_unsupported_model_error_propagation` - Tests unsupported model error handling
- `test_provider_unavailable_error_propagation` - Tests provider unavailable error handling
- `test_timeout_error_propagation` - Tests timeout error handling
- `test_validation_error_propagation` - Tests input validation error handling
- `test_internal_error_propagation` - Tests internal error handling

#### Configuration Hot-Reload Tests
- `test_pricing_hot_reload_during_compression` - Tests pricing reload during active compression
- `test_skills_hot_reload_during_compression` - Tests skills reload during active compression
- `test_multiple_concurrent_hot_reloads` - Tests concurrent reload operations

#### API Integration Tests
- `test_complete_api_workflow_via_http` - Tests complete workflow via HTTP API
- `test_concurrent_api_requests_with_different_providers` - Tests concurrent requests
- `test_api_workflow_with_retry_logic` - Tests retry logic via API

#### Performance Tests
- `test_compression_completes_within_timeout` - Tests 30-second timeout
- `test_validation_completes_within_timeout` - Tests 10-second timeout

### `test_docker_compose_integration.py`

Docker Compose deployment tests covering:
- Service startup and health checks
- Inter-service communication
- Port mappings and networking
- Volume mounts and configuration

## Running the Tests

### Quick Start

Run all E2E tests:
```bash
./tests/run_e2e_tests.sh
```

### Run Specific Test File

```bash
cd backend
python -m pytest ../tests/test_e2e_compression_workflow.py -v
```

### Run Specific Test Class

```bash
cd backend
python -m pytest ../tests/test_e2e_compression_workflow.py::TestCompleteCompressionWorkflow -v
```

### Run Specific Test

```bash
cd backend
python -m pytest ../tests/test_e2e_compression_workflow.py::TestCompleteCompressionWorkflow::test_complete_workflow_with_all_components -v
```

### Run with Coverage

```bash
cd backend
python -m pytest ../tests/test_e2e_compression_workflow.py --cov=app --cov-report=html
```

## Requirements Validated

These tests validate the following requirements:

- **Requirement 1.1, 1.2, 1.3** - Prompt Compression API
- **Requirement 2.1** - Content Type Detection
- **Requirement 3.3** - Skill-Based Compression
- **Requirement 5.4, 5.5, 5.6** - Semantic Validation and Retry Logic
- **Requirement 7.1, 7.5** - Compression Level Control
- **Requirement 11.1, 11.2, 11.3, 11.5, 11.6** - Error Handling
- **Requirement 12.3, 12.5** - Configuration Hot-Reload
- **Requirement 15.3, 15.4** - API Response Format
- **Requirement 18.1, 18.2, 18.3, 18.4, 18.5** - Compression Retry Logic
- **Requirement 24.3, 24.5** - Async Request Processing

## Test Architecture

### Mocking Strategy

The E2E tests use mocking to avoid real LLM API calls:

1. **Provider Adapters** - Mocked to return predefined responses
2. **Validation Scores** - Mocked to test retry logic
3. **Configuration Files** - Temporary files for hot-reload tests

### Test Isolation

Each test is isolated and independent:
- Tests use temporary configuration files
- Mocks are reset between tests
- No shared state between tests

### Async Testing

Tests use `pytest-asyncio` for async operations:
```python
@pytest.mark.asyncio
async def test_async_operation():
    result = await some_async_function()
    assert result is not None
```

## Common Issues and Solutions

### Issue: Tests fail with "Module not found"

**Solution**: Make sure you're running tests from the backend directory:
```bash
cd backend
python -m pytest ../tests/test_e2e_compression_workflow.py
```

### Issue: Docker Compose tests fail

**Solution**: Ensure Docker is running and you have permissions:
```bash
docker ps  # Check Docker is running
docker-compose --version  # Check Docker Compose is installed
```

### Issue: Async tests hang

**Solution**: Check for missing `await` keywords or infinite loops in async code.

### Issue: Hot-reload tests fail

**Solution**: Ensure temporary files are being cleaned up properly. Check file permissions.

## Adding New E2E Tests

To add new E2E tests:

1. Create a new test class in `test_e2e_compression_workflow.py`
2. Use descriptive test names that explain what is being tested
3. Add docstrings with requirements being validated
4. Use appropriate mocking to avoid real API calls
5. Ensure tests are isolated and independent

Example:
```python
class TestNewFeature:
    """Test new feature end-to-end."""

    @pytest.mark.asyncio
    async def test_new_feature_workflow(self):
        """
        Test new feature complete workflow.
        
        Validates:
        - Feature works end-to-end
        - All components integrate correctly
        
        Requirements: X.X
        """
        # Test implementation
        pass
```

## CI/CD Integration

These tests can be integrated into CI/CD pipelines:

### GitHub Actions Example

```yaml
name: E2E Tests

on: [push, pull_request]

jobs:
  e2e-tests:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd backend
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov
    
    - name: Run E2E tests
      run: |
        cd backend
        python -m pytest ../tests/test_e2e_compression_workflow.py -v --cov=app
```

## Performance Benchmarks

Expected test execution times:

- Complete workflow tests: ~1-2 seconds each
- Retry logic tests: ~1-2 seconds each
- Error propagation tests: ~0.5-1 second each
- Hot-reload tests: ~2-3 seconds each
- Docker Compose tests: ~2-3 minutes (includes container startup)

Total execution time (without Docker): ~30-60 seconds

## Maintenance

### Regular Updates

- Update tests when requirements change
- Add tests for new features
- Update mocks when provider APIs change
- Review and update timeout values

### Test Coverage Goals

- Maintain >90% code coverage for core components
- Ensure all critical paths are tested
- Test both success and failure scenarios
- Test edge cases and boundary conditions

## Support

For issues or questions about E2E tests:

1. Check this README for common issues
2. Review test output for specific error messages
3. Check test logs for detailed information
4. Consult the main project README for setup instructions
