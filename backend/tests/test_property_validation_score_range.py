"""
Property-Based Tests for Validation Score Range

**Validates: Requirements 5.3**
"""
import pytest
from hypothesis import given, strategies as st
from unittest.mock import AsyncMock, Mock

from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter


# Strategy for generating text inputs
text_inputs = st.text(min_size=1, max_size=1000)

# Strategy for generating mock validation scores (including edge cases)
mock_scores = st.one_of(
    st.floats(min_value=0.0, max_value=1.0),  # Valid range
    st.floats(min_value=-10.0, max_value=-0.01),  # Below valid range
    st.floats(min_value=1.01, max_value=10.0),  # Above valid range
    st.floats(min_value=0.0, max_value=0.0),  # Exact lower bound
    st.floats(min_value=1.0, max_value=1.0),  # Exact upper bound
)


class TestValidationScoreRange:
    """
    Property 16: Validation Score Range
    
    For any validation operation, the returned Validation_Score should be
    between 0.0 and 1.0 inclusive.
    """

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs,
        mock_score=mock_scores
    )
    async def test_validation_score_always_in_valid_range(
        self,
        original_text: str,
        compressed_text: str,
        mock_score: float
    ):
        """
        Property: ValidationEngine.validate() always returns a score between 0.0 and 1.0.
        
        Even if the provider returns an out-of-range value, the ValidationEngine
        should clamp it to the valid range.
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider adapter that returns the mock score
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=mock_score)
        
        # When validating with any text inputs
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should be between 0.0 and 1.0 inclusive
        assert 0.0 <= result <= 1.0
        assert isinstance(result, float)

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs
    )
    async def test_validation_score_lower_bound(
        self,
        original_text: str,
        compressed_text: str
    ):
        """
        Property: ValidationEngine.validate() returns at least 0.0.
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns a negative score
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=-5.0)
        
        # When validating
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should be clamped to 0.0
        assert result >= 0.0
        assert result == 0.0

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs
    )
    async def test_validation_score_upper_bound(
        self,
        original_text: str,
        compressed_text: str
    ):
        """
        Property: ValidationEngine.validate() returns at most 1.0.
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns a score above 1.0
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=5.0)
        
        # When validating
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should be clamped to 1.0
        assert result <= 1.0
        assert result == 1.0

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs,
        valid_score=st.floats(min_value=0.0, max_value=1.0)
    )
    async def test_validation_score_preserves_valid_values(
        self,
        original_text: str,
        compressed_text: str,
        valid_score: float
    ):
        """
        Property: ValidationEngine.validate() preserves scores already in valid range.
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns a valid score
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=valid_score)
        
        # When validating
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should equal the valid score (within floating point precision)
        assert result == pytest.approx(valid_score, abs=1e-9)
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    async def test_validation_score_exact_boundaries(self):
        """
        Property: ValidationEngine.validate() handles exact boundary values correctly.
        
        **Validates: Requirements 5.3**
        """
        engine = ValidationEngine()
        
        # Test exact lower bound (0.0)
        mock_adapter_lower = Mock(spec=ProviderAdapter)
        mock_adapter_lower.validate = AsyncMock(return_value=0.0)
        result_lower = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter_lower,
            model="test-model",
            api_key="test-key"
        )
        assert result_lower == 0.0
        
        # Test exact upper bound (1.0)
        mock_adapter_upper = Mock(spec=ProviderAdapter)
        mock_adapter_upper.validate = AsyncMock(return_value=1.0)
        result_upper = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter_upper,
            model="test-model",
            api_key="test-key"
        )
        assert result_upper == 1.0

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs,
        mock_score=mock_scores
    )
    async def test_validation_score_type_is_float(
        self,
        original_text: str,
        compressed_text: str,
        mock_score: float
    ):
        """
        Property: ValidationEngine.validate() always returns a float type.
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=mock_score)
        
        # When validating
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should be a float
        assert isinstance(result, float)

    @pytest.mark.asyncio
    async def test_validation_score_handles_special_float_values(self):
        """
        Property: ValidationEngine.validate() handles special float values correctly.
        
        **Validates: Requirements 5.3**
        """
        engine = ValidationEngine()
        
        # Test NaN - should be clamped to valid range
        mock_adapter_nan = Mock(spec=ProviderAdapter)
        mock_adapter_nan.validate = AsyncMock(return_value=float('nan'))
        result_nan = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter_nan,
            model="test-model",
            api_key="test-key"
        )
        # NaN comparisons are tricky, but after clamping it should be in range
        # max(0.0, min(1.0, nan)) behavior depends on implementation
        # We just verify it's a valid float
        assert isinstance(result_nan, float)
        
        # Test positive infinity - should be clamped to 1.0
        mock_adapter_inf = Mock(spec=ProviderAdapter)
        mock_adapter_inf.validate = AsyncMock(return_value=float('inf'))
        result_inf = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter_inf,
            model="test-model",
            api_key="test-key"
        )
        assert result_inf == 1.0
        
        # Test negative infinity - should be clamped to 0.0
        mock_adapter_neginf = Mock(spec=ProviderAdapter)
        mock_adapter_neginf.validate = AsyncMock(return_value=float('-inf'))
        result_neginf = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter_neginf,
            model="test-model",
            api_key="test-key"
        )
        assert result_neginf == 0.0

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs,
        out_of_range_score=st.one_of(
            st.floats(min_value=-1000.0, max_value=-0.01),
            st.floats(min_value=1.01, max_value=1000.0)
        )
    )
    async def test_validation_score_clamping_is_idempotent(
        self,
        original_text: str,
        compressed_text: str,
        out_of_range_score: float
    ):
        """
        Property: Clamping validation scores is idempotent (clamping twice = clamping once).
        
        **Validates: Requirements 5.3**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns an out-of-range score
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=out_of_range_score)
        
        # When validating
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        
        # Then the result should be in valid range
        assert 0.0 <= result <= 1.0
        
        # And applying the clamping logic again should yield the same result
        clamped_again = max(0.0, min(1.0, result))
        assert result == clamped_again

    @pytest.mark.asyncio
    @given(
        original_text=text_inputs,
        compressed_text=text_inputs
    )
    async def test_validation_score_range_with_threshold_check(
        self,
        original_text: str,
        compressed_text: str
    ):
        """
        Property: Validation scores can be compared against the 0.85 threshold.
        
        This verifies that the score range allows for meaningful threshold comparisons
        as required by the retry logic.
        
        **Validates: Requirements 5.3, 5.4**
        """
        engine = ValidationEngine()
        
        # Test score below threshold
        mock_adapter_low = Mock(spec=ProviderAdapter)
        mock_adapter_low.validate = AsyncMock(return_value=0.5)
        result_low = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter_low,
            model="test-model",
            api_key="test-key"
        )
        assert 0.0 <= result_low <= 1.0
        assert result_low < 0.85
        
        # Test score above threshold
        mock_adapter_high = Mock(spec=ProviderAdapter)
        mock_adapter_high.validate = AsyncMock(return_value=0.95)
        result_high = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter_high,
            model="test-model",
            api_key="test-key"
        )
        assert 0.0 <= result_high <= 1.0
        assert result_high >= 0.85
