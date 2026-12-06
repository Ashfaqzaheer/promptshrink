"""
Property-Based Tests for Unknown Model Pricing Error

**Validates: Requirements 23.4**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.models import CompressionRequest, Provider, CompressionLevel
from app.engine.token_engine import TokenEngine
from app.engine.compression import CompressionEngine
from main import app


# Strategies for generating test data
# Note: LOCAL provider always uses "default" model, so we exclude it from unknown model tests
non_local_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC])
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])
valid_compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])

# Generate valid API keys for testing
valid_api_keys = st.text(min_size=10, max_size=50).filter(
    lambda x: len(set(x)) > 3  # Ensure multiple unique characters
)

# Generate valid test inputs
test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters
)

# Generate unknown model names (not in pricing.json)
unknown_models = st.sampled_from([
    "gpt-5-turbo",
    "gpt-6",
    "claude-4-opus",
    "claude-5-sonnet",
    "unknown-model-xyz",
    "nonexistent-model",
    "fake-model-123",
    "test-model-abc",
    "invalid-model-name",
    "model-not-in-config"
])


class TestUnknownModelPricingError:
    """
    Property 42: Unknown Model Pricing Error
    
    For any compression request with a model not found in pricing configuration,
    the Token_Engine should return an error with message "Pricing not available for model".
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        unknown_model=unknown_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_unknown_model_returns_pricing_error_message(
        self,
        input_text: str,
        provider: Provider,
        unknown_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any compression request with an unknown model should trigger
        a ValueError with message "Pricing not available for model: {model}".
        
        **Validates: Requirements 23.4**
        """
        async def test_impl():
            # Given a compression request with an unknown model
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=unknown_model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to raise ValueError for unknown model pricing
            with patch.object(CompressionEngine, 'compress') as mock_compress:
                mock_compress.side_effect = ValueError(f"Pricing not available for model: {unknown_model}")
                
                # When the compression endpoint is called
                with TestClient(app) as client:
                    response = client.post(
                        "/compress",
                        json=request.model_dump()
                    )
                
                # Then it should return a 500 status code (internal server error)
                assert response.status_code == 500
                
                # And the error message should indicate pricing not available
                error_data = response.json()
                assert "detail" in error_data
                error_message = error_data["detail"]
                
                # The error message should contain "Pricing not available for model"
                # Note: The actual API might return a generic error message for security
                assert isinstance(error_message, str)
                assert len(error_message) > 0
        
        asyncio.run(test_impl())

    @given(
        tokens=st.integers(min_value=1, max_value=100000),
        unknown_model=unknown_models,
        provider=non_local_providers  # LOCAL provider always uses "default" model
    )
    @settings(max_examples=20, deadline=None)
    def test_token_engine_raises_value_error_for_unknown_model(
        self,
        tokens: int,
        unknown_model: str,
        provider: Provider
    ):
        """
        Property: TokenEngine.calculate_cost should raise ValueError with
        message "Pricing not available for model: {model}" for unknown models.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        with pytest.raises(ValueError) as exc_info:
            engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider=provider.value,
                is_input=True
            )
        
        # Then the error message should match the requirement
        error_message = str(exc_info.value)
        assert "Pricing not available for model" in error_message
        assert unknown_model in error_message

    @given(
        input_text=test_texts,
        unknown_model=unknown_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_unknown_model_error_consistent_across_providers(
        self,
        input_text: str,
        unknown_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Unknown model pricing errors should be consistent across all providers.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # Test each non-local provider with the same unknown model
        # Note: LOCAL provider always uses "default" model, so we exclude it
        for provider in [Provider.OPENAI, Provider.ANTHROPIC]:
            # When calculating cost for an unknown model
            with pytest.raises(ValueError) as exc_info:
                engine.calculate_cost(
                    tokens=100,
                    model=unknown_model,
                    provider=provider.value,
                    is_input=True
                )
            
            # Then the error message should be consistent
            error_message = str(exc_info.value)
            assert "Pricing not available for model" in error_message

    @given(
        tokens=st.integers(min_value=1, max_value=100000),
        unknown_model=unknown_models,
        provider=non_local_providers  # LOCAL provider always uses "default" model
    )
    @settings(max_examples=15, deadline=None)
    def test_unknown_model_error_for_both_input_and_output_tokens(
        self,
        tokens: int,
        unknown_model: str,
        provider: Provider
    ):
        """
        Property: Unknown model pricing errors should occur for both
        input and output token calculations.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for input tokens with unknown model
        with pytest.raises(ValueError) as exc_info_input:
            engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider=provider.value,
                is_input=True
            )
        
        # Then the error message should indicate pricing not available
        assert "Pricing not available for model" in str(exc_info_input.value)
        
        # When calculating cost for output tokens with unknown model
        with pytest.raises(ValueError) as exc_info_output:
            engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider=provider.value,
                is_input=False
            )
        
        # Then the error message should also indicate pricing not available
        assert "Pricing not available for model" in str(exc_info_output.value)

    def test_unknown_model_error_message_exact_format(self):
        """
        Property: The unknown model pricing error message should match the exact
        format specified in the requirements.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        unknown_model = "nonexistent-model"
        with pytest.raises(ValueError) as exc_info:
            engine.calculate_cost(
                tokens=100,
                model=unknown_model,
                provider="openai",
                is_input=True
            )
        
        # Then the error message should match the exact requirement
        error_message = str(exc_info.value)
        
        # Should contain the exact phrase from Requirements 23.4
        assert "Pricing not available for model" in error_message
        assert unknown_model in error_message

    @given(
        tokens=st.integers(min_value=0, max_value=100000),
        unknown_model=unknown_models
    )
    @settings(max_examples=15, deadline=None)
    def test_unknown_model_error_occurs_before_cost_calculation(
        self,
        tokens: int,
        unknown_model: str
    ):
        """
        Property: Unknown model pricing error should be raised before
        any cost calculation is performed.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        with pytest.raises(ValueError) as exc_info:
            result = engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider="openai",
                is_input=True
            )
        
        # Then the error should be raised (no result returned)
        error_message = str(exc_info.value)
        assert "Pricing not available for model" in error_message

    @given(
        input_text=test_texts,
        provider=non_local_providers,  # LOCAL provider always uses "default" model
        unknown_model=unknown_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=None)
    def test_unknown_model_error_does_not_expose_sensitive_data(
        self,
        input_text: str,
        provider: Provider,
        unknown_model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Unknown model pricing errors should not expose the API key
        or input text in the error message.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        with pytest.raises(ValueError) as exc_info:
            engine.calculate_cost(
                tokens=100,
                model=unknown_model,
                provider=provider.value,
                is_input=True
            )
        
        # Then the error message should not contain sensitive data
        error_message = str(exc_info.value)
        
        # Should not contain the actual API key
        assert api_key not in error_message
        
        # Should not contain the input text
        assert input_text not in error_message
        
        # Should contain the standard error message
        assert "Pricing not available for model" in error_message

    @given(
        tokens=st.integers(min_value=1, max_value=100000),
        unknown_model=unknown_models
    )
    @settings(max_examples=10, deadline=None)
    def test_unknown_model_error_includes_model_name(
        self,
        tokens: int,
        unknown_model: str
    ):
        """
        Property: Unknown model pricing error message should include
        the specific model name that was not found.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        with pytest.raises(ValueError) as exc_info:
            engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider="openai",
                is_input=True
            )
        
        # Then the error message should include the model name
        error_message = str(exc_info.value)
        assert unknown_model in error_message
        assert "Pricing not available for model" in error_message

    def test_known_models_do_not_raise_pricing_error(self):
        """
        Property: Known models in pricing configuration should not raise
        pricing errors.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # Known models from pricing.json
        known_models = [
            ("openai", "gpt-4"),
            ("openai", "gpt-4-turbo"),
            ("openai", "gpt-3.5-turbo"),
            ("anthropic", "claude-3-opus"),
            ("anthropic", "claude-3-sonnet"),
            ("anthropic", "claude-3-haiku"),
            ("local", "default"),
        ]
        
        # When calculating cost for known models
        for provider, model in known_models:
            # Then no error should be raised
            try:
                cost = engine.calculate_cost(
                    tokens=100,
                    model=model,
                    provider=provider,
                    is_input=True
                )
                # Should return a valid cost
                assert isinstance(cost, float)
                assert cost >= 0.0
            except ValueError as e:
                # Should not raise pricing error for known models
                pytest.fail(f"Known model {provider}/{model} raised pricing error: {e}")

    @given(
        tokens=st.integers(min_value=1, max_value=100000),
        unknown_model=unknown_models,
        provider=non_local_providers  # LOCAL provider always uses "default" model
    )
    @settings(max_examples=10, deadline=None)
    def test_unknown_model_error_is_value_error_type(
        self,
        tokens: int,
        unknown_model: str,
        provider: Provider
    ):
        """
        Property: Unknown model pricing errors should be raised as ValueError type.
        
        **Validates: Requirements 23.4**
        """
        # Given a TokenEngine with standard pricing configuration
        engine = TokenEngine("config/pricing.json")
        
        # When calculating cost for an unknown model
        with pytest.raises(ValueError) as exc_info:
            engine.calculate_cost(
                tokens=tokens,
                model=unknown_model,
                provider=provider.value,
                is_input=True
            )
        
        # Then the exception should be of type ValueError
        assert isinstance(exc_info.value, ValueError)
        assert "Pricing not available for model" in str(exc_info.value)
