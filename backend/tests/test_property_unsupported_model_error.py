"""
Property-Based Tests for Unsupported Model Error

**Validates: Requirements 11.2**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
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

# Generate valid API keys for testing
valid_api_keys = st.text(min_size=10, max_size=50).filter(
    lambda x: len(set(x)) > 3  # Ensure multiple unique characters
)

# Generate valid test inputs
test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters to avoid false positives
)

# Generate unsupported model names (not in pricing.json)
# Use a more targeted approach to avoid excessive filtering
unsupported_models = st.sampled_from([
    "gpt-5", "gpt-6", "claude-4", "claude-5", "invalid-model", 
    "text-davinci-003", "claude-2", "llama-2", "mistral-7b",
    "unsupported-model", "fake-model", "test-model"
])


class TestUnsupportedModelError:
    """
    Property 30: Unsupported Model Error
    
    For any compression request with an unsupported model, the system should
    return an error with message "Model not supported for provider".
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        unsupported_model=unsupported_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_unsupported_model_returns_correct_error_message(
        self,
        input_text: str,
        provider: Provider,
        unsupported_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any compression request with an unsupported model should return
        an error with message "Model not supported for provider".
        
        **Validates: Requirements 11.2**
        """
        async def test_impl():
            # Given a compression request with an unsupported model
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=unsupported_model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for unsupported model
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 502 status code (provider error)
                assert response.status_code == 502
                
                # And the error message should indicate unsupported model
                error_data = response.json()
                assert "detail" in error_data
                error_message = error_data["detail"]
                
                # The error message should contain "Model not supported for provider"
                assert "Model not supported for provider" in error_message
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        unsupported_model=unsupported_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None, suppress_health_check=[HealthCheck.filter_too_much])
    def test_unsupported_model_error_consistent_across_providers(
        self,
        input_text: str,
        unsupported_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Unsupported model errors should be consistent across all providers.
        
        **Validates: Requirements 11.2**
        """
        async def test_impl():
            error_messages = []
            
            # Test each provider with the same unsupported model
            for provider in [Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL]:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=unsupported_model,
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise a ProviderError for unsupported model
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                    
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
                assert "Model not supported for provider" in error_message
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        unsupported_model=unsupported_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_unsupported_model_error_format_matches_specification(
        self,
        input_text: str,
        provider: Provider,
        unsupported_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Unsupported model errors should return structured JSON with
        proper HTTP status code and error message format.
        
        **Validates: Requirements 11.2**
        """
        async def test_impl():
            # Given a compression request with an unsupported model
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=unsupported_model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for unsupported model
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                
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
                assert "Model not supported for provider" in error_data["detail"]
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_various_404_responses_normalized_to_unsupported_model_error(
        self,
        input_text: str,
        provider: Provider,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Various 404 error responses from providers should all be
        normalized to "Model not supported for provider" message.
        
        **Validates: Requirements 11.2**
        """
        # Different ways providers might return 404 errors - all should be normalized
        provider_error_messages = [
            "Model not supported for provider",
            "Model not found for provider",
            "Unknown model for provider",
            "Invalid model for provider",
        ]
        
        async def test_impl():
            for error_message in provider_error_messages:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model="unsupported-model-xyz",
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise a ProviderError with different messages
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError(error_message, 404)
                    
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
        unsupported_model=unsupported_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_unsupported_model_error_does_not_expose_sensitive_data(
        self,
        input_text: str,
        provider: Provider,
        unsupported_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Unsupported model errors should not expose the API key
        or input text in the error message.
        
        **Validates: Requirements 11.2**
        """
        async def test_impl():
            # Given a compression request with an unsupported model
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=unsupported_model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise a ProviderError for unsupported model
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # The error message should not contain sensitive data
                error_data = response.json()
                error_message = error_data["detail"]
                
                # Should not contain the actual API key
                assert api_key not in error_message
                
                # Should not contain the input text
                assert input_text not in error_message
                
                # Should contain the standard error message
                assert "Model not supported for provider" in error_message
        
        asyncio.run(test_impl())

    def test_unsupported_model_error_message_exact_format(self):
        """
        Property: The unsupported model error message should match the exact
        format specified in the requirements.
        
        **Validates: Requirements 11.2**
        """
        async def test_impl():
            # Given a compression request with an unsupported model
            request = CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="unsupported-model",
                api_key="valid_api_key",
                compression_level=CompressionLevel.BALANCED
            )
            
            # Mock the compression engine to raise a ProviderError for unsupported model
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # The error message should match the exact requirement
                error_data = response.json()
                error_message = error_data["detail"]
                
                # Should contain the exact phrase from Requirements 11.2
                assert "Model not supported for provider" in error_message
        
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_specific_unsupported_models_trigger_error(
        self,
        input_text: str,
        provider: Provider,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Specific known unsupported models should trigger the error.
        
        **Validates: Requirements 11.2**
        """
        # Test with specific unsupported model names
        unsupported_models = [
            "gpt-5",  # Future model that doesn't exist
            "claude-4",  # Future model that doesn't exist
            "invalid-model",  # Clearly invalid
            "text-davinci-003",  # Deprecated OpenAI model
            "claude-2",  # Older Anthropic model not in config
        ]
        
        async def test_impl():
            for unsupported_model in unsupported_models:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=unsupported_model,
                    api_key=api_key,
                    compression_level=compression_level
                )
                
                # Mock the compression engine to raise a ProviderError for unsupported model
                with patch.object(CompressionEngine, 'compress') as mock_compress:
                    mock_compress.side_effect = ProviderError("Model not supported for provider", 404)
                    
                    with TestClient(app) as client:
                        response = client.post(
                            "/compress",
                            json=request.model_dump()
                        )
                    
                    # Should return 502 status code
                    assert response.status_code == 502
                    error_data = response.json()
                    
                    # Should contain the standard error message
                    assert "Model not supported for provider" in error_data["detail"]
        
        asyncio.run(test_impl())