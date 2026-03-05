"""Validation Engine for semantic preservation verification."""

import asyncio
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..providers.base import ProviderAdapter


class ValidationEngine:
    """Engine for validating semantic preservation between original and compressed text."""
    
    VALIDATION_PROMPT_TEMPLATE = """Compare the following two texts and rate their semantic equivalence on a scale of 0.0 to 1.0.

Original:
{original_text}

Compressed:
{compressed_text}

Return only a single float value between 0.0 and 1.0, where:
- 1.0 = Perfect semantic preservation
- 0.85+ = Acceptable preservation
- Below 0.85 = Significant meaning loss

Score:"""
    
    # Simplified prompt for faster local models
    SIMPLE_VALIDATION_PROMPT_TEMPLATE = """Rate semantic similarity 0.0-1.0:
Original: {original_text}
Compressed: {compressed_text}
Score:"""
    
    VALIDATION_TIMEOUT = 90  # seconds (increased for local models)
    SIMPLE_VALIDATION_TIMEOUT = 45  # seconds for simplified validation
    
    async def validate(
        self,
        original_text: str,
        compressed_text: str,
        provider_adapter: "ProviderAdapter",
        model: str,
        api_key: str,
        use_simple_prompt: bool = False
    ) -> float:
        """
        Validate semantic preservation between original and compressed text.
        
        Args:
            original_text: Original input text
            compressed_text: Compressed output text
            provider_adapter: Provider to use for validation
            model: Model name
            api_key: API key for provider
            use_simple_prompt: Use simplified prompt for faster validation
            
        Returns:
            Validation score between 0.0 and 1.0
            
        Raises:
            TimeoutError: If validation takes longer than timeout
            ValueError: If score cannot be parsed from response
        """
        # Choose prompt template and timeout based on mode
        if use_simple_prompt:
            prompt_template = self.SIMPLE_VALIDATION_PROMPT_TEMPLATE
            timeout = self.SIMPLE_VALIDATION_TIMEOUT
        else:
            prompt_template = self.VALIDATION_PROMPT_TEMPLATE
            timeout = self.VALIDATION_TIMEOUT
        
        # Truncate texts if too long (for local models)
        max_text_length = 200 if use_simple_prompt else 500
        truncated_original = original_text[:max_text_length]
        truncated_compressed = compressed_text[:max_text_length]
        
        # Build validation prompt
        prompt = prompt_template.format(
            original_text=truncated_original,
            compressed_text=truncated_compressed
        )
        
        # Call provider with timeout
        try:
            score = await asyncio.wait_for(
                provider_adapter.validate(prompt, model, api_key),
                timeout=timeout
            )
            
            # Ensure score is within valid range
            score = max(0.0, min(1.0, score))
            
            return score
            
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Validation timed out after {timeout} seconds"
            )
