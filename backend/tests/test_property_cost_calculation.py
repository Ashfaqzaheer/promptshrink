"""
Property-Based Tests for Cost Calculation Formula

**Validates: Requirements 4.4**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from pathlib import Path
import json

from app.engine.token_engine import TokenEngine


# Get the path to the pricing config relative to the test file
PRICING_CONFIG_PATH = Path(__file__).parent.parent / "config" / "pricing.json"


# Load pricing data for test strategies
def load_pricing_data():
    """Load pricing configuration for generating test strategies."""
    with open(PRICING_CONFIG_PATH, 'r') as f:
        return json.load(f)


PRICING_DATA = load_pricing_data()


# Strategy for generating valid provider names
valid_providers = st.sampled_from(list(PRICING_DATA.keys()))


# Strategy for generating valid model names per provider
def model_for_provider(provider: str):
    """Generate valid model names for a given provider."""
    return st.sampled_from(list(PRICING_DATA[provider].keys()))


# Strategy for generating token counts
token_counts = st.integers(min_value=0, max_value=1000000)


# Strategy for generating is_input flag
is_input_flag = st.booleans()


class TestCostCalculationFormula:
    """
    Property 12: Cost Calculation Formula
    
    For any token count and model with known pricing, the calculated cost
    should equal (tokens / 1000) * model_rate.
    """

    @settings(deadline=None)
    @given(
        provider=valid_providers,
        tokens=token_counts
    )
    def test_cost_calculation_formula_matches_specification(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Cost should equal (tokens / 1000) * model_rate.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating cost for input tokens
        calculated_cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the cost should match the formula: (tokens / 1000) * rate
        rate = PRICING_DATA[provider][model]["input_cost_per_1k_tokens"]
        expected_cost = (tokens / 1000.0) * rate
        
        assert abs(calculated_cost - expected_cost) < 1e-10, \
            f"Cost {calculated_cost} does not match formula result {expected_cost}"

    @settings(deadline=None)
    @given(
        provider=valid_providers,
        tokens=token_counts,
        is_input=is_input_flag
    )
    def test_cost_calculation_formula_for_input_and_output(
        self,
        provider: str,
        tokens: int,
        is_input: bool
    ):
        """
        Property: Cost formula should work for both input and output tokens.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating cost
        calculated_cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=is_input
        )
        
        # Then the cost should match the formula with the appropriate rate
        rate_key = "input_cost_per_1k_tokens" if is_input else "output_cost_per_1k_tokens"
        rate = PRICING_DATA[provider][model][rate_key]
        expected_cost = (tokens / 1000.0) * rate
        
        assert abs(calculated_cost - expected_cost) < 1e-10, \
            f"Cost {calculated_cost} does not match formula result {expected_cost} for is_input={is_input}"

    @given(provider=valid_providers)
    def test_zero_tokens_results_in_zero_cost(self, provider: str):
        """
        Property: Zero tokens should always result in zero cost.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating cost for zero tokens
        cost = engine.calculate_cost(
            tokens=0,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the cost should be zero
        assert cost == 0.0, f"Zero tokens should result in zero cost, got {cost}"

    @given(
        provider=valid_providers,
        tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_positive_tokens_with_positive_rate_results_in_positive_cost(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Positive tokens with positive rate should result in positive cost.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        rate = PRICING_DATA[provider][model]["input_cost_per_1k_tokens"]
        
        # Skip if rate is zero (e.g., local provider)
        assume(rate > 0)
        
        # When calculating cost for positive tokens
        cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the cost should be positive
        assert cost > 0, f"Positive tokens with positive rate should result in positive cost, got {cost}"

    @given(
        provider=valid_providers,
        tokens=token_counts
    )
    def test_cost_is_proportional_to_token_count(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Cost should be linearly proportional to token count.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating cost for tokens and double the tokens
        cost1 = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=True
        )
        cost2 = engine.calculate_cost(
            tokens=tokens * 2,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the second cost should be exactly double the first
        expected_cost2 = cost1 * 2
        assert abs(cost2 - expected_cost2) < 1e-10, \
            f"Cost should be proportional: {cost2} != 2 * {cost1}"

    @given(
        provider=valid_providers,
        tokens=st.integers(min_value=1000, max_value=1000000)
    )
    def test_cost_for_exact_thousands(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: For exact multiples of 1000 tokens, cost should be tokens/1000 * rate.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # And tokens that are exact multiples of 1000
        exact_thousands = (tokens // 1000) * 1000
        
        # When calculating cost
        cost = engine.calculate_cost(
            tokens=exact_thousands,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the cost should match the formula exactly
        rate = PRICING_DATA[provider][model]["input_cost_per_1k_tokens"]
        expected_cost = (exact_thousands / 1000) * rate
        
        assert abs(cost - expected_cost) < 1e-10, \
            f"Cost {cost} does not match expected {expected_cost} for {exact_thousands} tokens"

    @given(
        provider=valid_providers,
        tokens=token_counts
    )
    def test_cost_is_non_negative(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Calculated cost should always be non-negative.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating cost
        cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the cost should be non-negative
        assert cost >= 0, f"Cost should be non-negative, got {cost}"

    @given(
        provider=valid_providers,
        tokens=token_counts
    )
    def test_output_cost_uses_output_rate(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Output cost should use output_cost_per_1k_tokens rate.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating output cost
        output_cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=False
        )
        
        # Then the cost should match the formula with output rate
        output_rate = PRICING_DATA[provider][model]["output_cost_per_1k_tokens"]
        expected_cost = (tokens / 1000.0) * output_rate
        
        assert abs(output_cost - expected_cost) < 1e-10, \
            f"Output cost {output_cost} does not match formula result {expected_cost}"

    @given(
        provider=valid_providers,
        tokens=st.integers(min_value=1, max_value=1000000)
    )
    def test_input_and_output_costs_differ_when_rates_differ(
        self,
        provider: str,
        tokens: int
    ):
        """
        Property: Input and output costs should differ when rates differ.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # Get the rates
        input_rate = PRICING_DATA[provider][model]["input_cost_per_1k_tokens"]
        output_rate = PRICING_DATA[provider][model]["output_cost_per_1k_tokens"]
        
        # Skip if rates are the same
        assume(input_rate != output_rate)
        
        # When calculating both input and output costs
        input_cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=True
        )
        output_cost = engine.calculate_cost(
            tokens=tokens,
            model=model,
            provider=provider,
            is_input=False
        )
        
        # Then the costs should differ
        assert input_cost != output_cost, \
            f"Input and output costs should differ when rates differ: {input_cost} == {output_cost}"

    @given(
        provider=valid_providers,
        tokens1=token_counts,
        tokens2=token_counts
    )
    def test_cost_additivity(
        self,
        provider: str,
        tokens1: int,
        tokens2: int
    ):
        """
        Property: Cost of (tokens1 + tokens2) should equal cost(tokens1) + cost(tokens2).
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # And a valid model for the provider
        model = list(PRICING_DATA[provider].keys())[0]
        
        # When calculating costs separately and combined
        cost1 = engine.calculate_cost(tokens=tokens1, model=model, provider=provider, is_input=True)
        cost2 = engine.calculate_cost(tokens=tokens2, model=model, provider=provider, is_input=True)
        cost_combined = engine.calculate_cost(
            tokens=tokens1 + tokens2,
            model=model,
            provider=provider,
            is_input=True
        )
        
        # Then the combined cost should equal the sum of individual costs
        expected_combined = cost1 + cost2
        assert abs(cost_combined - expected_combined) < 1e-10, \
            f"Cost additivity violated: {cost_combined} != {cost1} + {cost2}"

    def test_negative_tokens_raises_error(self):
        """
        Property: Negative token counts should raise ValueError.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost with negative tokens
        # Then it should raise ValueError
        with pytest.raises(ValueError, match="Token count cannot be negative"):
            engine.calculate_cost(
                tokens=-100,
                model="gpt-4",
                provider="openai",
                is_input=True
            )

    def test_unknown_provider_raises_error(self):
        """
        Property: Unknown provider should raise ValueError.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost with unknown provider
        # Then it should raise ValueError
        with pytest.raises(ValueError, match="Pricing not available for provider"):
            engine.calculate_cost(
                tokens=1000,
                model="some-model",
                provider="unknown-provider",
                is_input=True
            )

    def test_unknown_model_raises_error(self):
        """
        Property: Unknown model should raise ValueError.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost with unknown model
        # Then it should raise ValueError
        with pytest.raises(ValueError, match="Pricing not available for model"):
            engine.calculate_cost(
                tokens=1000,
                model="unknown-model",
                provider="openai",
                is_input=True
            )

    @given(
        tokens=st.integers(min_value=1, max_value=999)
    )
    def test_cost_for_sub_thousand_tokens(self, tokens: int):
        """
        Property: Cost calculation should work correctly for token counts less than 1000.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost for less than 1000 tokens
        cost = engine.calculate_cost(
            tokens=tokens,
            model="gpt-4",
            provider="openai",
            is_input=True
        )
        
        # Then the cost should match the formula
        rate = PRICING_DATA["openai"]["gpt-4"]["input_cost_per_1k_tokens"]
        expected_cost = (tokens / 1000.0) * rate
        
        assert abs(cost - expected_cost) < 1e-10, \
            f"Cost {cost} does not match expected {expected_cost} for {tokens} tokens"

    def test_local_provider_has_zero_cost(self):
        """
        Property: Local provider should have zero cost.
        
        **Validates: Requirements 4.4**
        """
        # Given a TokenEngine instance
        engine = TokenEngine(pricing_config_path=str(PRICING_CONFIG_PATH))
        
        # When calculating cost for local provider
        cost = engine.calculate_cost(
            tokens=10000,
            model="default",
            provider="local",
            is_input=True
        )
        
        # Then the cost should be zero
        assert cost == 0.0, f"Local provider should have zero cost, got {cost}"
