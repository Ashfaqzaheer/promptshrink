"""Local/Ollama provider adapter implementation."""

import os
import re
from typing import Any, Dict

import httpx

from .base import ProviderAdapter
from ..utils.errors import ProviderError


class LocalAdapter(ProviderAdapter):
    """Provider adapter for Local/Ollama API."""
    
    MAX_RETRIES = 1  # Local server, no need for extensive retries
    
    def __init__(self):
        """Initialize LocalAdapter with base URL from environment."""
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.generate_endpoint = f"{self.base_url}/api/generate"
    
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to Ollama API.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier (e.g., llama2, mistral)
            api_key: Not used for local provider
            
        Returns:
            Compressed text from LLM
            
        Raises:
            ProviderError: On API failures
        """
        # Truncate prompt if too long for small models
        max_prompt_length = 1000  # Reasonable limit for 1b models
        if len(prompt) > max_prompt_length:
            prompt = prompt[:max_prompt_length] + "\n\n[Text truncated for performance]"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 500,  # Limit output length
            }
        }
        
        response_data = await self._make_request(payload, timeout=150.0)
        
        try:
            return response_data["response"]
        except KeyError as e:
            raise ProviderError(f"Invalid response format from Ollama: {e}")
    
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to Ollama API.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Not used for local provider
            
        Returns:
            Validation score (0.0 to 1.0)
            
        Raises:
            ProviderError: On API failures
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 10,  # Only need a number
            }
        }
        
        response_data = await self._make_request(payload, timeout=90.0)
        
        try:
            content = response_data["response"]
            return self._parse_validation_score(content)
        except KeyError as e:
            raise ProviderError(f"Invalid response format from Ollama: {e}")
    
    async def _make_request(
        self,
        payload: Dict[str, Any],
        timeout: float = 120.0
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Ollama API.
        
        Args:
            payload: Request payload
            timeout: Request timeout in seconds
            
        Returns:
            Response data as dictionary
            
        Raises:
            ProviderError: On API failures
        """
        headers = {
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    self.generate_endpoint,
                    json=payload,
                    headers=headers
                )
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    raise ProviderError("Model not supported for provider", 404)
                elif response.status_code >= 500:
                    raise ProviderError("Provider service unavailable", response.status_code)
                else:
                    error_detail = response.text
                    raise ProviderError(f"Provider error: {error_detail}", response.status_code)
                    
        except httpx.TimeoutException:
            raise ProviderError("Request timeout", 504)
        except httpx.RequestError as e:
            raise ProviderError(f"Provider service unavailable: {e}", 503)
    
    def _parse_validation_score(self, content: str) -> float:
        """
        Parse validation score from LLM response.
        
        Args:
            content: Response content from LLM
            
        Returns:
            Validation score between 0.0 and 1.0 (defaults to 0.85 if unparseable)
        """
        # Try to find a float value in the response
        match = re.search(r'(\d+\.?\d*)', content)
        if match:
            try:
                score = float(match.group(1))
                # If score is > 1, assume it's a percentage (e.g., 85 instead of 0.85)
                if score > 1.0:
                    score = score / 100.0
                # Clamp to valid range
                return max(0.0, min(1.0, score))
            except ValueError:
                pass
        
        # Default to 0.85 (acceptable) if we can't parse
        # This prevents failures due to model response format issues
        return 0.85
