"""
Property-Based Tests for Savings Percentage Formula

**Validates: Requirements 4.7**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from pathlib import Path

from app.engine.token_engine import TokenEngine


# Get the path to the pricing config relative to the test file
PRICING_CONFIG_PATH = Path(__file__).parent.parent / "config" / "pricing.json"


# Strategy for generating token counts
token_counts = st.integers(min_value=0, max_value=1000000)


class TestSavingsPercentageFormula:
    """
    Property 15: Savings Percentage Formula
    
    For any compression result with non-zero original_tokens, savings_percentage
    should equal (tokens_saved / original_tokens) * 100.
    """

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_savings_percentage_equals_formula(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: savings_percentage = (tokens_saved / original_tokens) * 100
        
        **Validates: Requirements 4.7**
        """
        # Only test valid cases where tokens_saved <= original_tokens
        assume(tokens_saved <= original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should equal (tokens_saved / original_tokens) * 100
        expected_percentage = (tokens_saved / original_tokens) * 100.0
        assert abs(savings_percentage - expected_percentage) < 1e-10, \
            f"savings_percentage ({savings_percentage}) should equal (tokens_saved ({tokens_saved}) / original_tokens ({original_tokens})) * 100 = {expected_percentage}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_savings_percentage_is_numeric(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: savings_percentage should always be a numeric value (int or float).
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be numeric
        assert isinstance(savings_percentage, (int, float)), \
            f"savings_percentage should be numeric, got {type(savings_percentage)}"

    @given(original_tokens=st.integers(min_value=1, max_value=1000000))
    def test_zero_savings_results_in_zero_percentage(self, original_tokens: int):
        """
        Property: When tokens_saved is zero, savings_percentage should be zero.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage with zero savings
        savings_percentage = engine.calculate_savings_percentage(0, original_tokens)
        
        # Then the result should be zero
        assert abs(savings_percentage) < 1e-10, \
            f"Zero savings should result in zero percentage, got {savings_percentage}"

    @given(original_tokens=st.integers(min_value=1, max_value=1000000))
    def test_complete_savings_results_in_hundred_percent(self, original_tokens: int):
        """
        Property: When tokens_saved equals original_tokens, savings_percentage should be 100.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage with complete savings
        savings_percentage = engine.calculate_savings_percentage(original_tokens, original_tokens)
        
        # Then the result should be 100
        assert abs(savings_percentage - 100.0) < 1e-10, \
            f"Complete savings should result in 100%, got {savings_percentage}"

    @given(tokens_saved=st.integers(min_value=0, max_value=1000000))
    def test_zero_original_tokens_results_in_zero_percentage(self, tokens_saved: int):
        """
        Property: When original_tokens is zero, savings_percentage should be zero.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage with zero original tokens
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, 0)
        
        # Then the result should be zero (avoiding division by zero)
        assert abs(savings_percentage) < 1e-10, \
            f"Zero original tokens should result in zero percentage, got {savings_percentage}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_savings_percentage_range(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: savings_percentage should be between 0 and 100 inclusive.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be in valid range
        assert 0.0 <= savings_percentage <= 100.0, \
            f"savings_percentage should be between 0 and 100, got {savings_percentage}"

    @given(
        original_tokens=st.integers(min_value=100, max_value=1000000),
        savings_ratio=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
    )
    def test_savings_percentage_proportional_to_ratio(
        self,
        original_tokens: int,
        savings_ratio: float
    ):
        """
        Property: If tokens_saved is X% of original_tokens, savings_percentage should be X.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And tokens_saved that represents a certain ratio
        tokens_saved = int(original_tokens * savings_ratio)
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should match the expected percentage
        expected_percentage = savings_ratio * 100.0
        # Allow tolerance due to integer rounding (larger for small values)
        tolerance = max(1.0, 100.0 / original_tokens)
        assert abs(savings_percentage - expected_percentage) < tolerance, \
            f"Savings percentage should be proportional to ratio: {savings_percentage} != {expected_percentage}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_savings_percentage_calculation_is_deterministic(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: Calculating savings percentage multiple times should yield the same result.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage multiple times
        percentage1 = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        percentage2 = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        percentage3 = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then all results should be identical
        assert percentage1 == percentage2 == percentage3, \
            f"Savings percentage calculation should be deterministic, got {percentage1}, {percentage2}, {percentage3}"

    @given(
        original_tokens=st.integers(min_value=2, max_value=1000000).filter(lambda x: x % 2 == 0)
    )
    def test_half_savings_results_in_fifty_percent(
        self,
        original_tokens: int
    ):
        """
        Property: When tokens_saved is half of original_tokens, savings_percentage should be 50.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And tokens_saved that is exactly half
        tokens_saved = original_tokens // 2
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be 50
        assert abs(savings_percentage - 50.0) < 1e-10, \
            f"Half savings should result in 50%, got {savings_percentage}"

    @given(
        original_tokens=st.integers(min_value=1, max_value=1000000),
        scale=st.integers(min_value=1, max_value=100)
    )
    def test_savings_percentage_invariant_under_scaling(
        self,
        original_tokens: int,
        scale: int
    ):
        """
        Property: Scaling both tokens_saved and original_tokens by the same factor
        should not change savings_percentage.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And some tokens_saved value
        tokens_saved = original_tokens // 2  # 50% savings
        
        # When calculating savings percentage before and after scaling
        percentage_before = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        percentage_after = engine.calculate_savings_percentage(tokens_saved * scale, original_tokens * scale)
        
        # Then the percentages should be equal
        assert abs(percentage_before - percentage_after) < 1e-10, \
            f"Savings percentage should be invariant under scaling: {percentage_before} != {percentage_after}"

    @given(
        original_tokens=st.integers(min_value=1, max_value=1000000),
        tokens_saved=st.integers(min_value=0, max_value=1000000)
    )
    def test_savings_percentage_increases_with_tokens_saved(
        self,
        original_tokens: int,
        tokens_saved: int
    ):
        """
        Property: For fixed original_tokens, increasing tokens_saved should increase
        or maintain savings_percentage.
        
        **Validates: Requirements 4.7**
        """
        # Only test valid cases
        assume(tokens_saved < original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage for current and increased tokens_saved
        percentage_current = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        percentage_increased = engine.calculate_savings_percentage(tokens_saved + 1, original_tokens)
        
        # Then the increased percentage should be greater or equal
        assert percentage_increased >= percentage_current, \
            f"Increasing tokens_saved should increase percentage: {percentage_increased} < {percentage_current}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=2, max_value=1000000)
    )
    def test_savings_percentage_decreases_with_original_tokens(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: For fixed tokens_saved, increasing original_tokens should decrease
        or maintain savings_percentage.
        
        **Validates: Requirements 4.7**
        """
        # Only test valid cases
        assume(tokens_saved <= original_tokens)
        assume(tokens_saved <= original_tokens + 1)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage for current and increased original_tokens
        percentage_current = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        percentage_increased = engine.calculate_savings_percentage(tokens_saved, original_tokens + 1)
        
        # Then the increased percentage should be less or equal
        assert percentage_increased <= percentage_current, \
            f"Increasing original_tokens should decrease percentage: {percentage_increased} > {percentage_current}"

    @given(
        original_tokens=st.integers(min_value=100, max_value=1000000),
        percentage_target=st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)
    )
    def test_inverse_calculation_from_percentage(
        self,
        original_tokens: int,
        percentage_target: float
    ):
        """
        Property: If we calculate tokens_saved from a target percentage, then calculate
        the percentage back, we should get approximately the same value.
        
        **Validates: Requirements 4.7**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And tokens_saved calculated from target percentage
        tokens_saved = int((percentage_target / 100.0) * original_tokens)
        
        # When calculating savings percentage
        calculated_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be close to the target percentage
        # Allow tolerance for integer rounding (larger for small values)
        tolerance = max(1.0, 100.0 / original_tokens)
        assert abs(calculated_percentage - percentage_target) < tolerance, \
            f"Inverse calculation should recover target percentage: {calculated_percentage} != {percentage_target}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_savings_percentage_from_compression_result(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: savings_percentage calculated from tokens_saved and original_tokens
        should match the formula when derived from compressed_tokens.
        
        **Validates: Requirements 4.7**
        """
        # Only test valid cases
        assume(tokens_saved <= original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And compressed_tokens derived from tokens_saved
        compressed_tokens = original_tokens - tokens_saved
        
        # When calculating savings percentage directly
        percentage_direct = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # And calculating it from compressed_tokens
        tokens_saved_derived = engine.calculate_tokens_saved(original_tokens, compressed_tokens)
        percentage_derived = engine.calculate_savings_percentage(tokens_saved_derived, original_tokens)
        
        # Then both should be equal
        assert abs(percentage_direct - percentage_derived) < 1e-10, \
            f"Savings percentage should be consistent: {percentage_direct} != {percentage_derived}"

    @given(
        original_tokens=st.integers(min_value=1, max_value=1000000),
        quarter_savings=st.booleans()
    )
    def test_quarter_savings_results_in_twenty_five_percent(
        self,
        original_tokens: int,
        quarter_savings: bool
    ):
        """
        Property: When tokens_saved is a quarter of original_tokens, savings_percentage should be 25.
        
        **Validates: Requirements 4.7**
        """
        # Only test with multiples of 4 for exact quarters
        assume(original_tokens % 4 == 0)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And tokens_saved that is exactly a quarter
        tokens_saved = original_tokens // 4
        
        # When calculating savings percentage
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be 25
        assert abs(savings_percentage - 25.0) < 1e-10, \
            f"Quarter savings should result in 25%, got {savings_percentage}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=1000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_negative_savings_clamped_to_zero(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: When tokens_saved is negative (expansion), savings_percentage
        should be clamped to 0 (or handle gracefully).
        
        **Validates: Requirements 4.7**
        """
        # Test with negative tokens_saved (expansion case)
        tokens_saved_negative = -abs(tokens_saved)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage with negative savings
        savings_percentage = engine.calculate_savings_percentage(tokens_saved_negative, original_tokens)
        
        # Then the result should be clamped to 0 or be negative (implementation dependent)
        # Based on the implementation, it clamps to 0
        assert savings_percentage >= 0.0, \
            f"Negative savings should be clamped to 0 or handled gracefully, got {savings_percentage}"

    @given(
        tokens_saved=st.integers(min_value=0, max_value=2000000),
        original_tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_over_hundred_percent_savings_clamped(
        self,
        tokens_saved: int,
        original_tokens: int
    ):
        """
        Property: When tokens_saved exceeds original_tokens, savings_percentage
        should be clamped to 100 (or handle gracefully).
        
        **Validates: Requirements 4.7**
        """
        # Only test cases where tokens_saved > original_tokens
        assume(tokens_saved > original_tokens)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings percentage with excessive savings
        savings_percentage = engine.calculate_savings_percentage(tokens_saved, original_tokens)
        
        # Then the result should be clamped to 100 or be over 100 (implementation dependent)
        # Based on the implementation, it clamps to 100
        assert savings_percentage <= 100.0, \
            f"Over 100% savings should be clamped to 100, got {savings_percentage}"
