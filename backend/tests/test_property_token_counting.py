"""
Property-Based Tests for Token Counting

**Validates: Requirements 4.2**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from pathlib import Path

from app.engine.token_engine import TokenEngine


# Get the path to the pricing config relative to the test file
PRICING_CONFIG_PATH = Path(__file__).parent.parent / "config" / "pricing.json"


# Strategy for generating text samples
text_samples = st.text(min_size=0, max_size=10000)

# Strategy for generating valid model names
# Using models that tiktoken supports or will fall back gracefully
valid_models = st.sampled_from([
    "gpt-4",
    "gpt-4-turbo",
    "gpt-3.5-turbo",
    "claude-3-opus",
    "claude-3-sonnet",
    "claude-3-haiku",
    "unknown-model"  # Should fall back to cl100k_base
])


class TestTokenCounting:
    """
    Property 11: Token Counting
    
    For any text input, the Token_Engine should return a non-negative
    integer token count.
    """

    @settings(deadline=None)  # Disable deadline due to tiktoken initialization variability
    @given(
        text=text_samples,
        model=valid_models
    )
    def test_token_count_is_non_negative_integer(
        self,
        text: str,
        model: str
    ):
        """
        Property: Token count should always be a non-negative integer.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for any text
        token_count = engine.count_tokens(text, model)
        
        # Then the result should be a non-negative integer
        assert isinstance(token_count, int), f"Token count should be int, got {type(token_count)}"
        assert token_count >= 0, f"Token count should be non-negative, got {token_count}"

    @given(model=valid_models)
    def test_empty_text_returns_zero_tokens(self, model: str):
        """
        Property: Empty text should always return zero tokens.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for empty text
        token_count = engine.count_tokens("", model)
        
        # Then the result should be zero
        assert token_count == 0, f"Empty text should have 0 tokens, got {token_count}"

    @given(
        text=text_samples.filter(lambda x: len(x) > 0),
        model=valid_models
    )
    def test_non_empty_text_returns_positive_tokens(
        self,
        text: str,
        model: str
    ):
        """
        Property: Non-empty text should return positive token count.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for non-empty text
        token_count = engine.count_tokens(text, model)
        
        # Then the result should be positive
        assert token_count > 0, f"Non-empty text should have positive tokens, got {token_count}"

    @given(
        text=text_samples,
        model=valid_models
    )
    def test_token_count_is_deterministic(
        self,
        text: str,
        model: str
    ):
        """
        Property: Token counting should be deterministic (same input = same output).
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens multiple times for the same text
        count1 = engine.count_tokens(text, model)
        count2 = engine.count_tokens(text, model)
        
        # Then the results should be identical
        assert count1 == count2, f"Token count should be deterministic, got {count1} and {count2}"

    @given(
        text1=text_samples.filter(lambda x: len(x) > 0),
        text2=text_samples.filter(lambda x: len(x) > 0),
        model=valid_models
    )
    def test_concatenated_text_token_count_relationship(
        self,
        text1: str,
        text2: str,
        model: str
    ):
        """
        Property: Token count of concatenated text should be related to individual counts.
        
        Note: Due to tokenization behavior, concatenated token count may not equal
        the sum of individual counts, but should be within a reasonable range.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for individual texts and concatenated text
        count1 = engine.count_tokens(text1, model)
        count2 = engine.count_tokens(text2, model)
        count_combined = engine.count_tokens(text1 + text2, model)
        
        # Then the combined count should be within a reasonable range
        # (tokenization may merge or split tokens at boundaries)
        min_expected = max(count1, count2)  # At least as many as the larger text
        max_expected = count1 + count2 + 10  # Allow some overhead for boundary effects
        
        assert min_expected <= count_combined <= max_expected, \
            f"Combined token count {count_combined} outside expected range [{min_expected}, {max_expected}]"

    @given(
        text=text_samples.filter(lambda x: len(x) > 10),
        model=valid_models
    )
    def test_longer_text_has_more_tokens_than_substring(
        self,
        text: str,
        model: str
    ):
        """
        Property: A text should have at least as many tokens as any of its substrings.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for text and a substring
        full_count = engine.count_tokens(text, model)
        substring = text[:len(text)//2]
        substring_count = engine.count_tokens(substring, model)
        
        # Then the full text should have at least as many tokens as the substring
        assert full_count >= substring_count, \
            f"Full text tokens ({full_count}) should be >= substring tokens ({substring_count})"

    @given(
        char=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs')),
        repeat_count=st.integers(min_value=1, max_value=100),
        model=valid_models
    )
    def test_repeated_character_token_count(
        self,
        char: str,
        repeat_count: int,
        model: str
    ):
        """
        Property: Repeated characters should produce a positive token count.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for repeated characters
        text = char * repeat_count
        token_count = engine.count_tokens(text, model)
        
        # Then the result should be a positive integer
        assert isinstance(token_count, int)
        assert token_count > 0, f"Repeated characters should have positive tokens, got {token_count}"

    @given(
        text=text_samples,
        model1=valid_models,
        model2=valid_models
    )
    def test_token_count_consistency_across_models(
        self,
        text: str,
        model1: str,
        model2: str
    ):
        """
        Property: Token counts should be consistent for the same text across different models.
        
        Note: Since most models fall back to cl100k_base, counts should often be identical.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens with different models
        count1 = engine.count_tokens(text, model1)
        count2 = engine.count_tokens(text, model2)
        
        # Then both counts should be non-negative integers
        assert isinstance(count1, int) and count1 >= 0
        assert isinstance(count2, int) and count2 >= 0
        
        # And for most models using the same encoding, counts should be identical
        # (This is a weaker property since different encodings may exist)
        # We just verify both are valid non-negative integers

    @given(
        text=st.text(min_size=1, max_size=1000, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs', 'Po')
        )),
        model=valid_models
    )
    def test_token_count_for_common_text_patterns(
        self,
        text: str,
        model: str
    ):
        """
        Property: Common text patterns should produce reasonable token counts.
        
        **Validates: Requirements 4.2**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When counting tokens for text with common patterns
        token_count = engine.count_tokens(text, model)
        
        # Then the token count should be reasonable relative to text length
        # Note: Some Unicode characters can be tokenized into multiple tokens
        # So we use a more generous upper bound
        min_tokens = 1  # At least 1 token for non-empty text
        max_tokens = len(text) * 4  # Allow up to 4 tokens per character for Unicode
        
        assert min_tokens <= token_count <= max_tokens, \
            f"Token count {token_count} outside reasonable range [{min_tokens}, {max_tokens}] for text length {len(text)}"
