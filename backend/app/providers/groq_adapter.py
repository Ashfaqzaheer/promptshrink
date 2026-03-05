"""Groq provider adapter implementation."""

import asyncio
import re
from typing import Any, Dict

import httpx

from .base import ProviderAdapter
from ..utils.errors import ProviderError


class GroqAdapter(ProviderAdapter):
    """Provider adapter for Groq API."""
    
    BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1.0
    
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to Groq API.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier (e.g., llama-3.3-70b-versatile, llama-3.1-8b-instant, openai/gpt-oss-120b, openai/gpt-oss-20b)
            api_key: Groq API key
            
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
            "temperature": 0.3
        }
        
        response_data = await self._make_request(payload, api_key)
        
        try:
            return response_data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Groq: {e}")
    
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to Groq API.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Groq API key
            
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
            "temperature": 0.0
        }
        
        response_data = await self._make_request(payload, api_key)
        
        try:
            content = response_data["choices"][0]["message"]["content"]
            return self._parse_validation_score(content)
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Groq: {e}")
    
    async def _make_request(
        self,
        payload: Dict[str, Any],
        api_key: str
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Groq API with retry logic.
        
        Args:
            payload: Request payload
            api_key: Groq API key
            
        Returns:
            Response data as dictionary
            
        Raises:
            ProviderError: On API failures
        """
        # Ensure API key is properly encoded (remove any non-ASCII characters)
        # This handles cases where users might accidentally include emojis or special characters
        try:
            api_key_clean = api_key.encode('ascii').decode('ascii')
        except UnicodeEncodeError:
            # If API key contains non-ASCII characters, strip them
            api_key_clean = api_key.encode('ascii', errors='ignore').decode('ascii')
        
        headers = {
            "Authorization": f"Bearer {api_key_clean}",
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
