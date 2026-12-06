"""
Property-Based Tests for Error Normalization

**Validates: Requirements 6.5, 11.6, 15.4**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from app.models import Provider
from app.providers.base import ProviderFactory
from app.providers.openai_adapter import OpenAIAdapter
from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.local_adapter import LocalAdapter
from app.utils.errors import ProviderError


# Strategies for generating test data
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])

# HTTP status codes that should be normalized
http_error_codes = st.sampled_from([
    400,  # Bad Request
    401,  # Unauthorized
    403,  # Forbidden
    404,  # Not Found
    429,  # Rate Limit
    500,  # Internal Server Error
    502,  # Bad Gateway
    503,  # Service Unavailable
    504,  # Gateway Timeout
])

# Error messages from providers
error_messages = st.text(min_size=1, max_size=200)

# Valid test inputs
test_prompts = st.text(min_size=1, max_size=100)
test_models = st.sampled_from(["gpt-4", "claude-3-opus", "llama2"])
test_api_keys = st.text(min_size=10, max_size=50)


class TestErrorNormalization:
    """
    Property 22: Error Normalization
    
    For any provider-specific error, the Provider_Adapter should normalize it
    to a common ProviderError format with status_code and message fields.
    """

    @given(
        provider=valid_providers,
        status_code=http_error_codes,
        error_message=error_messages,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=10, deadline=None)
    def test_http_errors_normalized_to_provider_error(
        self,
        provider: Provider,
        status_code: int,
        error_message: str,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: All HTTP errors from providers are normalized to ProviderError
        with status_code and message fields.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns an HTTP error
            mock_response = MagicMock()
            mock_response.status_code = status_code
            mock_response.text = error_message
            mock_response.json.return_value = {"error": error_message}
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have both status_code and message attributes
                error = exc_info.value
                assert hasattr(error, 'status_code')
                assert hasattr(error, 'message')
                assert isinstance(error.status_code, int)
                assert isinstance(error.message, str)
                assert error.status_code > 0
                assert len(error.message) > 0
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=10, deadline=None)
    def test_timeout_errors_normalized_to_provider_error(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Timeout errors are normalized to ProviderError with status_code 504.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider times out
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    side_effect=httpx.TimeoutException("Request timeout")
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have status_code 504 and a message
                error = exc_info.value
                assert hasattr(error, 'status_code')
                assert hasattr(error, 'message')
                assert error.status_code == 504
                assert isinstance(error.message, str)
                assert len(error.message) > 0
                assert "timeout" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_network_errors_normalized_to_provider_error(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Network errors are normalized to ProviderError with status_code 503.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When a network error occurs
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    side_effect=httpx.RequestError("Connection failed")
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have status_code 503 and a message
                error = exc_info.value
                assert hasattr(error, 'status_code')
                assert hasattr(error, 'message')
                assert error.status_code == 503
                assert isinstance(error.message, str)
                assert len(error.message) > 0
                assert "unavailable" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_invalid_api_key_normalized_consistently(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Invalid API key errors (401) are normalized consistently across providers.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns a 401 error
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.text = "Invalid API key"
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have status_code 401 and a consistent message
                error = exc_info.value
                assert error.status_code == 401
                assert "Invalid API key" in error.message or "api key" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_model_not_found_normalized_consistently(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Model not found errors (404) are normalized consistently across providers.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns a 404 error
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_response.text = "Model not found"
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have status_code 404 and a consistent message
                error = exc_info.value
                assert error.status_code == 404
                assert "Model not supported" in error.message or "model" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_rate_limit_normalized_consistently(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Rate limit errors (429) are normalized consistently across providers.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns a 429 error (after retries)
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.text = "Rate limit exceeded"
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have status_code 429 and a consistent message
                error = exc_info.value
                assert error.status_code == 429
                assert "unavailable" in error.message.lower() or "rate" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        status_code=st.integers(min_value=500, max_value=599),
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_server_errors_normalized_consistently(
        self,
        provider: Provider,
        status_code: int,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Server errors (5xx) are normalized consistently across providers.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns a 5xx error
            mock_response = MagicMock()
            mock_response.status_code = status_code
            mock_response.text = "Internal server error"
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.compress(prompt, model, api_key)
                
                # And the error should have the correct status_code and a message
                error = exc_info.value
                assert error.status_code == status_code
                assert "unavailable" in error.message.lower()
        
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        prompt=test_prompts,
        model=test_models,
        api_key=test_api_keys
    )
    @settings(max_examples=100, deadline=None)
    def test_validate_method_normalizes_errors(
        self,
        provider: Provider,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: The validate() method also normalizes errors to ProviderError format.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given a provider adapter
            adapter = ProviderFactory.create(provider)
            
            # When the provider returns an error during validation
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Server error"
            
            with patch('httpx.AsyncClient') as mock_client:
                mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                    return_value=mock_response
                )
                
                # Then it should be normalized to a ProviderError
                with pytest.raises(ProviderError) as exc_info:
                    await adapter.validate(prompt, model, api_key)
                
                # And the error should have both status_code and message attributes
                error = exc_info.value
                assert hasattr(error, 'status_code')
                assert hasattr(error, 'message')
                assert isinstance(error.status_code, int)
                assert isinstance(error.message, str)
        
        asyncio.run(test_impl())

    @given(
        status_code=http_error_codes,
        error_message=error_messages
    )
    @settings(max_examples=100, deadline=None)
    def test_all_providers_normalize_same_error_consistently(
        self,
        status_code: int,
        error_message: str
    ):
        """
        Property: All providers normalize the same error to the same format.
        
        **Validates: Requirements 6.5, 11.6, 15.4**
        """
        async def test_impl():
            # Given the same error from different providers
            mock_response = MagicMock()
            mock_response.status_code = status_code
            mock_response.text = error_message
            
            errors = []
            
            # When each provider encounters the same error
            for provider in [Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL]:
                adapter = ProviderFactory.create(provider)
                
                with patch('httpx.AsyncClient') as mock_client:
                    mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                        return_value=mock_response
                    )
                    
                    try:
                        await adapter.compress("test", "model", "key")
                    except ProviderError as e:
                        errors.append(e)
            
            # Then all errors should have the same structure
            assert len(errors) == 3
            
            # All should have status_code and message attributes
            for error in errors:
                assert hasattr(error, 'status_code')
                assert hasattr(error, 'message')
                assert isinstance(error.status_code, int)
                assert isinstance(error.message, str)
            
            # Status codes should be consistent (same or mapped to same category)
            status_codes = [e.status_code for e in errors]
            # For specific error codes, they should all be the same
            if status_code in [401, 404]:
                assert len(set(status_codes)) == 1
                assert status_codes[0] == status_code
        
        asyncio.run(test_impl())

    def test_provider_error_has_required_fields(self):
        """
        Property: ProviderError always has status_code and message fields.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # When creating a ProviderError
        error = ProviderError("Test error", 500)
        
        # Then it should have the required fields
        assert hasattr(error, 'status_code')
        assert hasattr(error, 'message')
        assert error.status_code == 500
        assert error.message == "Test error"

    @given(
        message=error_messages,
        status_code=st.integers(min_value=400, max_value=599)
    )
    @settings(max_examples=100)
    def test_provider_error_preserves_status_code_and_message(
        self,
        message: str,
        status_code: int
    ):
        """
        Property: ProviderError preserves the status_code and message passed to it.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # When creating a ProviderError with any status code and message
        error = ProviderError(message, status_code)
        
        # Then the error should preserve both values
        assert error.status_code == status_code
        assert error.message == message
        assert str(error) == message

    @given(message=error_messages)
    @settings(max_examples=100)
    def test_provider_error_defaults_to_502_status_code(self, message: str):
        """
        Property: ProviderError defaults to status_code 502 when not specified.
        
        **Validates: Requirements 11.6, 15.4**
        """
        # When creating a ProviderError without specifying status_code
        error = ProviderError(message)
        
        # Then it should default to 502
        assert error.status_code == 502
        assert error.message == message
