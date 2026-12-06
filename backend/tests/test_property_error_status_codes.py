"""
Property-Based Tests for Error Status Codes

**Validates: Requirements 15.3**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from pydantic import ValidationError as PydanticValidationError

from app.models import CompressionRequest, Provider, CompressionLevel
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

test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1
)
test_models = st.sampled_from(["gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet"])
test_api_keys = st.text(min_size=10, max_size=50)


class TestErrorStatusCodes:
    """
    Property 34: Error Status Codes
    
    For any error that occurs, the Compression_Engine should return an appropriate
    HTTP status code (400 for client errors, 500 for server errors, 502 for provider errors).
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_provider_errors_return_502_status_code(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any provider error should return HTTP status code 502.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Given a compression request
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Provider service unavailable", 503)
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 502 status code (provider error)
                assert response.status_code == 502
                
                # And the response should be JSON
                assert response.headers["content-type"] == "application/json"
                
                # And the response should contain error details
                error_data = response.json()
                assert "detail" in error_data
                assert isinstance(error_data["detail"], str)
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_internal_errors_return_500_status_code(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any internal server error should return HTTP status code 500.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Given a compression request
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise an unexpected exception
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = RuntimeError("Unexpected internal error")
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 500 status code (internal server error)
                assert response.status_code == 500
                
                # And the response should be JSON
                assert response.headers["content-type"] == "application/json"
                
                # And the response should contain error details
                error_data = response.json()
                assert "detail" in error_data
                assert isinstance(error_data["detail"], str)
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_validation_errors_return_4xx_status_code(
        self,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any validation error (client error) should return HTTP status code in 4xx range.
        FastAPI returns 422 for validation errors (Unprocessable Entity).
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Given an invalid compression request (empty input_text)
            invalid_request_data = {
                "input_text": "",  # Invalid: empty string
                "provider": provider.value,
                "model": model,
                "api_key": api_key,
                "compression_level": compression_level.value
            }
            
            # When the compression endpoint is called with invalid data
            with TestClient(app) as client:
                response = client.post(
                    "/compress",
                    json=invalid_request_data
                )
            
            # Then it should return a 4xx status code (client error)
            # FastAPI returns 422 for Pydantic validation errors
            assert 400 <= response.status_code < 500
            
            # And the response should be JSON
            assert response.headers["content-type"] == "application/json"
            
            # And the response should contain error details
            error_data = response.json()
            assert "detail" in error_data
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_timeout_errors_return_504_status_code(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any timeout error should return HTTP status code 504.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Given a compression request
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a TimeoutError
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = TimeoutError("Request timeout")
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 504 status code (gateway timeout)
                assert response.status_code == 504
                
                # And the response should be JSON
                assert response.headers["content-type"] == "application/json"
                
                # And the response should contain error details
                error_data = response.json()
                assert "detail" in error_data
                assert isinstance(error_data["detail"], str)
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_all_error_types_return_appropriate_status_codes(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Different error types should consistently map to their
        appropriate HTTP status codes.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Define error scenarios and their expected status codes
            error_scenarios = [
                (ProviderError("Invalid API key for provider", 401), 502),
                (ProviderError("Model not supported for provider", 404), 502),
                (ProviderError("Provider service unavailable", 503), 502),
                (TimeoutError("Request timeout"), 504),
                (RuntimeError("Unexpected error"), 500),
                (ValueError("Invalid value"), 500),
                (KeyError("Missing key"), 500),
            ]
            
            for error, expected_status_code in error_scenarios:
                # Given a compression request
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise the specific error
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = error
                    
                    # When the compression endpoint is called
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # Then it should return the expected status code
                    assert response.status_code == expected_status_code, \
                        f"Error {type(error).__name__} should return {expected_status_code}, got {response.status_code}"
                    
                    # And the response should be JSON
                    assert response.headers["content-type"] == "application/json"
                    
                    # And the response should contain error details
                    error_data = response.json()
                    assert "detail" in error_data
                    assert isinstance(error_data["detail"], str)
                    assert len(error_data["detail"]) > 0
        
        asyncio.run(test_impl())

    def test_error_status_code_categories_are_correct(self):
        """
        Property: Error status codes should follow HTTP conventions:
        - 4xx for client errors
        - 5xx for server errors
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Test client error (400)
            with TestClient(app) as client:
                response = client.post(
                    "/compress",
                    json={
                        "input_text": "",  # Invalid
                        "provider": "openai",
                        "model": "gpt-4",
                        "api_key": "test_key",
                        "compression_level": "balanced"
                    }
                )
            
            # Should be in 4xx range (client error)
            assert 400 <= response.status_code < 500
            
            # Test provider error (502)
            request = CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test_key",
                compression_level=CompressionLevel.BALANCED
            )
            
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Provider error", 503)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
            
            # Should be in 5xx range (server/provider error)
            assert 500 <= response.status_code < 600
            
            # Test internal error (500)
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = RuntimeError("Internal error")
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
            
            # Should be in 5xx range (server error)
            assert 500 <= response.status_code < 600
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_error_responses_always_include_json_content_type(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: All error responses should have JSON content-type header,
        regardless of the error type.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Test various error types
            error_types = [
                ProviderError("Provider error", 503),
                TimeoutError("Timeout"),
                RuntimeError("Internal error"),
            ]
            
            for error in error_types:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = error
                    
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # All error responses should have JSON content-type
                    assert response.headers["content-type"] == "application/json"
                    
                    # And should be parseable as JSON
                    error_data = response.json()
                    assert isinstance(error_data, dict)
                    assert "detail" in error_data
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_multiple_provider_errors_consistently_return_502(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: All provider-related errors should consistently return 502,
        regardless of the specific provider error message.
        
        **Validates: Requirements 15.3**
        """
        async def test_impl():
            # Different provider error messages
            provider_errors = [
                "Invalid API key for provider",
                "Model not supported for provider",
                "Provider service unavailable",
                "Rate limit exceeded",
                "Authentication failed",
            ]
            
            for error_message in provider_errors:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError(error_message, 503)
                    
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # All provider errors should return 502
                    assert response.status_code == 502, \
                        f"Provider error '{error_message}' should return 502, got {response.status_code}"
        
        asyncio.run(test_impl())
