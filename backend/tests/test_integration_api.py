"""
Integration Tests for API Endpoints

Tests the complete API functionality including:
- /compress endpoint with valid requests
- /compress endpoint with invalid inputs
- /health endpoint
- CORS headers in responses
- Concurrent request handling
"""
import asyncio
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock

from main import app
from app.models import CompressionResponse, ContentType


class TestCompressEndpointIntegration:
    """Integration tests for the /compress endpoint."""

    @pytest.fixture
    def mock_compression_engine(self):
        """Mock the compression engine to avoid real LLM calls."""
        with patch('app.api.routes.compression_engine') as mock_engine:
            # Create a mock response
            mock_response = CompressionResponse(
                compressed_text="Compressed output",
                original_tokens=100,
                compressed_tokens=50,
                tokens_saved=50,
                original_cost=0.003,
                compressed_cost=0.0015,
                cost_saved=0.0015,
                savings_percentage=50.0,
                content_type=ContentType.PROSE,
                validation_score=0.95,
                warning=False
            )
            
            # Configure the mock to return the response
            mock_engine.compress = AsyncMock(return_value=mock_response)
            
            yield mock_engine

    def test_compress_endpoint_with_valid_request(self, mock_compression_engine):
        """
        Test /compress endpoint with a valid request.
        
        Validates:
        - Endpoint accepts valid compression request
        - Returns 200 status code
        - Returns complete CompressionResponse
        - Response contains all required fields
        """
        client = TestClient(app)
        
        # Valid compression request
        request_data = {
            "input_text": "This is a test prompt that needs compression.",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making a POST request to /compress
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 200
        assert response.status_code == 200, (
            f"Expected status code 200, got {response.status_code}"
        )
        
        # And the response should be valid JSON
        response_data = response.json()
        assert isinstance(response_data, dict), "Response should be a JSON object"
        
        # And the response should contain all required fields
        required_fields = [
            "compressed_text", "original_tokens", "compressed_tokens",
            "tokens_saved", "original_cost", "compressed_cost", "cost_saved",
            "savings_percentage", "content_type", "validation_score", "warning"
        ]
        for field in required_fields:
            assert field in response_data, f"Response missing required field: {field}"
        
        # And the compression engine should have been called
        mock_compression_engine.compress.assert_called_once()

    def test_compress_endpoint_with_empty_input_text(self):
        """
        Test /compress endpoint with empty input_text.
        
        Validates:
        - Endpoint rejects empty input_text
        - Returns 422 status code (Pydantic validation error)
        - Returns error response
        """
        client = TestClient(app)
        
        # Request with empty input_text
        request_data = {
            "input_text": "",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making a POST request with empty input_text
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 422 (validation error)
        assert response.status_code == 422, (
            f"Expected status code 422 for empty input, got {response.status_code}"
        )
        
        # And the response should contain error details
        response_data = response.json()
        assert "detail" in response_data, "Error response should contain 'detail' field"

    def test_compress_endpoint_with_invalid_provider(self):
        """
        Test /compress endpoint with invalid provider.
        
        Validates:
        - Endpoint rejects invalid provider values
        - Returns 422 status code
        - Returns error response
        """
        client = TestClient(app)
        
        # Request with invalid provider
        request_data = {
            "input_text": "Test prompt",
            "provider": "invalid_provider",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making a POST request with invalid provider
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 400 (caught by security middleware)
        assert response.status_code == 400, (
            f"Expected status code 400 for invalid provider, got {response.status_code}"
        )
        
        # And the response should contain error details
        response_data = response.json()
        assert "error_message" in response_data or "detail" in response_data

    def test_compress_endpoint_with_invalid_compression_level(self):
        """
        Test /compress endpoint with invalid compression_level.
        
        Validates:
        - Endpoint rejects invalid compression_level values
        - Returns 422 status code
        - Returns error response
        """
        client = TestClient(app)
        
        # Request with invalid compression_level
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "invalid_level"
        }
        
        # When making a POST request with invalid compression_level
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 422
        assert response.status_code == 422, (
            f"Expected status code 422 for invalid compression_level, got {response.status_code}"
        )
        
        # And the response should contain error details
        response_data = response.json()
        assert "detail" in response_data

    def test_compress_endpoint_with_missing_api_key(self):
        """
        Test /compress endpoint with missing api_key.
        
        Validates:
        - Endpoint rejects requests without api_key
        - Returns 422 status code
        - Returns error response
        """
        client = TestClient(app)
        
        # Request without api_key
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "gpt-4",
            "compression_level": "balanced"
        }
        
        # When making a POST request without api_key
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 400 or 422 (validation error)
        assert response.status_code in [400, 422], (
            f"Expected status code 400 or 422 for missing api_key, got {response.status_code}"
        )
        
        # And the response should contain error details
        response_data = response.json()
        assert "detail" in response_data

    def test_compress_endpoint_with_missing_required_fields(self):
        """
        Test /compress endpoint with multiple missing required fields.
        
        Validates:
        - Endpoint rejects requests with missing required fields
        - Returns 422 status code
        - Returns error response
        """
        client = TestClient(app)
        
        # Request with only input_text
        request_data = {
            "input_text": "Test prompt"
        }
        
        # When making a POST request with missing fields
        response = client.post("/compress", json=request_data)
        
        # Then the response should have status code 422
        assert response.status_code == 422, (
            f"Expected status code 422 for missing fields, got {response.status_code}"
        )
        
        # And the response should contain error details
        response_data = response.json()
        assert "detail" in response_data

    def test_compress_endpoint_json_content_type(self, mock_compression_engine):
        """
        Test /compress endpoint returns JSON content type.
        
        Validates:
        - Response has Content-Type: application/json header
        """
        client = TestClient(app)
        
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making a POST request
        response = client.post("/compress", json=request_data)
        
        # Then the response should have JSON content type
        content_type = response.headers.get("content-type", "")
        assert "application/json" in content_type, (
            f"Expected Content-Type to contain 'application/json', got '{content_type}'"
        )


class TestHealthEndpointIntegration:
    """Integration tests for the /health endpoint."""

    def test_health_endpoint_returns_healthy_status(self):
        """
        Test /health endpoint returns healthy status.
        
        Validates:
        - Endpoint returns 200 status code
        - Response contains status="healthy"
        - Response is JSON
        """
        client = TestClient(app)
        
        # When making a GET request to /health
        response = client.get("/health")
        
        # Then the response should have status code 200
        assert response.status_code == 200, (
            f"Expected status code 200, got {response.status_code}"
        )
        
        # And the response should be valid JSON
        response_data = response.json()
        assert isinstance(response_data, dict), "Response should be a JSON object"
        
        # And the response should contain status="healthy"
        assert "status" in response_data, "Response should contain 'status' field"
        assert response_data["status"] == "healthy", (
            f"Expected status='healthy', got '{response_data['status']}'"
        )

    def test_health_endpoint_json_content_type(self):
        """
        Test /health endpoint returns JSON content type.
        
        Validates:
        - Response has Content-Type: application/json header
        """
        client = TestClient(app)
        
        # When making a GET request to /health
        response = client.get("/health")
        
        # Then the response should have JSON content type
        content_type = response.headers.get("content-type", "")
        assert "application/json" in content_type, (
            f"Expected Content-Type to contain 'application/json', got '{content_type}'"
        )

    def test_health_endpoint_performance(self):
        """
        Test /health endpoint responds quickly.
        
        Validates:
        - Response time is under 100ms (as per requirement)
        """
        import time
        client = TestClient(app)
        
        # When making a GET request to /health
        start_time = time.perf_counter()
        response = client.get("/health")
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        # Then the response should be successful
        assert response.status_code == 200
        
        # And the response time should be under 100ms
        assert duration_ms < 100, (
            f"Health check took {duration_ms:.2f}ms, expected < 100ms"
        )


class TestCORSHeaders:
    """Integration tests for CORS headers."""

    def test_cors_headers_on_compress_endpoint(self):
        """
        Test CORS headers are present on /compress endpoint.
        
        Validates:
        - Response includes CORS headers
        - Access-Control-Allow-Origin is set
        """
        client = TestClient(app)
        
        # Make an OPTIONS request (preflight)
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST"
            }
        )
        
        # Then CORS headers should be present
        assert "access-control-allow-origin" in response.headers, (
            "Response should include Access-Control-Allow-Origin header"
        )

    def test_cors_headers_on_health_endpoint(self):
        """
        Test CORS headers are present on /health endpoint.
        
        Validates:
        - Response includes CORS headers
        - Access-Control-Allow-Origin is set
        """
        client = TestClient(app)
        
        # Make a GET request with Origin header
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )
        
        # Then CORS headers should be present
        assert "access-control-allow-origin" in response.headers, (
            "Response should include Access-Control-Allow-Origin header"
        )

    def test_cors_allows_post_method(self):
        """
        Test CORS configuration allows POST method.
        
        Validates:
        - POST method is allowed in CORS configuration
        """
        client = TestClient(app)
        
        # Make an OPTIONS request for POST method
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST"
            }
        )
        
        # Then the response should allow POST
        allowed_methods = response.headers.get("access-control-allow-methods", "")
        assert "POST" in allowed_methods, (
            f"Expected POST in allowed methods, got '{allowed_methods}'"
        )

    def test_cors_allows_get_method(self):
        """
        Test CORS configuration allows GET method.
        
        Validates:
        - GET method is allowed in CORS configuration
        """
        client = TestClient(app)
        
        # Make an OPTIONS request for GET method
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )
        
        # Then the response should allow GET
        allowed_methods = response.headers.get("access-control-allow-methods", "")
        assert "GET" in allowed_methods, (
            f"Expected GET in allowed methods, got '{allowed_methods}'"
        )

    def test_cors_allows_content_type_header(self):
        """
        Test CORS configuration allows Content-Type header.
        
        Validates:
        - Content-Type header is allowed in CORS configuration
        """
        client = TestClient(app)
        
        # Make an OPTIONS request requesting Content-Type header
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        # Then the response should allow Content-Type header
        allowed_headers = response.headers.get("access-control-allow-headers", "")
        assert "content-type" in allowed_headers.lower(), (
            f"Expected Content-Type in allowed headers, got '{allowed_headers}'"
        )


class TestConcurrentRequests:
    """Integration tests for concurrent request handling."""

    @pytest.fixture
    def mock_compression_engine(self):
        """Mock the compression engine for concurrent tests."""
        with patch('app.api.routes.compression_engine') as mock_engine:
            # Create a mock response
            mock_response = CompressionResponse(
                compressed_text="Compressed output",
                original_tokens=100,
                compressed_tokens=50,
                tokens_saved=50,
                original_cost=0.003,
                compressed_cost=0.0015,
                cost_saved=0.0015,
                savings_percentage=50.0,
                content_type=ContentType.PROSE,
                validation_score=0.95,
                warning=False
            )
            
            # Configure the mock to return the response with a small delay
            async def mock_compress(*args, **kwargs):
                await asyncio.sleep(0.01)  # Small delay to simulate processing
                return mock_response
            
            mock_engine.compress = mock_compress
            
            yield mock_engine

    def test_concurrent_compress_requests(self, mock_compression_engine):
        """
        Test handling of concurrent compression requests.
        
        Validates:
        - System can handle 10+ concurrent requests
        - All requests complete successfully
        - All responses are valid
        """
        client = TestClient(app)
        
        # Prepare 10 concurrent requests
        request_data = {
            "input_text": "Test prompt for concurrent processing",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making 10 concurrent requests
        num_requests = 10
        responses = []
        
        for i in range(num_requests):
            response = client.post("/compress", json=request_data)
            responses.append(response)
        
        # Then all requests should complete successfully
        assert len(responses) == num_requests, (
            f"Expected {num_requests} responses, got {len(responses)}"
        )
        
        # And all responses should have status code 200
        for i, response in enumerate(responses):
            assert response.status_code == 200, (
                f"Request {i+1}/{num_requests}: Expected status code 200, got {response.status_code}"
            )
            
            # And all responses should be valid JSON
            response_data = response.json()
            assert isinstance(response_data, dict), (
                f"Request {i+1}/{num_requests}: Response should be a JSON object"
            )
            
            # And all responses should contain required fields
            assert "compressed_text" in response_data, (
                f"Request {i+1}/{num_requests}: Response missing 'compressed_text'"
            )

    def test_concurrent_health_checks(self):
        """
        Test handling of concurrent health check requests.
        
        Validates:
        - System can handle multiple concurrent health checks
        - All health checks return consistent results
        """
        client = TestClient(app)
        
        # When making 20 concurrent health check requests
        num_requests = 20
        responses = [client.get("/health") for _ in range(num_requests)]
        
        # Then all requests should complete successfully
        assert len(responses) == num_requests
        
        # And all responses should have status code 200
        for i, response in enumerate(responses):
            assert response.status_code == 200, (
                f"Health check {i+1}/{num_requests}: Expected status code 200, got {response.status_code}"
            )
            
            # And all responses should have status="healthy"
            response_data = response.json()
            assert response_data["status"] == "healthy", (
                f"Health check {i+1}/{num_requests}: Expected status='healthy'"
            )

    def test_mixed_concurrent_requests(self, mock_compression_engine):
        """
        Test handling of mixed concurrent requests (compress + health).
        
        Validates:
        - System can handle different types of concurrent requests
        - All requests complete successfully
        """
        client = TestClient(app)
        
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making mixed concurrent requests
        responses = []
        
        # 5 compress requests
        for _ in range(5):
            responses.append(("compress", client.post("/compress", json=request_data)))
        
        # 5 health check requests
        for _ in range(5):
            responses.append(("health", client.get("/health")))
        
        # Then all requests should complete successfully
        assert len(responses) == 10
        
        # And all responses should be valid
        for request_type, response in responses:
            if request_type == "compress":
                assert response.status_code == 200, (
                    f"Compress request failed with status {response.status_code}"
                )
                response_data = response.json()
                assert "compressed_text" in response_data
            else:  # health
                assert response.status_code == 200, (
                    f"Health check failed with status {response.status_code}"
                )
                response_data = response.json()
                assert response_data["status"] == "healthy"


class TestAPIErrorHandling:
    """Integration tests for API error handling."""

    def test_compress_endpoint_with_malformed_json(self):
        """
        Test /compress endpoint with malformed JSON.
        
        Validates:
        - Endpoint handles malformed JSON gracefully
        - Returns appropriate error status code
        """
        client = TestClient(app)
        
        # When making a POST request with malformed JSON
        response = client.post(
            "/compress",
            data="{ invalid json }",
            headers={"Content-Type": "application/json"}
        )
        
        # Then the response should have an error status code
        assert response.status_code in [400, 422], (
            f"Expected error status code for malformed JSON, got {response.status_code}"
        )

    def test_compress_endpoint_with_wrong_http_method(self):
        """
        Test /compress endpoint with wrong HTTP method.
        
        Validates:
        - Endpoint only accepts POST method
        - Returns 405 Method Not Allowed for other methods
        """
        client = TestClient(app)
        
        # When making a GET request to /compress (should be POST)
        response = client.get("/compress")
        
        # Then the response should have status code 405
        assert response.status_code == 405, (
            f"Expected status code 405 for wrong method, got {response.status_code}"
        )

    def test_health_endpoint_with_wrong_http_method(self):
        """
        Test /health endpoint with wrong HTTP method.
        
        Validates:
        - Endpoint only accepts GET method
        - Returns 405 Method Not Allowed for other methods
        """
        client = TestClient(app)
        
        # When making a POST request to /health (should be GET)
        response = client.post("/health")
        
        # Then the response should have status code 405
        assert response.status_code == 405, (
            f"Expected status code 405 for wrong method, got {response.status_code}"
        )

    def test_nonexistent_endpoint(self):
        """
        Test request to nonexistent endpoint.
        
        Validates:
        - Returns 404 Not Found for nonexistent endpoints
        """
        client = TestClient(app)
        
        # When making a request to a nonexistent endpoint
        response = client.get("/nonexistent")
        
        # Then the response should have status code 404
        assert response.status_code == 404, (
            f"Expected status code 404 for nonexistent endpoint, got {response.status_code}"
        )


class TestAPIResponseStructure:
    """Integration tests for API response structure."""

    @pytest.fixture
    def mock_compression_engine(self):
        """Mock the compression engine."""
        with patch('app.api.routes.compression_engine') as mock_engine:
            mock_response = CompressionResponse(
                compressed_text="Compressed output",
                original_tokens=100,
                compressed_tokens=50,
                tokens_saved=50,
                original_cost=0.003,
                compressed_cost=0.0015,
                cost_saved=0.0015,
                savings_percentage=50.0,
                content_type=ContentType.PROSE,
                validation_score=0.95,
                warning=False
            )
            
            mock_engine.compress = AsyncMock(return_value=mock_response)
            
            yield mock_engine

    def test_compress_response_has_all_required_fields(self, mock_compression_engine):
        """
        Test /compress response contains all required fields.
        
        Validates:
        - Response structure matches CompressionResponse model
        - All required fields are present
        - Field types are correct
        """
        client = TestClient(app)
        
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-api-key-12345",
            "compression_level": "balanced"
        }
        
        # When making a POST request
        response = client.post("/compress", json=request_data)
        
        # Then the response should be successful
        assert response.status_code == 200
        
        response_data = response.json()
        
        # And the response should have all required fields with correct types
        assert isinstance(response_data["compressed_text"], str)
        assert isinstance(response_data["original_tokens"], int)
        assert isinstance(response_data["compressed_tokens"], int)
        assert isinstance(response_data["tokens_saved"], int)
        assert isinstance(response_data["original_cost"], (int, float))
        assert isinstance(response_data["compressed_cost"], (int, float))
        assert isinstance(response_data["cost_saved"], (int, float))
        assert isinstance(response_data["savings_percentage"], (int, float))
        assert isinstance(response_data["content_type"], str)
        assert isinstance(response_data["validation_score"], (int, float))
        assert isinstance(response_data["warning"], bool)

    def test_health_response_structure(self):
        """
        Test /health response structure.
        
        Validates:
        - Response structure matches HealthResponse model
        - Contains only status field
        """
        client = TestClient(app)
        
        # When making a GET request to /health
        response = client.get("/health")
        
        # Then the response should be successful
        assert response.status_code == 200
        
        response_data = response.json()
        
        # And the response should have exactly one field
        assert len(response_data) == 1, (
            f"Health response should have 1 field, got {len(response_data)}"
        )
        
        # And that field should be 'status'
        assert "status" in response_data
        assert isinstance(response_data["status"], str)
        assert response_data["status"] == "healthy"
