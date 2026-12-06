"""Base provider adapter interface and factory."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..models import Provider


class ProviderAdapter(ABC):
    """Abstract base class for LLM provider adapters."""
    
    @abstractmethod
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to LLM provider.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier
            api_key: Provider API key
            
        Returns:
            Compressed text from LLM
            
        Raises:
            ProviderError: On API failures
        """
        pass
    
    @abstractmethod
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to LLM provider.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Provider API key
            
        Returns:
            Validation score (0.0 to 1.0)
            
        Raises:
            ProviderError: On API failures
        """
        pass


class ProviderFactory:
    """Factory for creating provider adapter instances."""
    
    @staticmethod
    def create(provider: "Provider") -> ProviderAdapter:
        """
        Create a provider adapter instance.
        
        Args:
            provider: Provider enum value
            
        Returns:
            ProviderAdapter instance for the specified provider
            
        Raises:
            ValueError: If provider is unknown
        """
        from ..models import Provider
        from .openai_adapter import OpenAIAdapter
        from .anthropic_adapter import AnthropicAdapter
        from .gemini_adapter import GeminiAdapter
        from .groq_adapter import GroqAdapter
        from .local_adapter import LocalAdapter
        
        if provider == Provider.OPENAI:
            return OpenAIAdapter()
        elif provider == Provider.ANTHROPIC:
            return AnthropicAdapter()
        elif provider == Provider.GEMINI:
            return GeminiAdapter()
        elif provider == Provider.GROQ:
            return GroqAdapter()
        elif provider == Provider.LOCAL:
            return LocalAdapter()
        else:
            raise ValueError(f"Unknown provider: {provider}")
