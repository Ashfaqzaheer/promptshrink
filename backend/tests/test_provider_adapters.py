"""
Unit tests for Provider Adapters.

Tests cover:
- Successful compression and validation
- Invalid API key error handling
- Unsupported model error handling
- Provider unavailable error handling
- Timeout error handling
- Uses pytest-httpx for mocking HTTP requests
"""
import pytest
from pytest_httpx import HTTPXMock

from app.providers.openai_adapter import OpenAIAdapter
from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.local_adapter import LocalAdapter
from app.utils.errors import ProviderError


class TestOpenAIAdapter:
    """Test OpenAI provider adapter."""
    
    @pytest.mark.asyncio
    async def test_compress_success(self, httpx_mock: HTTPXMock):
        """Test successful compression request."""
        # Mock successful OpenAI response
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Compressed text output"
                        }
                    }
                ]
            },
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert result == "Compressed text output"
        
        # Verify request was made with correct headers
        request = httpx_mock.get_request()
        assert request.headers["Authorization"] == "Bearer test-api-key"
        assert request.headers["Content-Type"] == "application/json"
    
    @pytest.mark.asyncio
    async def test_validate_success(self, httpx_mock: HTTPXMock):
        """Test successful validation request."""
        # Mock successful OpenAI response with validation score
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={
                "choices": [
                    {
                        "message": {
                            "content": "0.92"
                        }
                    }
                ]
            },
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        score = await adapter.validate(
            prompt="Validation prompt",
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.92
    
    @pytest.mark.asyncio
    async def test_validate_score_clamping(self, httpx_mock: HTTPXMock):
        """Test that validation scores are clamped to [0.0, 1.0] range."""
        # Mock response with score > 1.0
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={
                "choices": [
                    {
                        "message": {
                            "content": "1.5"
                        }
                    }
                ]
            },
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        score = await adapter.validate(
            prompt="Validation prompt",
            model="gpt-4",
            api_key="test-api-key"
        )
        
        # Score should be clamped to 1.0
        assert score == 1.0
    
    @pytest.mark.asyncio
    async def test_invalid_api_key(self, httpx_mock: HTTPXMock):
        """Test handling of invalid API key error."""
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            status_code=401,
            json={"error": {"message": "Invalid API key"}}
        )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="gpt-4",
                api_key="invalid-key"
            )
        
        assert exc_info.value.message == "Invalid API key for provider"
        assert exc_info.value.status_code == 401
    
    @pytest.mark.asyncio
    async def test_unsupported_model(self, httpx_mock: HTTPXMock):
        """Test handling of unsupported model error."""
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            status_code=404,
            json={"error": {"message": "Model not found"}}
        )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="nonexistent-model",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Model not supported for provider"
        assert exc_info.value.status_code == 404
    
    @pytest.mark.asyncio
    async def test_provider_unavailable(self, httpx_mock: HTTPXMock):
        """Test handling of provider service unavailable error."""
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            status_code=503,
            text="Service Unavailable"
        )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="gpt-4",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Provider service unavailable"
        assert exc_info.value.status_code == 503
    
    @pytest.mark.asyncio
    async def test_timeout_error(self, httpx_mock: HTTPXMock):
        """Test handling of timeout error."""
        import httpx
        
        # Mock timeout exception for all retry attempts
        for _ in range(3):
            httpx_mock.add_exception(
                httpx.TimeoutException("Request timed out")
            )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="gpt-4",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Request timeout"
        assert exc_info.value.status_code == 504
    
    @pytest.mark.asyncio
    async def test_rate_limit_retry_success(self, httpx_mock: HTTPXMock):
        """Test that rate limit errors trigger retry with exponential backoff."""
        # First request returns 429, second succeeds
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            status_code=429,
            json={"error": {"message": "Rate limit exceeded"}}
        )
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Compressed text output"
                        }
                    }
                ]
            },
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert result == "Compressed text output"
        
        # Verify two requests were made
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
    
    @pytest.mark.asyncio
    async def test_rate_limit_max_retries_exceeded(self, httpx_mock: HTTPXMock):
        """Test that max retries are respected for rate limit errors."""
        # All requests return 429
        for _ in range(3):
            httpx_mock.add_response(
                url="https://api.openai.com/v1/chat/completions",
                method="POST",
                status_code=429,
                json={"error": {"message": "Rate limit exceeded"}}
            )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="gpt-4",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Provider service unavailable"
        assert exc_info.value.status_code == 429
        
        # Verify all 3 retries were attempted
        requests = httpx_mock.get_requests()
        assert len(requests) == 3
    
    @pytest.mark.asyncio
    async def test_invalid_response_format(self, httpx_mock: HTTPXMock):
        """Test handling of invalid response format."""
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={"invalid": "response"},
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="gpt-4",
                api_key="test-api-key"
            )
        
        assert "Invalid response format from OpenAI" in exc_info.value.message
    
    @pytest.mark.asyncio
    async def test_validation_score_parsing_error(self, httpx_mock: HTTPXMock):
        """Test handling of unparseable validation score."""
        httpx_mock.add_response(
            url="https://api.openai.com/v1/chat/completions",
            method="POST",
            json={
                "choices": [
                    {
                        "message": {
                            "content": "No numeric score here"
                        }
                    }
                ]
            },
            status_code=200
        )
        
        adapter = OpenAIAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.validate(
                prompt="Validation prompt",
                model="gpt-4",
                api_key="test-api-key"
            )
        
        assert "Could not parse validation score" in exc_info.value.message


class TestAnthropicAdapter:
    """Test Anthropic provider adapter."""
    
    @pytest.mark.asyncio
    async def test_compress_success(self, httpx_mock: HTTPXMock):
        """Test successful compression request."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            json={
                "content": [
                    {
                        "text": "Compressed text output"
                    }
                ]
            },
            status_code=200
        )
        
        adapter = AnthropicAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="claude-3-opus",
            api_key="test-api-key"
        )
        
        assert result == "Compressed text output"
        
        # Verify request was made with correct headers
        request = httpx_mock.get_request()
        assert request.headers["x-api-key"] == "test-api-key"
        assert request.headers["anthropic-version"] == "2023-06-01"
        assert request.headers["Content-Type"] == "application/json"
    
    @pytest.mark.asyncio
    async def test_validate_success(self, httpx_mock: HTTPXMock):
        """Test successful validation request."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            json={
                "content": [
                    {
                        "text": "0.88"
                    }
                ]
            },
            status_code=200
        )
        
        adapter = AnthropicAdapter()
        score = await adapter.validate(
            prompt="Validation prompt",
            model="claude-3-sonnet",
            api_key="test-api-key"
        )
        
        assert score == 0.88
    
    @pytest.mark.asyncio
    async def test_invalid_api_key(self, httpx_mock: HTTPXMock):
        """Test handling of invalid API key error."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            status_code=401,
            json={"error": {"message": "Invalid API key"}}
        )
        
        adapter = AnthropicAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="claude-3-opus",
                api_key="invalid-key"
            )
        
        assert exc_info.value.message == "Invalid API key for provider"
        assert exc_info.value.status_code == 401
    
    @pytest.mark.asyncio
    async def test_unsupported_model(self, httpx_mock: HTTPXMock):
        """Test handling of unsupported model error."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            status_code=404,
            json={"error": {"message": "Model not found"}}
        )
        
        adapter = AnthropicAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="nonexistent-model",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Model not supported for provider"
        assert exc_info.value.status_code == 404
    
    @pytest.mark.asyncio
    async def test_provider_unavailable(self, httpx_mock: HTTPXMock):
        """Test handling of provider service unavailable error."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            status_code=500,
            text="Internal Server Error"
        )
        
        adapter = AnthropicAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="claude-3-opus",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Provider service unavailable"
        assert exc_info.value.status_code == 500
    
    @pytest.mark.asyncio
    async def test_timeout_error(self, httpx_mock: HTTPXMock):
        """Test handling of timeout error."""
        import httpx
        
        # Mock timeout exception for all retry attempts
        for _ in range(3):
            httpx_mock.add_exception(
                httpx.TimeoutException("Request timed out")
            )
        
        adapter = AnthropicAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="claude-3-opus",
                api_key="test-api-key"
            )
        
        assert exc_info.value.message == "Request timeout"
        assert exc_info.value.status_code == 504
    
    @pytest.mark.asyncio
    async def test_rate_limit_retry_success(self, httpx_mock: HTTPXMock):
        """Test that rate limit errors trigger retry with exponential backoff."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            status_code=429,
            json={"error": {"message": "Rate limit exceeded"}}
        )
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            json={
                "content": [
                    {
                        "text": "Compressed text output"
                    }
                ]
            },
            status_code=200
        )
        
        adapter = AnthropicAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="claude-3-opus",
            api_key="test-api-key"
        )
        
        assert result == "Compressed text output"
        
        # Verify two requests were made
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
    
    @pytest.mark.asyncio
    async def test_invalid_response_format(self, httpx_mock: HTTPXMock):
        """Test handling of invalid response format."""
        httpx_mock.add_response(
            url="https://api.anthropic.com/v1/messages",
            method="POST",
            json={"invalid": "response"},
            status_code=200
        )
        
        adapter = AnthropicAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="claude-3-opus",
                api_key="test-api-key"
            )
        
        assert "Invalid response format from Anthropic" in exc_info.value.message


class TestLocalAdapter:
    """Test Local/Ollama provider adapter."""
    
    @pytest.mark.asyncio
    async def test_compress_success(self, httpx_mock: HTTPXMock):
        """Test successful compression request."""
        httpx_mock.add_response(
            url="http://localhost:11434/api/generate",
            method="POST",
            json={
                "response": "Compressed text output"
            },
            status_code=200
        )
        
        adapter = LocalAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="llama2",
            api_key=""  # Not used for local
        )
        
        assert result == "Compressed text output"
        
        # Verify request was made without authentication header
        request = httpx_mock.get_request()
        assert "Authorization" not in request.headers
        assert "x-api-key" not in request.headers
    
    @pytest.mark.asyncio
    async def test_validate_success(self, httpx_mock: HTTPXMock):
        """Test successful validation request."""
        httpx_mock.add_response(
            url="http://localhost:11434/api/generate",
            method="POST",
            json={
                "response": "0.95"
            },
            status_code=200
        )
        
        adapter = LocalAdapter()
        score = await adapter.validate(
            prompt="Validation prompt",
            model="llama2",
            api_key=""
        )
        
        assert score == 0.95
    
    @pytest.mark.asyncio
    async def test_custom_base_url(self, httpx_mock: HTTPXMock, monkeypatch):
        """Test using custom OLLAMA_BASE_URL from environment."""
        monkeypatch.setenv("OLLAMA_BASE_URL", "http://custom-host:8080")
        
        httpx_mock.add_response(
            url="http://custom-host:8080/api/generate",
            method="POST",
            json={
                "response": "Compressed text output"
            },
            status_code=200
        )
        
        adapter = LocalAdapter()
        result = await adapter.compress(
            prompt="Test prompt",
            model="llama2",
            api_key=""
        )
        
        assert result == "Compressed text output"
    
    @pytest.mark.asyncio
    async def test_unsupported_model(self, httpx_mock: HTTPXMock):
        """Test handling of unsupported model error."""
        httpx_mock.add_response(
            url="http://localhost:11434/api/generate",
            method="POST",
            status_code=404,
            json={"error": "Model not found"}
        )
        
        adapter = LocalAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="nonexistent-model",
                api_key=""
            )
        
        assert exc_info.value.message == "Model not supported for provider"
        assert exc_info.value.status_code == 404
    
    @pytest.mark.asyncio
    async def test_provider_unavailable(self, httpx_mock: HTTPXMock):
        """Test handling of provider service unavailable error."""
        httpx_mock.add_response(
            url="http://localhost:11434/api/generate",
            method="POST",
            status_code=503,
            text="Service Unavailable"
        )
        
        adapter = LocalAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="llama2",
                api_key=""
            )
        
        assert exc_info.value.message == "Provider service unavailable"
        assert exc_info.value.status_code == 503
    
    @pytest.mark.asyncio
    async def test_timeout_error(self, httpx_mock: HTTPXMock):
        """Test handling of timeout error."""
        import httpx
        
        httpx_mock.add_exception(
            httpx.TimeoutException("Request timed out")
        )
        
        adapter = LocalAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="llama2",
                api_key=""
            )
        
        assert exc_info.value.message == "Request timeout"
        assert exc_info.value.status_code == 504
    
    @pytest.mark.asyncio
    async def test_connection_error(self, httpx_mock: HTTPXMock):
        """Test handling of connection error."""
        import httpx
        
        httpx_mock.add_exception(
            httpx.ConnectError("Connection refused")
        )
        
        adapter = LocalAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="llama2",
                api_key=""
            )
        
        assert "Provider service unavailable" in exc_info.value.message
        assert exc_info.value.status_code == 503
    
    @pytest.mark.asyncio
    async def test_invalid_response_format(self, httpx_mock: HTTPXMock):
        """Test handling of invalid response format."""
        httpx_mock.add_response(
            url="http://localhost:11434/api/generate",
            method="POST",
            json={"invalid": "response"},
            status_code=200
        )
        
        adapter = LocalAdapter()
        
        with pytest.raises(ProviderError) as exc_info:
            await adapter.compress(
                prompt="Test prompt",
                model="llama2",
                api_key=""
            )
        
        assert "Invalid response format from Ollama" in exc_info.value.message
