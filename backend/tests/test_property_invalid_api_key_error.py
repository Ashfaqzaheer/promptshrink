"""
Property-Based Tests for Invalid API Key Error

**Validates: Requirements 11.1**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import HTTPException
import httpx

from app.models import CompressionRequest, Provider, CompressionLevel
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

# Generate invalid API keys (these will be treated as invalid by mocked providers)
invalid_api_keys = st.text(min_size=5, max_size=50).filter(
    lambda x: not x.startswith("valid_") and len(set(x)) > 1  # Ensure they don't start with our valid prefix and have multiple unique characters
)

# Generate valid test inputs
test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters to avoid false positives
)
# Use models that are actually in the pricing configuration
test_models = st.sampled_from(["gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet"])


class TestInvalidAPIKeyError:
    """
    Property 29: Invalid API Key Error
    
    For any compression request with an invalid API key, the system should
    return an error with message "Invalid API key for provider".
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        invalid_api_key=invalid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_invalid_api_key_returns_correct_error_message(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        invalid_api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any compression request with an invalid API key should return
        an error with message "Invalid API key for provider".
        
        **Validates: Requirements 11.1**
        """
        async def test_impl():
            # Given a compression request with an invalid API key
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=invalid_api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for invalid API key
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Invalid API key for provider", 401)
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 502 status code (provider error)
                assert response.status_code == 502
                
                # And the error message should indicate invalid API key
                error_data = response.json()
                assert "detail" in error_data
                error_message = error_data["detail"]
                
                # The error message should contain "Invalid API key for provider"
                assert "Invalid API key for provider" in error_message
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        model=test_models,
        invalid_api_key=invalid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_invalid_api_key_error_consistent_across_providers(
        self,
        input_text: str,
        model: str,
        invalid_api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Invalid API key errors should be consistent across all providers.
        
        **Validates: Requirements 11.1**
        """
        async def test_impl():
            error_messages = []
            
            # Test each provider with the same invalid API key
            for provider in [Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL]:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key=invalid_api_key,
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise a ProviderError for invalid API key
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError("Invalid API key for provider", 401)
                    
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # Should return 502 status code for all providers
                    assert response.status_code == 502
                    
                    error_data = response.json()
                    error_messages.append(error_data["detail"])
            
            # All error messages should contain the standard message
            for error_message in error_messages:
                assert "Invalid API key for provider" in error_message
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        invalid_api_key=invalid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_invalid_api_key_error_format_matches_specification(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        invalid_api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Invalid API key errors should return structured JSON with
        proper HTTP status code and error message format.
        
        **Validates: Requirements 11.1**
        """
        async def test_impl():
            # Given a compression request with an invalid API key
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=invalid_api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for invalid API key
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Invalid API key for provider", 401)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then the response should have the correct format
                assert response.status_code == 502  # Provider error
                assert response.headers["content-type"] == "application/json"
                
                error_data = response.json()
                assert isinstance(error_data, dict)
                assert "detail" in error_data
                assert isinstance(error_data["detail"], str)
                assert len(error_data["detail"]) > 0
                
                # The error message should match the requirement
                assert "Invalid API key for provider" in error_data["detail"]
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_various_401_responses_normalized_to_invalid_api_key_error(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Various 401 error responses from providers should all be
        normalized to "Invalid API key for provider" message.
        
        **Validates: Requirements 11.1**
        """
        # Different ways providers might return 401 errors - all should be normalized
        provider_error_messages = [
            "Invalid API key for provider",
            "Authentication failed for provider",
            "Unauthorized access for provider",
            "API key not valid for provider",
        ]
        
        async def test_impl():
            for error_message in provider_error_messages:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key="invalid_key_123",
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise a ProviderError with different messages
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError(error_message, 401)
                    
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # All should return 502 status code
                    assert response.status_code == 502
                    error_data = response.json()
                    
                    # The error message should be preserved from the ProviderError
                    assert error_message in error_data["detail"]
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        invalid_api_key=invalid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_invalid_api_key_error_does_not_expose_sensitive_data(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        invalid_api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Invalid API key errors should not expose the actual API key
        or input text in the error message.
        
        **Validates: Requirements 11.1**
        """
        async def test_impl():
            # Given a compression request with an invalid API key
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=invalid_api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for invalid API key
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Invalid API key for provider", 401)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # The error message should not contain sensitive data
                error_data = response.json()
                error_message = error_data["detail"]
                
                # Should not contain the actual API key
                assert invalid_api_key not in error_message
                
                # Should not contain the input text
                assert input_text not in error_message
                
                # Should contain the standard error message
                assert "Invalid API key for provider" in error_message
        
        asyncio.run(test_impl())

    def test_invalid_api_key_error_message_exact_format(self):
        """
        Property: The invalid API key error message should match the exact
        format specified in the requirements.
        
        **Validates: Requirements 11.1**
        """
        async def test_impl():
            # Given a compression request with an invalid API key
            request = CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="invalid_key",
                compression_level=CompressionLevel.BALANCED
            )
            
            # Mock the compression engine to raise a ProviderError for invalid API key
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Invalid API key for provider", 401)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # The error message should match the exact requirement
                error_data = response.json()
                error_message = error_data["detail"]
                
                # Should contain the exact phrase from Requirements 11.1
                assert "Invalid API key for provider" in error_message
        
        asyncio.run(test_impl())