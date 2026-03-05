"""
Property-Based Tests for Warning Flag on Failed Validation

**Property 18: Warning Flag on Failed Validation**
**Validates: Requirements 5.5**
"""
import pytest
from hypothesis import given, strategies as st
from unittest.mock import AsyncMock, Mock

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

# Strategy for generating providers
providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])


def create_mock_token_engine():
    """Create a properly configured mock token engine."""
    mock_token_engine = Mock(spec=TokenEngine)
    
    def count_tokens_side_effect(text, model):
        # Return different token counts based on text length to simulate compression
        if len(text) > 100:  # Assume this is original text
            return 100
        else:  # Assume this is compressed text
            return 80
    
    def calculate_cost_side_effect(tokens, model, provider, is_input=True):
        return tokens * 0.0001  # Simple cost calculation
    
    mock_token_engine.count_tokens.side_effect = count_tokens_side_effect
    mock_token_engine.calculate_cost.side_effect = calculate_cost_side_effect
    mock_token_engine.calculate_tokens_saved.return_value = 20
    mock_token_engine.calculate_cost_saved.return_value = 0.002
    mock_token_engine.calculate_savings_percentage.return_value = 20.0
    
    return mock_token_engine


class TestWarningFlagOnFailedValidation:
    """
    Property 18: Warning Flag on Failed Validation
    
    For any compression result where validation_score remains below 0.85 after all retries,
    the response should have the warning flag set to true.
    """

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_warning_flag_set_when_validation_fails_at_light_level(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: Warning flag is set when validation fails at light compression level.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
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
            
            # When compressing starting with light level (no retry possible)
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            result = await engine.compress(request)
            
            # Then the warning flag should be set due to failed validation
            assert result.warning is True
            assert result.validation_score == low_score
            
            # Verify only one compression attempt (no retries possible at light level)
            assert mock_adapter.compress.call_count == 1
            assert mock_validation_engine.validate.call_count == 1

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_warning_flag_set_after_maximum_retries_exhausted(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: Warning flag is set when validation fails after all retries are exhausted.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # All validation attempts return low scores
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
            
            # When compressing starting with aggressive level (allows maximum retries)
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then the warning flag should be set due to persistent validation failure
            assert result.warning is True
            assert result.validation_score == low_score
            
            # Verify all compression levels were attempted (aggressive -> balanced -> light)
            assert mock_adapter.compress.call_count == 3
            assert mock_validation_engine.validate.call_count == 3

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        high_score=high_validation_scores
    )
    async def test_warning_flag_not_set_when_validation_succeeds(
        self,
        input_text: str,
        provider: Provider,
        high_score: float
    ):
        """
        Property: Warning flag is not set when validation score is >= 0.85.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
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
            
            # When compressing with any compression level
            for compression_level in [CompressionLevel.LIGHT, CompressionLevel.BALANCED, CompressionLevel.AGGRESSIVE]:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model="test-model",
                    api_key="test-key",
                    compression_level=compression_level
                )
                
                result = await engine.compress(request)
                
                # Then the warning flag should not be set
                assert result.warning is False
                assert result.validation_score == high_score
                
                # Reset mocks for next iteration
                mock_adapter.compress.reset_mock()
                mock_validation_engine.validate.reset_mock()

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores,
        high_score=high_validation_scores
    )
    async def test_warning_flag_not_set_when_retry_succeeds(
        self,
        input_text: str,
        provider: Provider,
        low_score: float,
        high_score: float
    ):
        """
        Property: Warning flag is not set when retry with lower compression level succeeds.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # First attempt fails, second attempt succeeds
        mock_validation_engine.validate = AsyncMock(side_effect=[low_score, high_score])
        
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
            
            # When compressing starting with aggressive level (allows retry)
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then the warning flag should not be set because retry succeeded
            assert result.warning is False
            assert result.validation_score == high_score
            
            # Verify retry occurred (2 compression attempts)
            assert mock_adapter.compress.call_count == 2
            assert mock_validation_engine.validate.call_count == 2

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_warning_flag_respects_validation_threshold(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: Warning flag logic uses the correct validation threshold (0.85).
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine
        engine = CompressionEngine()
        
        # Then the validation threshold should be 0.85
        assert engine.VALIDATION_THRESHOLD == 0.85
        
        # And scores below this threshold should trigger warning flag
        # (This is verified by the other tests that use low_score < 0.85)
        
        # Verify that the threshold is exactly at the boundary
        assert low_score < engine.VALIDATION_THRESHOLD

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers
    )
    async def test_warning_flag_boundary_conditions(
        self,
        input_text: str,
        provider: Provider
    ):
        """
        Property: Warning flag behavior at validation threshold boundary.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=Mock(spec=ValidationEngine)
        )
        
        # Mock the provider factory
        with pytest.MonkeyPatch().context() as m:
            mock_adapter = Mock(spec=ProviderAdapter)
            mock_adapter.compress = AsyncMock(return_value="compressed text")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # Test score exactly at threshold (0.85) - should NOT set warning
            engine.validation_engine.validate = AsyncMock(return_value=0.85)
            
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            result = await engine.compress(request)
            assert result.warning is False
            assert result.validation_score == 0.85
            
            # Reset mocks
            mock_adapter.compress.reset_mock()
            engine.validation_engine.validate.reset_mock()
            
            # Test score just below threshold (0.849) - should set warning
            engine.validation_engine.validate = AsyncMock(return_value=0.849)
            
            result = await engine.compress(request)
            assert result.warning is True
            assert result.validation_score == 0.849

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        low_score=low_validation_scores
    )
    async def test_warning_flag_persists_through_response_creation(
        self,
        input_text: str,
        provider: Provider,
        low_score: float
    ):
        """
        Property: Warning flag is correctly included in the final CompressionResponse.
        
        **Validates: Requirements 5.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = create_mock_token_engine()
        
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
            
            # When compressing with light level (triggers warning due to low validation)
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="test-model",
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            result = await engine.compress(request)
            
            # Then the response should be a valid CompressionResponse with warning flag
            assert hasattr(result, 'warning')
            assert isinstance(result.warning, bool)
            assert result.warning is True
            
            # Verify all other required fields are present
            assert hasattr(result, 'compressed_text')
            assert hasattr(result, 'validation_score')
            assert hasattr(result, 'original_tokens')
            assert hasattr(result, 'compressed_tokens')
            assert hasattr(result, 'content_type')
            
            # Verify the warning correlates with low validation score
            assert result.validation_score < engine.VALIDATION_THRESHOLD