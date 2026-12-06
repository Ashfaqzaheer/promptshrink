"""Google Gemini provider adapter implementation."""

import asyncio
import re
from typing import Any, Dict

import httpx

from .base import ProviderAdapter
from ..utils.errors import ProviderError


class GeminiAdapter(ProviderAdapter):
    """Provider adapter for Google Gemini API."""
    
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1.0
    
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to Gemini API.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier (e.g., gemini-pro, gemini-1.5-pro)
            api_key: Google API key
            
        Returns:
            Compressed text from LLM
            
        Raises:
            ProviderError: On API failures
        """
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 8192
            }
        }
        
        response_data = await self._make_request(payload, model, api_key)
        
        try:
            return response_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Gemini: {e}")
    
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to Gemini API.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Google API key
            
        Returns:
            Validation score (0.0 to 1.0)
            
        Raises:
            ProviderError: On API failures
        """
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.0,
                "maxOutputTokens": 100
            }
        }
        
        response_data = await self._make_request(payload, model, api_key)
        
        try:
            content = response_data["candidates"][0]["content"]["parts"][0]["text"]
            return self._parse_validation_score(content)
        except (KeyError, IndexError) as e:
            raise ProviderError(f"Invalid response format from Gemini: {e}")
    
    async def _make_request(
        self,
        payload: Dict[str, Any],
        model: str,
        api_key: str
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Gemini API with retry logic.
        
        Args:
            payload: Request payload
            model: Model identifier
            api_key: Google API key
            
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
        
        # Gemini uses API key as query parameter
        url = f"{self.BASE_URL}/{model}:generateContent?key={api_key_clean}"
        
        headers = {
            "Content-Type": "application/json"
        }
        
        retry_delay = self.INITIAL_RETRY_DELAY
        last_exception = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        url,
                        json=payload,
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        return response.json()
                    elif response.status_code == 400:
                        error_data = response.json()
                        error_message = error_data.get("error", {}).get("message", "Bad request")
                        if "API_KEY_INVALID" in error_message or "invalid" in error_message.lower():
                            raise ProviderError("Invalid API key for provider", 401)
                        raise ProviderError(f"Provider error: {error_message}", 400)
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
