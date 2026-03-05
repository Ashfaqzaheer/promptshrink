"""
Property-Based Tests for Rate Limit Retry Logic

**Validates: Requirements 30.5**
"""
import asyncio
import time
from unittest.mock import AsyncMock, patch, MagicMock

import httpx
import pytest
from hypothesis import given, strategies as st, settings

from app.providers.openai_adapter import OpenAIAdapter
from app.providers.anthropic_adapter import AnthropicAdapter
from app.utils.errors import ProviderError


# Strategies for generating test data
valid_prompts = st.text(min_size=10, max_size=100)
valid_models = st.sampled_from(["gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet"])
valid_api_keys = st.text(min_size=20, max_size=50, alphabet=st.characters(min_codepoint=65, max_codepoint=122))


class TestRateLimitRetryLogic:
    """
    Property 51: Rate Limit Retry Logic
    
    For any provider adapter, when a rate limit error (429) is encountered,
    the adapter should retry the request with exponential backoff up to 3 times.
    """

    @pytest.mark.asyncio
    @given(
        prompt=valid_prompts,
        model=valid_models,
        api_key=valid_api_keys
    )
    @settings(max_examples=10, deadline=5000)
    async def test_openai_retries_on_rate_limit_with_exponential_backoff(
        self,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: OpenAI adapter retries up to 3 times with exponential backoff on 429 errors.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        # Mock response that always returns 429 (rate limit)
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        
        call_times = []
        
        async def mock_post(*args, **kwargs):
            call_times.append(time.time())
            return mock_response
        
        # When making a request that encounters rate limits
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError) as exc_info:
                await adapter.compress(prompt, model, api_key)
        
        # Then it should retry exactly 3 times (MAX_RETRIES)
        assert len(call_times) == 3
        
        # And the error message should indicate service unavailability
        assert "Provider service unavailable" in str(exc_info.value)
        
        # And delays should follow exponential backoff pattern
        if len(call_times) >= 2:
            delay1 = call_times[1] - call_times[0]
            # First retry should wait approximately 1 second (INITIAL_RETRY_DELAY)
            assert 0.9 <= delay1 <= 1.5
        
        if len(call_times) >= 3:
            delay2 = call_times[2] - call_times[1]
            # Second retry should wait approximately 2 seconds (doubled)
            assert 1.8 <= delay2 <= 2.5

    @pytest.mark.asyncio
    @given(
        prompt=valid_prompts,
        model=valid_models,
        api_key=valid_api_keys
    )
    @settings(max_examples=10, deadline=5000)
    async def test_anthropic_retries_on_rate_limit_with_exponential_backoff(
        self,
        prompt: str,
        model: str,
        api_key: str
    ):
        """
        Property: Anthropic adapter retries up to 3 times with exponential backoff on 429 errors.
        
        **Validates: Requirements 30.5**
        """
        adapter = AnthropicAdapter()
        
        # Mock response that always returns 429 (rate limit)
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        
        call_times = []
        
        async def mock_post(*args, **kwargs):
            call_times.append(time.time())
            return mock_response
        
        # When making a request that encounters rate limits
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError) as exc_info:
                await adapter.compress(prompt, model, api_key)
        
        # Then it should retry exactly 3 times (MAX_RETRIES)
        assert len(call_times) == 3
        
        # And the error message should indicate service unavailability
        assert "Provider service unavailable" in str(exc_info.value)
        
        # And delays should follow exponential backoff pattern
        if len(call_times) >= 2:
            delay1 = call_times[1] - call_times[0]
            # First retry should wait approximately 1 second (INITIAL_RETRY_DELAY)
            assert 0.9 <= delay1 <= 1.5
        
        if len(call_times) >= 3:
            delay2 = call_times[2] - call_times[1]
            # Second retry should wait approximately 2 seconds (doubled)
            assert 1.8 <= delay2 <= 2.5

    @pytest.mark.asyncio
    async def test_openai_succeeds_on_second_retry_after_rate_limit(self):
        """
        Property: Adapter succeeds if rate limit resolves before max retries.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        call_count = 0
        
        async def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # First two calls return 429, third succeeds
            if call_count <= 2:
                mock_response = MagicMock()
                mock_response.status_code = 429
                mock_response.text = "Rate limit exceeded"
                return mock_response
            else:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "choices": [
                        {
                            "message": {
                                "content": "Compressed text"
                            }
                        }
                    ]
                }
                return mock_response
        
        # When making a request that encounters rate limits but eventually succeeds
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            result = await adapter.compress("Test prompt", "gpt-4", "test-key")
        
        # Then it should succeed after retries
        assert result == "Compressed text"
        
        # And it should have made exactly 3 calls (2 failures + 1 success)
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_anthropic_succeeds_on_first_retry_after_rate_limit(self):
        """
        Property: Adapter succeeds on first retry if rate limit resolves quickly.
        
        **Validates: Requirements 30.5**
        """
        adapter = AnthropicAdapter()
        
        call_count = 0
        
        async def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # First call returns 429, second succeeds
            if call_count == 1:
                mock_response = MagicMock()
                mock_response.status_code = 429
                mock_response.text = "Rate limit exceeded"
                return mock_response
            else:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "content": [
                        {
                            "text": "Compressed text"
                        }
                    ]
                }
                return mock_response
        
        # When making a request that encounters rate limit but succeeds on retry
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            result = await adapter.compress("Test prompt", "claude-3-opus", "test-key")
        
        # Then it should succeed after one retry
        assert result == "Compressed text"
        
        # And it should have made exactly 2 calls (1 failure + 1 success)
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_logic_applies_to_validate_method(self):
        """
        Property: Retry logic applies to both compress() and validate() methods.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        call_count = 0
        
        async def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # All calls return 429
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.text = "Rate limit exceeded"
            return mock_response
        
        # When making a validate request that encounters rate limits
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError):
                await adapter.validate("Test prompt", "gpt-4", "test-key")
        
        # Then it should retry 3 times for validate() as well
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_timeout_errors_also_trigger_retry_with_backoff(self):
        """
        Property: Timeout errors trigger the same retry logic as rate limits.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        call_times = []
        
        async def mock_post(*args, **kwargs):
            call_times.append(time.time())
            raise httpx.TimeoutException("Request timeout")
        
        # When making a request that times out
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError) as exc_info:
                await adapter.compress("Test prompt", "gpt-4", "test-key")
        
        # Then it should retry 3 times
        assert len(call_times) == 3
        
        # And the error should be about timeout
        assert "Request timeout" in str(exc_info.value)
        
        # And delays should follow exponential backoff
        if len(call_times) >= 2:
            delay1 = call_times[1] - call_times[0]
            assert 0.9 <= delay1 <= 1.5

    @pytest.mark.asyncio
    async def test_request_errors_trigger_retry_with_backoff(self):
        """
        Property: Network errors trigger retry logic with exponential backoff.
        
        **Validates: Requirements 30.5**
        """
        adapter = AnthropicAdapter()
        
        call_count = 0
        
        async def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise httpx.RequestError("Network error")
        
        # When making a request that encounters network errors
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError) as exc_info:
                await adapter.compress("Test prompt", "claude-3-opus", "test-key")
        
        # Then it should retry 3 times
        assert call_count == 3
        
        # And the error should indicate service unavailability
        assert "Provider service unavailable" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_non_retryable_errors_fail_immediately(self):
        """
        Property: Non-retryable errors (401, 404) fail immediately without retry.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        call_count = 0
        
        async def mock_post(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            # Return 401 (invalid API key)
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.text = "Invalid API key"
            return mock_response
        
        # When making a request with invalid credentials
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError) as exc_info:
                await adapter.compress("Test prompt", "gpt-4", "test-key")
        
        # Then it should fail immediately without retries
        assert call_count == 1
        
        # And the error should indicate invalid API key
        assert "Invalid API key for provider" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_max_retries_constant_is_three(self):
        """
        Property: MAX_RETRIES constant is set to 3 for all adapters.
        
        **Validates: Requirements 30.5**
        """
        # When checking the MAX_RETRIES constant
        openai_adapter = OpenAIAdapter()
        anthropic_adapter = AnthropicAdapter()
        
        # Then it should be 3 for all adapters
        assert openai_adapter.MAX_RETRIES == 3
        assert anthropic_adapter.MAX_RETRIES == 3

    @pytest.mark.asyncio
    async def test_initial_retry_delay_is_one_second(self):
        """
        Property: INITIAL_RETRY_DELAY is set to 1.0 seconds for all adapters.
        
        **Validates: Requirements 30.5**
        """
        # When checking the INITIAL_RETRY_DELAY constant
        openai_adapter = OpenAIAdapter()
        anthropic_adapter = AnthropicAdapter()
        
        # Then it should be 1.0 second for all adapters
        assert openai_adapter.INITIAL_RETRY_DELAY == 1.0
        assert anthropic_adapter.INITIAL_RETRY_DELAY == 1.0

    @pytest.mark.asyncio
    async def test_exponential_backoff_doubles_delay_each_time(self):
        """
        Property: Exponential backoff doubles the delay after each retry.
        
        **Validates: Requirements 30.5**
        """
        adapter = OpenAIAdapter()
        
        call_times = []
        
        async def mock_post(*args, **kwargs):
            call_times.append(time.time())
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.text = "Rate limit exceeded"
            return mock_response
        
        # When making a request that encounters rate limits
        with patch('httpx.AsyncClient') as mock_client:
            mock_instance = AsyncMock()
            mock_instance.post = mock_post
            mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_instance
            
            with pytest.raises(ProviderError):
                await adapter.compress("Test prompt", "gpt-4", "test-key")
        
        # Then delays should approximately double each time
        # First delay: ~1 second, Second delay: ~2 seconds
        if len(call_times) >= 3:
            delay1 = call_times[1] - call_times[0]
            delay2 = call_times[2] - call_times[1]
            
            # Second delay should be approximately double the first
            ratio = delay2 / delay1
            assert 1.8 <= ratio <= 2.2  # Allow some tolerance for timing
