"""
Property-Based Tests for Cost Savings Arithmetic

**Validates: Requirements 4.6**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from pathlib import Path

from app.engine.token_engine import TokenEngine


# Get the path to the pricing config relative to the test file
PRICING_CONFIG_PATH = Path(__file__).parent.parent / "config" / "pricing.json"


# Strategy for generating cost values (non-negative floats)
cost_values = st.floats(min_value=0.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)


class TestCostSavingsArithmetic:
    """
    Property 14: Cost Savings Arithmetic
    
    For any compression result, cost_saved should equal original_cost
    minus compressed_cost.
    """

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values
    )
    def test_cost_saved_equals_original_minus_compressed(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: cost_saved = original_cost - compressed_cost
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved
        cost_saved = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then the result should equal original_cost - compressed_cost
        expected_cost_saved = original_cost - compressed_cost
        assert abs(cost_saved - expected_cost_saved) < 1e-10, \
            f"cost_saved ({cost_saved}) should equal original_cost ({original_cost}) - compressed_cost ({compressed_cost}) = {expected_cost_saved}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values
    )
    def test_cost_saved_is_numeric(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: cost_saved should always be a numeric value (int or float).
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved
        cost_saved = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then the result should be numeric
        assert isinstance(cost_saved, (int, float)), \
            f"cost_saved should be numeric, got {type(cost_saved)}"

    @given(cost=cost_values)
    def test_no_compression_results_in_zero_savings(self, cost: float):
        """
        Property: When original_cost equals compressed_cost, savings should be zero.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved with no compression
        cost_saved = engine.calculate_cost_saved(cost, cost)
        
        # Then the result should be zero
        assert abs(cost_saved) < 1e-10, \
            f"No compression should result in zero savings, got {cost_saved}"

    @given(
        original_cost=st.floats(min_value=0.01, max_value=1000000.0, allow_nan=False, allow_infinity=False),
        compressed_cost=st.floats(min_value=0.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)
    )
    def test_positive_savings_when_compressed_less_than_original(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: When compressed_cost < original_cost, savings should be positive.
        
        **Validates: Requirements 4.6**
        """
        # Only test cases where compression actually reduced cost
        assume(compressed_cost < original_cost)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved
        cost_saved = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then the result should be positive
        assert cost_saved > 0, \
            f"Compression should result in positive savings, got {cost_saved}"

    @given(
        original_cost=st.floats(min_value=0.0, max_value=1000000.0, allow_nan=False, allow_infinity=False),
        compressed_cost=st.floats(min_value=0.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)
    )
    def test_negative_savings_when_compressed_greater_than_original(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: When compressed_cost > original_cost, savings should be negative.
        
        **Validates: Requirements 4.6**
        """
        # Only test cases where "compression" increased cost
        assume(compressed_cost > original_cost)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved
        cost_saved = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then the result should be negative
        assert cost_saved < 0, \
            f"Expansion should result in negative savings, got {cost_saved}"

    @given(original_cost=cost_values)
    def test_complete_compression_results_in_original_cost_saved(
        self,
        original_cost: float
    ):
        """
        Property: When compressed_cost is zero, savings should equal original_cost.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved with complete compression
        cost_saved = engine.calculate_cost_saved(original_cost, 0.0)
        
        # Then the result should equal original_cost
        assert abs(cost_saved - original_cost) < 1e-10, \
            f"Complete compression should save all original cost, got {cost_saved} instead of {original_cost}"

    @given(compressed_cost=cost_values)
    def test_zero_original_cost_results_in_negative_compressed_cost(
        self,
        compressed_cost: float
    ):
        """
        Property: When original_cost is zero, savings should be negative compressed_cost.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved with zero original cost
        cost_saved = engine.calculate_cost_saved(0.0, compressed_cost)
        
        # Then the result should be negative compressed_cost
        expected = -compressed_cost
        assert abs(cost_saved - expected) < 1e-10, \
            f"Zero original cost should result in -{compressed_cost}, got {cost_saved}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values
    )
    def test_savings_arithmetic_is_commutative_inverse(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: calculate_cost_saved(A, B) = -calculate_cost_saved(B, A)
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved in both directions
        savings_forward = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings_reverse = engine.calculate_cost_saved(compressed_cost, original_cost)
        
        # Then they should be negatives of each other
        assert abs(savings_forward + savings_reverse) < 1e-10, \
            f"Savings should be commutative inverse: {savings_forward} != -{savings_reverse}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values,
        delta=st.floats(min_value=-1000000.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)
    )
    def test_savings_changes_proportionally_with_original_cost(
        self,
        original_cost: float,
        compressed_cost: float,
        delta: float
    ):
        """
        Property: Changing original_cost by delta changes savings by delta.
        
        **Validates: Requirements 4.6**
        """
        # Ensure we don't go negative
        assume(original_cost + delta >= 0)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved before and after changing original_cost
        savings_before = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings_after = engine.calculate_cost_saved(original_cost + delta, compressed_cost)
        
        # Then the difference should equal delta
        difference = savings_after - savings_before
        assert abs(difference - delta) < 1e-6, \
            f"Changing original_cost by {delta} should change savings by {delta}, got {difference}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values,
        delta=st.floats(min_value=-1000000.0, max_value=1000000.0, allow_nan=False, allow_infinity=False)
    )
    def test_savings_changes_inversely_with_compressed_cost(
        self,
        original_cost: float,
        compressed_cost: float,
        delta: float
    ):
        """
        Property: Changing compressed_cost by delta changes savings by -delta.
        
        **Validates: Requirements 4.6**
        """
        # Ensure we don't go negative
        assume(compressed_cost + delta >= 0)
        
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved before and after changing compressed_cost
        savings_before = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings_after = engine.calculate_cost_saved(original_cost, compressed_cost + delta)
        
        # Then the difference should equal -delta
        difference = savings_after - savings_before
        assert abs(difference - (-delta)) < 1e-6, \
            f"Changing compressed_cost by {delta} should change savings by {-delta}, got {difference}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values
    )
    def test_savings_calculation_is_deterministic(
        self,
        original_cost: float,
        compressed_cost: float
    ):
        """
        Property: Calculating savings multiple times should yield the same result.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost saved multiple times
        savings1 = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings2 = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings3 = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then all results should be identical
        assert savings1 == savings2 == savings3, \
            f"Savings calculation should be deterministic, got {savings1}, {savings2}, {savings3}"

    @given(
        original_cost1=cost_values,
        compressed_cost1=cost_values,
        original_cost2=cost_values,
        compressed_cost2=cost_values
    )
    def test_cost_savings_additivity(
        self,
        original_cost1: float,
        compressed_cost1: float,
        original_cost2: float,
        compressed_cost2: float
    ):
        """
        Property: Savings from two operations should equal sum of individual savings.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings separately and combined
        savings1 = engine.calculate_cost_saved(original_cost1, compressed_cost1)
        savings2 = engine.calculate_cost_saved(original_cost2, compressed_cost2)
        savings_combined = engine.calculate_cost_saved(
            original_cost1 + original_cost2,
            compressed_cost1 + compressed_cost2
        )
        
        # Then the combined savings should equal the sum of individual savings
        expected_combined = savings1 + savings2
        assert abs(savings_combined - expected_combined) < 1e-6, \
            f"Cost savings additivity violated: {savings_combined} != {savings1} + {savings2}"

    @given(
        original_cost=cost_values,
        compressed_cost=cost_values,
        scale=st.floats(min_value=0.1, max_value=10.0, allow_nan=False, allow_infinity=False)
    )
    def test_cost_savings_scales_linearly(
        self,
        original_cost: float,
        compressed_cost: float,
        scale: float
    ):
        """
        Property: Scaling both costs by a factor should scale savings by the same factor.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings before and after scaling
        savings_before = engine.calculate_cost_saved(original_cost, compressed_cost)
        savings_after = engine.calculate_cost_saved(
            original_cost * scale,
            compressed_cost * scale
        )
        
        # Then the scaled savings should equal original savings times scale
        expected_savings = savings_before * scale
        assert abs(savings_after - expected_savings) < 1e-6, \
            f"Scaling costs by {scale} should scale savings by {scale}: {savings_after} != {expected_savings}"

    @given(cost=cost_values)
    def test_zero_compressed_cost_maximizes_savings(self, cost: float):
        """
        Property: For a given original cost, zero compressed cost maximizes savings.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating savings with zero compressed cost
        max_savings = engine.calculate_cost_saved(cost, 0.0)
        
        # Then the savings should equal the original cost
        assert abs(max_savings - cost) < 1e-10, \
            f"Maximum savings should equal original cost: {max_savings} != {cost}"

    @given(
        original_cost=st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False),
        savings_ratio=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
    )
    def test_savings_ratio_relationship(
        self,
        original_cost: float,
        savings_ratio: float
    ):
        """
        Property: If savings is X% of original cost, then compressed cost is (100-X)% of original.
        
        **Validates: Requirements 4.6**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a compressed cost that represents a certain savings ratio
        compressed_cost = original_cost * (1.0 - savings_ratio)
        
        # When calculating cost saved
        cost_saved = engine.calculate_cost_saved(original_cost, compressed_cost)
        
        # Then the savings should match the expected ratio
        expected_savings = original_cost * savings_ratio
        assert abs(cost_saved - expected_savings) < 1e-6, \
            f"Savings ratio relationship violated: {cost_saved} != {expected_savings}"
