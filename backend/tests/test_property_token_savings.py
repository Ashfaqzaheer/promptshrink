"""
Property-Based Tests for Token Savings Arithmetic

**Validates: Requirements 4.5**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from pathlib import Path

from app.engine.token_engine import TokenEngine


# Get the path to the pricing config relative to the test file
PRICING_CONFIG_PATH = Path(__file__).parent.parent / "config" / "pricing.json"


# Strategy for generating token counts
token_counts = st.integers(min_value=0, max_value=1000000)


class TestTokenSavingsArithmetic:
    """
    Property 13: Token Savings Arithmetic
    
    For any compression result, tokens_saved should equal original_tokens
    minus compressed_tokens.
    """

    @given(
        original_tokens=token_counts,
        compressed_tokens=token_counts
    )
    def test_tokens_saved_equals_original_minus_compressed(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: tokens_saved = original_tokens - compressed_tokens
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved
        tokens_saved = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        
        # Then the result should equal original_tokens - compressed_tokens
        expected_tokens_saved = original_tokens - compressed_tokens
        assert tokens_saved == expected_tokens_saved, \
            f"tokens_saved ({tokens_saved}) should equal original_tokens ({original_tokens}) - compressed_tokens ({compressed_tokens}) = {expected_tokens_saved}"

    @given(
        original_tokens=st.integers(min_value=0, max_value=1000000),
        compressed_tokens=st.integers(min_value=0, max_value=1000000)
    )
    def test_tokens_saved_is_integer(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: tokens_saved should always be an integer.
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved
        tokens_saved = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        
        # Then the result should be an integer
        assert isinstance(tokens_saved, int), \
            f"tokens_saved should be an integer, got {type(tokens_saved)}"

    @given(tokens=token_counts)
    def test_no_compression_results_in_zero_savings(self, tokens: int):
        """
        Property: When original_tokens equals compressed_tokens, savings should be zero.
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved with no compression
        tokens_saved = engine.calculate_tokens_saved(tokens, tokens)
        
        # Then the result should be zero
        assert tokens_saved == 0, \
            f"No compression should result in zero savings, got {tokens_saved}"

    @given(
        original_tokens=st.integers(min_value=1, max_value=1000000),
        compressed_tokens=st.integers(min_value=0, max_value=1000000)
    )
    def test_positive_savings_when_compressed_less_than_original(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: When compressed_tokens < original_tokens, savings should be positive.
        
        **Validates: Requirements 4.5**
        """
        # Only test cases where compression actually reduced tokens
        assume(compressed_tokens < original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved
        tokens_saved = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        
        # Then the result should be positive
        assert tokens_saved > 0, \
            f"Compression should result in positive savings, got {tokens_saved}"

    @given(
        original_tokens=st.integers(min_value=0, max_value=1000000),
        compressed_tokens=st.integers(min_value=0, max_value=1000000)
    )
    def test_negative_savings_when_compressed_greater_than_original(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: When compressed_tokens > original_tokens, savings should be negative.
        
        **Validates: Requirements 4.5**
        """
        # Only test cases where "compression" increased tokens
        assume(compressed_tokens > original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved
        tokens_saved = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        
        # Then the result should be negative
        assert tokens_saved < 0, \
            f"Expansion should result in negative savings, got {tokens_saved}"

    @given(original_tokens=token_counts)
    def test_complete_compression_results_in_original_tokens_saved(
        self,
        original_tokens: int
    ):
        """
        Property: When compressed_tokens is zero, savings should equal original_tokens.
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved with complete compression
        tokens_saved = engine.calculate_tokens_saved(original_tokens, 0)
        
        # Then the result should equal original_tokens
        assert tokens_saved == original_tokens, \
            f"Complete compression should save all original tokens, got {tokens_saved} instead of {original_tokens}"

    @given(compressed_tokens=token_counts)
    def test_zero_original_tokens_results_in_negative_compressed_tokens(
        self,
        compressed_tokens: int
    ):
        """
        Property: When original_tokens is zero, savings should be negative compressed_tokens.
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved with zero original tokens
        tokens_saved = engine.calculate_tokens_saved(0, compressed_tokens)
        
        # Then the result should be negative compressed_tokens
        expected = -compressed_tokens
        assert tokens_saved == expected, \
            f"Zero original tokens should result in -{compressed_tokens}, got {tokens_saved}"

    @given(
        original_tokens=token_counts,
        compressed_tokens=token_counts
    )
    def test_savings_arithmetic_is_commutative_inverse(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: calculate_tokens_saved(A, B) = -calculate_tokens_saved(B, A)
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved in both directions
        savings_forward = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        savings_reverse = engine.calculate_tokens_saved(compressed_tokens, original_tokens)
        
        # Then they should be negatives of each other
        assert savings_forward == -savings_reverse, \
            f"Savings should be commutative inverse: {savings_forward} != -{savings_reverse}"

    @given(
        original_tokens=token_counts,
        compressed_tokens=token_counts,
        delta=st.integers(min_value=-1000000, max_value=1000000)
    )
    def test_savings_changes_proportionally_with_inputs(
        self,
        original_tokens: int,
        compressed_tokens: int,
        delta: int
    ):
        """
        Property: Changing original_tokens by delta changes savings by delta.
        
        **Validates: Requirements 4.5**
        """
        # Ensure we don't go negative
        assume(original_tokens + delta >= 0)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved before and after changing original_tokens
        savings_before = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        savings_after = engine.calculate_tokens_saved(original_tokens + delta, compressed_tokens)
        
        # Then the difference should equal delta
        difference = savings_after - savings_before
        assert difference == delta, \
            f"Changing original_tokens by {delta} should change savings by {delta}, got {difference}"

    @given(
        original_tokens=token_counts,
        compressed_tokens=token_counts,
        delta=st.integers(min_value=-1000000, max_value=1000000)
    )
    def test_savings_changes_inversely_with_compressed_tokens(
        self,
        original_tokens: int,
        compressed_tokens: int,
        delta: int
    ):
        """
        Property: Changing compressed_tokens by delta changes savings by -delta.
        
        **Validates: Requirements 4.5**
        """
        # Ensure we don't go negative
        assume(compressed_tokens + delta >= 0)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved before and after changing compressed_tokens
        savings_before = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        savings_after = engine.calculate_tokens_saved(original_tokens, compressed_tokens + delta)
        
        # Then the difference should equal -delta
        difference = savings_after - savings_before
        assert difference == -delta, \
            f"Changing compressed_tokens by {delta} should change savings by {-delta}, got {difference}"

    @given(
        original_tokens=token_counts,
        compressed_tokens=token_counts
    )
    def test_savings_calculation_is_deterministic(
        self,
        original_tokens: int,
        compressed_tokens: int
    ):
        """
        Property: Calculating savings multiple times should yield the same result.
        
        **Validates: Requirements 4.5**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating tokens saved multiple times
        savings1 = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        savings2 = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        savings3 = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        
        # Then all results should be identical
        assert savings1 == savings2 == savings3, \
            f"Savings calculation should be deterministic, got {savings1}, {savings2}, {savings3}"
