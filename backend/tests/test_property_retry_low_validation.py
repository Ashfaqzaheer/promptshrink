"""
Property-Based Tests for Retry on Low Validation Score

**Property 17: Retry on Low Validation Score**
**Validates: Requirements 5.4, 18.1**
"""
import pytest
from hypothesis import given, strategies as st
from unittest.mock import AsyncMock, Mock, call

from app.engine.compression import CompressionEngine
from app.engine.content_detector import ContentDetector
from app.engine.skill_registry import SkillRegistry
from app.engine.token_engine import TokenEngine
from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter
from app.models import CompressionRequest, CompressionLevel, Provider, ContentType


# Strategy for generating text inputs
text_inputs = st.text(min_size=10, max_size=500)

# Strategy for generating low validation scores (below 0.85 threshold)
low_validation_scores = st.floats(min_value=0.0, max_value=0.84)

# Strategy for generating high validation scores (above 0.85 threshold)
high_validation_scores = st.floats(min_value=0.85, max_value=1.0)

# Strategy for generating compression levels
compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])

# Strategy for generating providers
providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])


class TestRetryOnLowValidationScore:
    """
    Property 17: Retry on Low Validation Score
    
    For any compression result with validation_score below 0.85 and compression_level
    not at "light", the system should retry compression with the next lower compression level.
    """

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        initial_level=st.sampled_from([CompressionLevel.AGGRESSIVE, CompressionLevel.BALANCED]),
        low_score=low_validation_scores,
        high_score=high_validation_scores
    )
    async def test_retry_on_low_validation_score_with_eventual_success(
        self,
        input_text: str,
        provider: Provider,
        initial_level: CompressionLevel,
        low_score: float,
        high_score: float
    ):
        """
        Property: When validation score is below 0.85, system retries with lower compression level.
        
        **Validates: Requirements 5.4, 18.1**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100, 80]  # original, compressed
        mock_token_engine.calculate_cost.side_effect = [0.01, 0.008]  # original, compressed
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # First attempt: low score (triggers retry), second attempt: high score (success)
        mock_validation_engine.validate = AsyncMock(side_effect=[low_score, high_score])
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory to return a mock adapter
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing with initial compression level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=initial_level
            )
            
            result = await engine.compress(request)
            
            # Then the system should have retried with a lower compression level
            assert mock_adapter.compress.call_count == 2
            
            # Verify the compression levels used in the calls
            calls = mock_adapter.compress.call_args_list
            
            # First call should use the initial level
            first_prompt = calls[0][0][0]  # First positional argument (prompt)
            assert f"Compression Level: {initial_level.value}" in first_prompt
            
            # Second call should use the downgraded level
            second_prompt = calls[1][0][0]
            expected_downgraded_level = _get_downgraded_level(initial_level)
            assert f"Compression Level: {expected_downgraded_level.value}" in second_prompt
            
            # Verify validation was called twice
            assert mock_validation_engine.validate.call_count == 2
            
            # Final result should have the high validation score and no warning
            assert result.validation_score == high_score
            assert result.warning is False

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_retry_from_aggressive_to_balanced_to_light(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: System retries through all compression levels when validation fails.
        
        **Validates: Requirements 5.4, 18.1**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100, 80, 85, 90]  # original, compressed attempts
        mock_token_engine.calculate_cost.side_effect = [0.01, 0.008, 0.0085, 0.009]
        mock_token_engine.calculate_tokens_saved.return_value = 10
        mock_token_engine.calculate_cost_saved.return_value = 0.001
        mock_token_engine.calculate_savings_percentage.return_value = 10.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # All attempts return low scores (triggers maximum retries)
        mock_validation_engine.validate = AsyncMock(side_effect=[low_score, low_score, low_score])
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing starting with aggressive level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then the system should have tried all three compression levels
            assert mock_adapter.compress.call_count == 3
            
            # Verify the progression: aggressive -> balanced -> light
            calls = mock_adapter.compress.call_args_list
            
            first_prompt = calls[0][0][0]
            assert "Compression Level: aggressive" in first_prompt
            
            second_prompt = calls[1][0][0]
            assert "Compression Level: balanced" in second_prompt
            
            third_prompt = calls[2][0][0]
            assert "Compression Level: light" in third_prompt
            
            # Verify validation was called three times
            assert mock_validation_engine.validate.call_count == 3
            
            # Final result should have warning flag set due to persistent low validation
            assert result.validation_score == low_score
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_no_retry_when_starting_at_light_level(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: No retry occurs when already at light compression level.
        
        **Validates: Requirements 5.4, 18.1**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100, 90]  # original, compressed
        mock_token_engine.calculate_cost.side_effect = [0.01, 0.009]
        mock_token_engine.calculate_tokens_saved.return_value = 10
        mock_token_engine.calculate_cost_saved.return_value = 0.001
        mock_token_engine.calculate_savings_percentage.return_value = 10.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=low_score)
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing starting with light level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            result = await engine.compress(request)
            
            # Then no retry should occur (only one compression attempt)
            assert mock_adapter.compress.call_count == 1
            assert mock_validation_engine.validate.call_count == 1
            
            # Verify it used light level
            call_prompt = mock_adapter.compress.call_args[0][0]
            assert "Compression Level: light" in call_prompt
            
            # Warning flag should be set due to low validation score
            assert result.validation_score == low_score
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        initial_level=compression_levels,
        high_score=high_validation_scores
    )
    async def test_no_retry_when_validation_score_is_high(
        self,
        input_text: str,
        provider: Provider,
        initial_level: CompressionLevel,
        high_score: float
    ):
        """
        Property: No retry occurs when validation score is >= 0.85.
        
        **Validates: Requirements 5.4, 18.1**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100, 80]  # original, compressed
        mock_token_engine.calculate_cost.side_effect = [0.01, 0.008]
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=high_score)
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing with any initial level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=initial_level
            )
            
            result = await engine.compress(request)
            
            # Then no retry should occur (only one compression attempt)
            assert mock_adapter.compress.call_count == 1
            assert mock_validation_engine.validate.call_count == 1
            
            # Verify it used the initial level
            call_prompt = mock_adapter.compress.call_args[0][0]
            assert f"Compression Level: {initial_level.value}" in call_prompt
            
            # No warning flag should be set
            assert result.validation_score == high_score
            assert result.warning is False

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_retry_respects_maximum_retry_limit(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: System respects maximum retry limit of 2 attempts.
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100] + [80] * 10  # original + many compressed
        mock_token_engine.calculate_cost.side_effect = [0.01] + [0.008] * 10
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # Always return low scores to trigger maximum retries
        mock_validation_engine.validate = AsyncMock(return_value=low_score)
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing starting with aggressive level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then the system should not exceed MAX_RETRIES (2) + 1 initial attempt = 3 total
            assert mock_adapter.compress.call_count <= 3
            assert mock_validation_engine.validate.call_count <= 3
            
            # Verify the engine's MAX_RETRIES constant
            assert engine.MAX_RETRIES == 2
            
            # Warning flag should be set due to persistent low validation
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers
    )
    async def test_retry_preserves_validation_threshold_constant(
        self,
        input_text: str,
        provider: Provider
    ):
        """
        Property: Retry logic uses the correct validation threshold (0.85).
        
        **Validates: Requirements 5.4, 18.1**
        """
        # Given a compression engine
        engine = CompressionEngine()
        
        # Then the validation threshold should be 0.85
        assert engine.VALIDATION_THRESHOLD == 0.85
        
        # And this threshold should be used consistently in retry decisions
        # (This is verified implicitly by the other tests that use scores around 0.85)


def _get_downgraded_level(current_level: CompressionLevel) -> CompressionLevel:
    """Helper function to get the expected downgraded compression level."""
    if current_level == CompressionLevel.AGGRESSIVE:
        return CompressionLevel.BALANCED
    elif current_level == CompressionLevel.BALANCED:
        return CompressionLevel.LIGHT
    else:
        # Already at LIGHT, can't downgrade further
        return CompressionLevel.LIGHT