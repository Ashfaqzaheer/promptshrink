"""Anthropic provider adapter implementation."""

import asyncio
import re
from typing import Any, Dict

import httpx

from .base import ProviderAdapter
from ..utils.errors import ProviderError


class AnthropicAdapter(ProviderAdapter):
    """Provider adapter for Anthropic API."""
    
    BASE_URL = "https://api.anthropic.com/v1/messages"
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1.0
    ANTHROPIC_VERSION = "2023-06-01"
    
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to Anthropic API.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier (e.g., claude-3-opus, claude-3-sonnet)
            api_key: Anthropic API key
            
        Returns:
            Compressed text from LLM
            
        Raises:
            ProviderError: On API failures
        """
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 4096,
            "temperature": 0.3
        }
        
        response_data = await self._make_request(payload, api_key)
        
        try:
            return response_data["content"][0]["text"]
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Anthropic: {e}")
    
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to Anthropic API.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Anthropic API key
            
        Returns:
            Validation score (0.0 to 1.0)
            
        Raises:
            ProviderError: On API failures
        """
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 256,
            "temperature": 0.0
        }
        
        response_data = await self._make_request(payload, api_key)
        
        try:
            content = response_data["content"][0]["text"]
            return self._parse_validation_score(content)
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Anthropic: {e}")
    
    async def _make_request(
        self,
        payload: Dict[str, Any],
        api_key: str
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Anthropic API with retry logic.
        
        Args:
            payload: Request payload
            api_key: Anthropic API key
            
        Returns:
            Response data as dictionary
            
        Raises:
            ProviderError: On API failures
        """
        # Ensure API key is properly encoded (remove any non-ASCII characters)
        try:
            api_key_clean = api_key.encode('ascii').decode('ascii')
        except UnicodeEncodeError:
            api_key_clean = api_key.encode('ascii', errors='ignore').decode('ascii')
        
        headers = {
            "x-api-key": api_key_clean,
            "anthropic-version": self.ANTHROPIC_VERSION,
            "Content-Type": "application/json"
        }
        
        retry_delay = self.INITIAL_RETRY_DELAY
        last_exception = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        self.BASE_URL,
                        json=payload,
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        return response.json()
                    elif response.status_code == 401:
                        raise ProviderError("Invalid API key for provider", 401)
                    elif response.status_code == 404:
                        raise ProviderError("Model not supported for provider", 404)
                    elif response.status_code == 429:
                        # Rate limit - retry with backoff
                        if attempt < self.MAX_RETRIES - 1:
                            await asyncio.sleep(retry_delay)
                            retry_delay *= 2
                            continue
                        raise ProviderError("Provider service unavailable", 429)
                    elif response.status_code >= 500:
                        raise ProviderError("Provider service unavailable", response.status_code)
                    else:
                        error_detail = response.text
                        raise ProviderError(f"Provider error: {error_detail}", response.status_code)
                        
            except httpx.TimeoutException:
                last_exception = ProviderError("Request timeout", 504)
                if attempt < self.MAX_RETRIES - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                raise last_exception
            except httpx.RequestError as e:
                last_exception = ProviderError(f"Provider service unavailable: {e}", 503)
                if attempt < self.MAX_RETRIES - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                raise last_exception
        
        # Should not reach here, but just in case
        if last_exception:
            raise last_exception
        raise ProviderError("Provider service unavailable", 503)
    
    def _parse_validation_score(self, content: str) -> float:
        """
        Parse validation score from LLM response.
        
        Args:
            content: Response content from LLM
            
        Returns:
            Validation score between 0.0 and 1.0
            
        Raises:
            ProviderError: If score cannot be parsed
        """
        # Try to find a float value in the response
        match = re.search(r'(\d+\.?\d*)', content)
        if match:
            try:
                score = float(match.group(1))
                # Clamp to valid range
                return max(0.0, min(1.0, score))
            except ValueError:
                pass
        
        raise ProviderError("Could not parse validation score from response")
