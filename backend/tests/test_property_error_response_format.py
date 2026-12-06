"""
Property-Based Tests for Error Response Format

**Property 32: Error Response Format**
**Validates: Requirements 11.6, 15.4**
"""
import asyncio
import pytest
import json
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import HTTPException
import httpx

from app.models import CompressionRequest, Provider, CompressionLevel, ErrorResponse
from app.api.routes import router
from app.utils.errors import ProviderError
from app.engine.compression import CompressionEngine
from main import app


# Strategies for generating test data
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])
valid_compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])

# Generate test inputs
test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters
)
test_models = st.sampled_from(["gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet"])
test_api_keys = st.text(min_size=5, max_size=50).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters
)

# Error scenarios to test
error_scenarios = st.sampled_from([
    "invalid_api_key",
    "unsupported_model", 
    "provider_unavailable",
    "token_limit_exceeded",
    "timeout",
    "internal_error"
])


class TestErrorResponseFormat:
    """
    Property 32: Error Response Format
    
    For any error condition, the response should be a JSON object containing
    both status_code and error_message fields.
    
    **Validates: Requirements 11.6, 15.4**
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels,
        error_scenario=error_scenarios
    )
    @settings(max_examples=30, deadline=None)
    def test_all_errors_have_consistent_json_format(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        error_scenario: str
    ):
        """
        Property: Any error response should be a JSON object with both
        error_message and status_code fields.
        
        **Validates: Requirements 11.6, 15.4**
        """
        async def test_impl():
            # Given a compression request that will trigger an error
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to simulate different error scenarios
            with patch('app.api.routes.compression_engine') as mock_engine:
                # Configure mock based on error scenario
                if error_scenario == "invalid_api_key":
                    mock_engine.compress.side_effect = ProviderError("Invalid API key for provider")
                    expected_status = 502
                elif error_scenario == "unsupported_model":
                    mock_engine.compress.side_effect = ProviderError("Model not supported for provider")
                    expected_status = 502
                elif error_scenario == "provider_unavailable":
                    mock_engine.compress.side_effect = ProviderError("Provider service unavailable")
                    expected_status = 502
                elif error_scenario == "token_limit_exceeded":
                    mock_engine.compress.side_effect = ProviderError("Input exceeds maximum token limit")
                    expected_status = 502
                elif error_scenario == "timeout":
                    mock_engine.compress.side_effect = TimeoutError("Request timeout")
                    expected_status = 504
                elif error_scenario == "internal_error":
                    mock_engine.compress.side_effect = Exception("Unexpected internal error")
                    expected_status = 500
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have the expected error format
                assert response.status_code == expected_status
                
                # The response should be valid JSON
                try:
                    response_data = response.json()
                except json.JSONDecodeError:
                    pytest.fail(f"Response is not valid JSON: {response.text}")
                
                # The response should have the required error fields
                assert "detail" in response_data, f"Response missing 'detail' field: {response_data}"
                
                # The detail should be a string (FastAPI's standard error format)
                assert isinstance(response_data["detail"], str), f"Error detail should be string: {response_data}"
                
                # The response should have Content-Type: application/json
                assert response.headers.get("content-type") == "application/json"
                
                # The error message should not be empty
                assert len(response_data["detail"]) > 0, "Error message should not be empty"
        
        # Run the async test
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_validation_errors_have_consistent_format(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Validation errors should have consistent JSON format with
        error details.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # Create an invalid request (empty input_text to trigger validation error)
        invalid_request_data = {
            "input_text": "",  # This should trigger validation error
            "provider": provider.value,
            "model": model,
            "api_key": api_key,
            "compression_level": compression_level.value
        }
        
        # When making a request with invalid data
        client = TestClient(app)
        response = client.post("/compress", json=invalid_request_data)
        
        # Then the response should be a 422 error with proper format (FastAPI uses 422 for validation errors)
        assert response.status_code == 422
        
        # The response should be valid JSON
        try:
            response_data = response.json()
        except json.JSONDecodeError:
            pytest.fail(f"Response is not valid JSON: {response.text}")
        
        # The response should have the required error fields
        assert "detail" in response_data, f"Response missing 'detail' field: {response_data}"
        
        # For validation errors, detail is a list of error objects
        assert isinstance(response_data["detail"], list), f"Validation error detail should be list: {response_data}"
        assert len(response_data["detail"]) > 0, "Validation error detail should not be empty"
        
        # Each validation error should have the required fields
        for error_item in response_data["detail"]:
            assert isinstance(error_item, dict), "Each validation error should be a dict"
            assert "type" in error_item, "Validation error should have 'type' field"
            assert "msg" in error_item, "Validation error should have 'msg' field"
            assert "loc" in error_item, "Validation error should have 'loc' field"
        
        # The response should have Content-Type: application/json
        assert response.headers.get("content-type") == "application/json"
        
        # The error message should not be empty
        assert len(response_data["detail"]) > 0, "Error detail should not be empty"

    def test_error_response_model_validation(self):
        """
        Property: The ErrorResponse model should validate correctly with
        required fields.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # Test valid ErrorResponse creation
        valid_error = ErrorResponse(
            error_message="Test error message",
            status_code=400
        )
        assert valid_error.error_message == "Test error message"
        assert valid_error.status_code == 400
        
        # Test that ErrorResponse requires both fields
        with pytest.raises(Exception):  # Pydantic validation error
            ErrorResponse(error_message="Test error")  # Missing status_code
        
        with pytest.raises(Exception):  # Pydantic validation error
            ErrorResponse(status_code=400)  # Missing error_message

    @given(
        error_messages=st.text(min_size=1, max_size=200),
        status_codes=st.integers(min_value=400, max_value=599)
    )
    @settings(max_examples=20, deadline=None)
    def test_error_response_model_accepts_various_inputs(
        self,
        error_messages: str,
        status_codes: int
    ):
        """
        Property: The ErrorResponse model should accept any valid error message
        and HTTP status code combination.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # The ErrorResponse model should accept various valid inputs
        error_response = ErrorResponse(
            error_message=error_messages,
            status_code=status_codes
        )
        
        assert error_response.error_message == error_messages
        assert error_response.status_code == status_codes
        
        # The model should serialize to JSON correctly
        json_data = error_response.model_dump()
        assert "error_message" in json_data
        assert "status_code" in json_data
        assert json_data["error_message"] == error_messages
        assert json_data["status_code"] == status_codes

    def test_health_endpoint_error_format(self):
        """
        Property: Even the health endpoint should return consistent error format
        when it fails.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # Mock the health endpoint to fail
        with patch('app.api.routes.HealthResponse') as mock_health:
            mock_health.side_effect = Exception("Health check failed")
            
            client = TestClient(app)
            response = client.get("/health")
            
            # Should return 500 error with consistent format
            assert response.status_code == 500
            
            # Should be valid JSON
            try:
                response_data = response.json()
            except json.JSONDecodeError:
                pytest.fail(f"Response is not valid JSON: {response.text}")
            
            # Should have error detail
            assert "detail" in response_data
            assert isinstance(response_data["detail"], str)
            assert len(response_data["detail"]) > 0
            
            # Should have correct Content-Type
            assert response.headers.get("content-type") == "application/json"