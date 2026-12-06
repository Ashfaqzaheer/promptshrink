"""
Property-Based Tests for API Key Usage

**Validates: Requirements 6.4**
"""
import pytest
import asyncio
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch, MagicMock

from app.models import Provider
from app.providers.base import ProviderFactory
from app.providers.openai_adapter import OpenAIAdapter
from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.local_adapter import LocalAdapter


# Strategy for generating valid API keys (non-empty strings)
api_keys = st.text(min_size=5, max_size=50, alphabet=st.characters(
    whitelist_categories=('Lu', 'Ll', 'Nd'),  # Letters and digits
    whitelist_characters='-_.'
))

# Strategy for generating valid providers
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])

# Strategy for generating model names
model_names = st.sampled_from([
    "gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet", "llama2"
])

# Strategy for generating prompts
prompts = st.text(min_size=10, max_size=200)


class TestAPIKeyUsage:
    """
    Property 21: API Key Usage
    
    For any compression or validation request, the user-provided API key should be
    used in the authentication header sent to the LLM provider.
    """

    @given(api_key=api_keys, model=model_names, prompt=prompts)
    @settings(max_examples=10, deadline=None)
    def test_openai_adapter_uses_api_key_in_bearer_token(
        self, api_key: str, model: str, prompt: str
    ):
        """
        Property: OpenAI adapter uses API key in Authorization Bearer header.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = OpenAIAdapter()
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "compressed text"}}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling compress with an API key
                await adapter.compress(prompt, model, api_key)
                
                # Then the API key should be in the Authorization header as Bearer token
                mock_client.post.assert_called_once()
                call_kwargs = mock_client.post.call_args[1]
                headers = call_kwargs['headers']
                
                assert 'Authorization' in headers
                assert headers['Authorization'] == f"Bearer {api_key}"
        
        asyncio.run(test_impl())

    @given(api_key=api_keys, model=model_names, prompt=prompts)
    @settings(max_examples=10, deadline=None)
    def test_openai_adapter_validate_uses_api_key(
        self, api_key: str, model: str, prompt: str
    ):
        """
        Property: OpenAI adapter uses API key in validate() method.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = OpenAIAdapter()
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "0.95"}}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling validate with an API key
                await adapter.validate(prompt, model, api_key)
                
                # Then the API key should be in the Authorization header
                mock_client.post.assert_called_once()
                call_kwargs = mock_client.post.call_args[1]
                headers = call_kwargs['headers']
                
                assert 'Authorization' in headers
                assert headers['Authorization'] == f"Bearer {api_key}"
        
        asyncio.run(test_impl())

    @given(api_key=api_keys, model=model_names, prompt=prompts)
    @settings(max_examples=10, deadline=None)
    def test_anthropic_adapter_uses_api_key_in_header(
        self, api_key: str, model: str, prompt: str
    ):
        """
        Property: Anthropic adapter uses API key in x-api-key header.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = AnthropicAdapter()
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "content": [{"text": "compressed text"}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling compress with an API key
                await adapter.compress(prompt, model, api_key)
                
                # Then the API key should be in the x-api-key header
                mock_client.post.assert_called_once()
                call_kwargs = mock_client.post.call_args[1]
                headers = call_kwargs['headers']
                
                assert 'x-api-key' in headers
                assert headers['x-api-key'] == api_key
        
        asyncio.run(test_impl())

    @given(api_key=api_keys, model=model_names, prompt=prompts)
    @settings(max_examples=10, deadline=None)
    def test_anthropic_adapter_validate_uses_api_key(
        self, api_key: str, model: str, prompt: str
    ):
        """
        Property: Anthropic adapter uses API key in validate() method.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = AnthropicAdapter()
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "content": [{"text": "0.88"}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling validate with an API key
                await adapter.validate(prompt, model, api_key)
                
                # Then the API key should be in the x-api-key header
                mock_client.post.assert_called_once()
                call_kwargs = mock_client.post.call_args[1]
                headers = call_kwargs['headers']
                
                assert 'x-api-key' in headers
                assert headers['x-api-key'] == api_key
        
        asyncio.run(test_impl())

    @given(api_key=api_keys, model=model_names, prompt=prompts)
    @settings(max_examples=10, deadline=None)
    def test_local_adapter_does_not_use_api_key(
        self, api_key: str, model: str, prompt: str
    ):
        """
        Property: Local adapter does not require API key authentication.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = LocalAdapter()
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "response": "compressed text"
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling compress (API key is passed but not used)
                await adapter.compress(prompt, model, api_key)
                
                # Then the headers should not contain Authorization or x-api-key
                mock_client.post.assert_called_once()
                call_kwargs = mock_client.post.call_args[1]
                headers = call_kwargs['headers']
                
                assert 'Authorization' not in headers
                assert 'x-api-key' not in headers
        
        asyncio.run(test_impl())

    @given(api_key=api_keys)
    @settings(max_examples=10, deadline=None)
    def test_different_api_keys_produce_different_headers(self, api_key: str):
        """
        Property: Different API keys result in different authentication headers.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = OpenAIAdapter()
            
            # Generate a different API key
            different_api_key = api_key + "_different"
            
            captured_headers = []
            
            # Mock the httpx.AsyncClient to capture requests
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "result"}}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # First call with original API key
                await adapter.compress("test prompt", "gpt-4", api_key)
                captured_headers.append(
                    mock_client.post.call_args[1]['headers']['Authorization']
                )
                
                # Second call with different API key
                mock_client.post.reset_mock()
                await adapter.compress("test prompt", "gpt-4", different_api_key)
                captured_headers.append(
                    mock_client.post.call_args[1]['headers']['Authorization']
                )
            
            # Then the Authorization headers should be different
            assert captured_headers[0] != captured_headers[1]
            assert captured_headers[0] == f"Bearer {api_key}"
            assert captured_headers[1] == f"Bearer {different_api_key}"
        
        asyncio.run(test_impl())

    @given(api_key=api_keys, provider=valid_providers)
    @settings(max_examples=10, deadline=None)
    def test_api_key_is_not_modified_before_use(
        self, api_key: str, provider: Provider
    ):
        """
        Property: API key is used exactly as provided without modification.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = ProviderFactory.create(provider)
            
            # Mock the httpx.AsyncClient to capture the request
            mock_response = MagicMock()
            mock_response.status_code = 200
            
            if provider == Provider.OPENAI:
                mock_response.json.return_value = {
                    "choices": [{"message": {"content": "result"}}]
                }
            elif provider == Provider.ANTHROPIC:
                mock_response.json.return_value = {
                    "content": [{"text": "result"}]
                }
            else:  # LOCAL
                mock_response.json.return_value = {
                    "response": "result"
                }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling compress with an API key
                await adapter.compress("test prompt", "test-model", api_key)
                
                # Then the API key should be used exactly as provided
                if provider == Provider.OPENAI:
                    mock_client.post.assert_called_once()
                    headers = mock_client.post.call_args[1]['headers']
                    assert headers['Authorization'] == f"Bearer {api_key}"
                elif provider == Provider.ANTHROPIC:
                    mock_client.post.assert_called_once()
                    headers = mock_client.post.call_args[1]['headers']
                    assert headers['x-api-key'] == api_key
        
        asyncio.run(test_impl())

    def test_api_key_with_special_characters_is_preserved(self):
        """
        Property: API keys with special characters are preserved exactly.
        
        **Validates: Requirements 6.4**
        """
        # Test with various special characters that might appear in API keys
        special_api_keys = [
            "sk-1234567890abcdef",
            "key_with_underscores",
            "key-with-dashes",
            "key.with.dots",
            "MixedCaseKey123",
        ]
        
        async def test_impl(api_key):
            adapter = OpenAIAdapter()
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{"message": {"content": "result"}}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client.__aenter__.return_value = mock_client
                mock_client.__aexit__.return_value = None
                mock_client.post = AsyncMock(return_value=mock_response)
                mock_client_class.return_value = mock_client
                
                # When calling compress with special character API key
                await adapter.compress("test", "gpt-4", api_key)
                
                # Then the API key should be preserved exactly
                headers = mock_client.post.call_args[1]['headers']
                assert headers['Authorization'] == f"Bearer {api_key}"
        
        for api_key in special_api_keys:
            asyncio.run(test_impl(api_key))

    @given(api_key=api_keys, model=model_names)
    @settings(max_examples=10, deadline=None)
    def test_api_key_used_in_both_compress_and_validate(
        self, api_key: str, model: str
    ):
        """
        Property: The same API key is used for both compress and validate operations.
        
        **Validates: Requirements 6.4**
        """
        async def test_impl():
            adapter = OpenAIAdapter()
            
            captured_auth_headers = []
            
            # Mock responses
            compress_response = MagicMock()
            compress_response.status_code = 200
            compress_response.json.return_value = {
                "choices": [{"message": {"content": "compressed"}}]
            }
            
            validate_response = MagicMock()
            validate_response.status_code = 200
            validate_response.json.return_value = {
                "choices": [{"message": {"content": "0.9"}}]
            }
            
            with patch('httpx.AsyncClient') as mock_client_class:
                # First call: compress
                mock_client1 = AsyncMock()
                mock_client1.__aenter__.return_value = mock_client1
                mock_client1.__aexit__.return_value = None
                mock_client1.post = AsyncMock(return_value=compress_response)
                mock_client_class.return_value = mock_client1
                
                await adapter.compress("test prompt", model, api_key)
                captured_auth_headers.append(
                    mock_client1.post.call_args[1]['headers']['Authorization']
                )
                
                # Second call: validate
                mock_client2 = AsyncMock()
                mock_client2.__aenter__.return_value = mock_client2
                mock_client2.__aexit__.return_value = None
                mock_client2.post = AsyncMock(return_value=validate_response)
                mock_client_class.return_value = mock_client2
                
                await adapter.validate("validation prompt", model, api_key)
                captured_auth_headers.append(
                    mock_client2.post.call_args[1]['headers']['Authorization']
                )
            
            # Then both operations should use the same API key
            assert captured_auth_headers[0] == captured_auth_headers[1]
            assert captured_auth_headers[0] == f"Bearer {api_key}"
        
        asyncio.run(test_impl())
