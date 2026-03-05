"""
Token Engine for counting tokens and calculating costs.
"""
import json
import tiktoken
from pathlib import Path
from typing import Dict, Any


class TokenEngine:
    """Handles token counting and cost calculation using tiktoken."""
    
    def __init__(self, pricing_config_path: str = "config/pricing.json"):
        """
        Initialize Token Engine with pricing configuration.
        
        Args:
            pricing_config_path: Path to pricing JSON configuration file
        """
        self.pricing_config_path = pricing_config_path
        self.pricing_data: Dict[str, Dict[str, Dict[str, float]]] = {}
        self._load_pricing()
    
    def _load_pricing(self) -> None:
        """Load pricing data from JSON configuration file."""
        try:
            with open(self.pricing_config_path, 'r') as f:
                self.pricing_data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Pricing configuration not found at {self.pricing_config_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in pricing configuration: {e}")
    
    async def reload_pricing(self) -> None:
        """Hot-reload pricing configuration without restart."""
        self._load_pricing()
    
    def count_tokens(self, text: str, model: str) -> int:
        """
        Count tokens using tiktoken library.
        
        Args:
            text: Text to tokenize
            model: Model name for tokenizer selection
            
        Returns:
            Token count as non-negative integer
        """
        if not text:
            return 0
        
        try:
            # Try to get encoding for specific model
            encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fall back to cl100k_base (used by gpt-4, gpt-3.5-turbo)
            encoding = tiktoken.get_encoding("cl100k_base")
        
        tokens = encoding.encode(text)
        return len(tokens)
    
    def calculate_cost(
        self,
        tokens: int,
        model: str,
        provider: str,
        is_input: bool = True
    ) -> float:
        """
        Calculate cost based on token count using formula: (tokens / 1000) * model_rate.
        
        Args:
            tokens: Number of tokens
            model: Model name
            provider: Provider name (openai, anthropic, local)
            is_input: Whether tokens are input (vs output)
            
        Returns:
            Cost in USD
            
        Raises:
            ValueError: When pricing not available for model
        """
        if tokens < 0:
            raise ValueError("Token count cannot be negative")
        
        # Get provider pricing
        if provider not in self.pricing_data:
            raise ValueError(f"Pricing not available for provider: {provider}")
        
        provider_pricing = self.pricing_data[provider]
        
        # For local provider, use default pricing
        if provider == "local":
            model = "default"
        
        # Get model pricing
        if model not in provider_pricing:
            raise ValueError(f"Pricing not available for model: {model}")
        
        model_pricing = provider_pricing[model]
        
        # Get rate based on input/output
        rate_key = "input_cost_per_1k_tokens" if is_input else "output_cost_per_1k_tokens"
        if rate_key not in model_pricing:
            raise ValueError(f"Pricing rate not found for {rate_key}")
        
        rate = model_pricing[rate_key]
        
        # Calculate cost: (tokens / 1000) * rate
        cost = (tokens / 1000.0) * rate
        return cost
    
    def calculate_tokens_saved(self, original_tokens: int, compressed_tokens: int) -> int:
        """
        Calculate tokens saved.
        
        Args:
            original_tokens: Original token count
            compressed_tokens: Compressed token count
            
        Returns:
            Tokens saved (original - compressed)
        """
        return original_tokens - compressed_tokens
    
    def calculate_cost_saved(self, original_cost: float, compressed_cost: float) -> float:
        """
        Calculate cost saved.
        
        Args:
            original_cost: Original cost in USD
            compressed_cost: Compressed cost in USD
            
        Returns:
            Cost saved (original - compressed)
        """
        return original_cost - compressed_cost
    
    def calculate_savings_percentage(self, tokens_saved: int, original_tokens: int) -> float:
        """
        Calculate savings percentage.
        
        Args:
            tokens_saved: Number of tokens saved
            original_tokens: Original token count
            
        Returns:
            Savings percentage: (tokens_saved / original_tokens) * 100
        """
        if original_tokens == 0:
            return 0.0
        
        percentage = (tokens_saved / original_tokens) * 100.0
        return max(0.0, min(100.0, percentage))  # Clamp between 0 and 100
