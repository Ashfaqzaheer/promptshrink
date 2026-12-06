"""
Property-Based Tests for Health Check Response

**Property 38: Health Check Response**
**Validates: Requirements 20.2, 20.3**
"""
import pytest
from hypothesis import given, strategies as st, settings
from fastapi.testclient import TestClient

from main import app


class TestHealthCheckResponse:
    """
    Property 38: Health Check Response
    
    For any call to the /health endpoint, the system should return HTTP status code 200
    with a JSON response containing a status field set to "healthy".
    
    **Validates: Requirements 20.2, 20.3**
    """

    @given(
        # Generate arbitrary data to ensure health check is independent of any input
        arbitrary_data=st.integers(min_value=0, max_value=1000)
    )
    @settings(max_examples=50, deadline=None)
    def test_health_check_returns_200_with_healthy_status(self, arbitrary_data: int):
        """
        Property: The /health endpoint should always return HTTP status code 200
        with a JSON response containing status="healthy" when the service is operational.
        
        **Validates: Requirements 20.2, 20.3**
        """
        # When making a GET request to the /health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have status code 200 (Requirement 20.2)
        assert response.status_code == 200, (
            f"Expected status code 200 for health check, got {response.status_code}"
        )
        
        # And the response should be valid JSON
        response_data = response.json()
        assert isinstance(response_data, dict), "Health check response should be a JSON object"
        
        # And the response should contain the 'status' field (Requirement 20.3)
        assert "status" in response_data, "Health check response must contain 'status' field"
        
        # And the status field should be set to "healthy" (Requirement 20.3)
        assert response_data["status"] == "healthy", (
            f"Expected status='healthy', got status='{response_data['status']}'"
        )
        
        # And the response should have the correct Content-Type header
        assert "application/json" in response.headers.get("content-type", ""), (
            "Health check response should have Content-Type: application/json"
        )

    def test_health_check_response_structure(self):
        """
        Property: The /health endpoint response should have the exact structure
        defined in the HealthResponse model.
        
        **Validates: Requirements 20.2, 20.3**
        """
        # When making a GET request to the /health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have status code 200
        assert response.status_code == 200
        
        # And the response should be valid JSON
        response_data = response.json()
        
        # And the response should contain exactly the expected fields
        assert set(response_data.keys()) == {"status"}, (
            f"Health check response should contain only 'status' field, got {set(response_data.keys())}"
        )
        
        # And the status value should be a string
        assert isinstance(response_data["status"], str), (
            f"Status field should be a string, got {type(response_data['status'])}"
        )
        
        # And the status value should be "healthy"
        assert response_data["status"] == "healthy"

    @given(
        # Test with multiple concurrent requests
        num_requests=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=10, deadline=None)
    def test_health_check_consistent_across_multiple_calls(self, num_requests: int):
        """
        Property: The /health endpoint should return consistent results
        across multiple consecutive calls.
        
        **Validates: Requirements 20.2, 20.3**
        """
        client = TestClient(app)
        
        # When making multiple requests to the /health endpoint
        responses = [client.get("/health") for _ in range(num_requests)]
        
        # Then all responses should have status code 200
        for i, response in enumerate(responses):
            assert response.status_code == 200, (
                f"Request {i+1}/{num_requests}: Expected status code 200, got {response.status_code}"
            )
            
            # And all responses should have status="healthy"
            response_data = response.json()
            assert response_data["status"] == "healthy", (
                f"Request {i+1}/{num_requests}: Expected status='healthy', got '{response_data['status']}'"
            )

    def test_health_check_no_request_body_required(self):
        """
        Property: The /health endpoint should not require any request body
        and should work with a simple GET request.
        
        **Validates: Requirements 20.2, 20.3**
        """
        # When making a GET request without any body or parameters
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should be successful
        assert response.status_code == 200
        
        # And the response should contain the expected health status
        response_data = response.json()
        assert response_data["status"] == "healthy"

    def test_health_check_ignores_query_parameters(self):
        """
        Property: The /health endpoint should return the same response
        regardless of any query parameters provided.
        
        **Validates: Requirements 20.2, 20.3**
        """
        client = TestClient(app)
        
        # When making requests with various query parameters
        test_cases = [
            "/health",
            "/health?test=1",
            "/health?foo=bar",
            "/health?multiple=params&test=value"
        ]
        
        for url in test_cases:
            response = client.get(url)
            
            # Then all responses should have status code 200
            assert response.status_code == 200, (
                f"URL '{url}': Expected status code 200, got {response.status_code}"
            )
            
            # And all responses should have status="healthy"
            response_data = response.json()
            assert response_data["status"] == "healthy", (
                f"URL '{url}': Expected status='healthy', got '{response_data['status']}'"
            )

    def test_health_check_response_is_json(self):
        """
        Property: The /health endpoint should always return a valid JSON response
        with the correct Content-Type header.
        
        **Validates: Requirements 20.2, 20.3**
        """
        # When making a GET request to the /health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have status code 200
        assert response.status_code == 200
        
        # And the Content-Type header should indicate JSON
        content_type = response.headers.get("content-type", "")
        assert "application/json" in content_type, (
            f"Expected Content-Type to contain 'application/json', got '{content_type}'"
        )
        
        # And the response body should be valid JSON
        try:
            response_data = response.json()
        except Exception as e:
            pytest.fail(f"Response body is not valid JSON: {e}")
        
        # And the JSON should contain the expected structure
        assert isinstance(response_data, dict)
        assert "status" in response_data
        assert response_data["status"] == "healthy"

    @given(
        # Test with different HTTP headers
        custom_header_value=st.text(min_size=1, max_size=50)
    )
    @settings(max_examples=20, deadline=None)
    def test_health_check_independent_of_request_headers(self, custom_header_value: str):
        """
        Property: The /health endpoint should return the same response
        regardless of custom request headers.
        
        **Validates: Requirements 20.2, 20.3**
        """
        client = TestClient(app)
        
        # When making a request with custom headers
        try:
            response = client.get("/health", headers={"X-Custom-Header": custom_header_value})
        except Exception:
            # If header value is invalid, skip this test case
            return
        
        # Then the response should still have status code 200
        assert response.status_code == 200, (
            f"Expected status code 200 regardless of headers, got {response.status_code}"
        )
        
        # And the response should still have status="healthy"
        response_data = response.json()
        assert response_data["status"] == "healthy", (
            f"Expected status='healthy' regardless of headers, got '{response_data['status']}'"
        )

    def test_health_check_minimal_response_size(self):
        """
        Property: The /health endpoint should return a minimal response
        containing only the required status field.
        
        **Validates: Requirements 20.2, 20.3**
        """
        # When making a GET request to the /health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have status code 200
        assert response.status_code == 200
        
        # And the response should contain only the status field
        response_data = response.json()
        assert len(response_data) == 1, (
            f"Health check response should contain exactly 1 field, got {len(response_data)} fields"
        )
        
        # And that field should be 'status'
        assert list(response_data.keys()) == ["status"], (
            f"Health check response should contain only 'status' field, got {list(response_data.keys())}"
        )
        
        # And the status value should be "healthy"
        assert response_data["status"] == "healthy"
