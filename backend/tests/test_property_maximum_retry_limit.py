"""
Property-Based Tests for Maximum Retry Limit

**Property 52: Maximum Retry Limit**
**Validates: Requirements 18.5**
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

# Strategy for generating providers
providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])

# Strategy for generating models
models = st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Pd')))


class TestMaximumRetryLimit:
    """
    Property 52: Maximum Retry Limit
    
    For any compression operation, the total number of retry attempts (for validation 
    score improvement) should not exceed 2.
    """

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models,
        low_score=low_validation_scores
    )
    async def test_maximum_retry_limit_never_exceeded(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        low_score: float
    ):
        """
        Property: Total retry attempts should never exceed MAX_RETRIES (2).
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Test compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        # Provide enough return values for multiple attempts
        mock_token_engine.count_tokens.side_effect = [100] + [80] * 10  # original + compressed attempts
        mock_token_engine.calculate_cost.side_effect = [0.01] + [0.008] * 10
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # Always return low scores to force maximum retries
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
            
            # When compressing starting with aggressive level (maximum possible retries)
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then the total number of compression attempts should not exceed MAX_RETRIES + 1
            # (1 initial attempt + MAX_RETRIES retry attempts)
            max_expected_attempts = engine.MAX_RETRIES + 1
            assert mock_adapter.compress.call_count <= max_expected_attempts
            assert mock_validation_engine.validate.call_count <= max_expected_attempts
            
            # Verify the engine's MAX_RETRIES constant is 2 as per requirement
            assert engine.MAX_RETRIES == 2
            
            # The actual number of attempts should be exactly 3 for aggressive level
            # (aggressive -> balanced -> light)
            assert mock_adapter.compress.call_count == 3
            assert mock_validation_engine.validate.call_count == 3
            
            # Warning flag should be set due to persistent low validation
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models,
        low_score=low_validation_scores
    )
    async def test_maximum_retry_limit_with_balanced_start(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        low_score: float
    ):
        """
        Property: Starting with balanced level should not exceed retry limit.
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.CODE_SNIPPET
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Code compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [150] + [120] * 5  # original + compressed attempts
        mock_token_engine.calculate_cost.side_effect = [0.015] + [0.012] * 5
        mock_token_engine.calculate_tokens_saved.return_value = 30
        mock_token_engine.calculate_cost_saved.return_value = 0.003
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        # Always return low scores to force retries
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
            mock_adapter.compress = AsyncMock(return_value="compressed code")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing starting with balanced level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="test-key",
                compression_level=CompressionLevel.BALANCED
            )
            
            result = await engine.compress(request)
            
            # Then the total attempts should not exceed MAX_RETRIES + 1
            max_expected_attempts = engine.MAX_RETRIES + 1
            assert mock_adapter.compress.call_count <= max_expected_attempts
            assert mock_validation_engine.validate.call_count <= max_expected_attempts
            
            # For balanced start, we expect 2 attempts: balanced -> light
            assert mock_adapter.compress.call_count == 2
            assert mock_validation_engine.validate.call_count == 2
            
            # Warning flag should be set
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models,
        low_score=low_validation_scores
    )
    async def test_maximum_retry_limit_with_light_start(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        low_score: float
    ):
        """
        Property: Starting with light level should not retry (0 retries).
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.LOG_FILE
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Log compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [200, 180]  # original, compressed
        mock_token_engine.calculate_cost.side_effect = [0.02, 0.018]
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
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
            mock_adapter.compress = AsyncMock(return_value="compressed logs")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing starting with light level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            result = await engine.compress(request)
            
            # Then no retries should occur (only 1 attempt)
            assert mock_adapter.compress.call_count == 1
            assert mock_validation_engine.validate.call_count == 1
            
            # This is still within the retry limit (0 retries used out of 2 allowed)
            assert mock_adapter.compress.call_count <= engine.MAX_RETRIES + 1
            
            # Warning flag should be set due to low validation score
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models
    )
    async def test_retry_limit_constant_is_correct(
        self,
        input_text: str,
        provider: Provider,
        model: str
    ):
        """
        Property: The MAX_RETRIES constant should be exactly 2 as per requirement 18.5.
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine
        engine = CompressionEngine()
        
        # Then the MAX_RETRIES constant should be exactly 2
        assert engine.MAX_RETRIES == 2
        
        # This ensures compliance with requirement 18.5:
        # "THE Compression_Engine SHALL limit retries to a maximum of 2 attempts"

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models,
        low_score=low_validation_scores
    )
    async def test_retry_count_tracking_accuracy(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        low_score: float
    ):
        """
        Property: Retry count tracking should be accurate and respect the limit.
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = ContentType.MIXED
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = "Mixed content compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [300] + [250] * 10  # original + compressed attempts
        mock_token_engine.calculate_cost.side_effect = [0.03] + [0.025] * 10
        mock_token_engine.calculate_tokens_saved.return_value = 50
        mock_token_engine.calculate_cost_saved.return_value = 0.005
        mock_token_engine.calculate_savings_percentage.return_value = 16.7
        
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
            mock_adapter.compress = AsyncMock(return_value="compressed mixed content")
            
            def mock_factory_create(provider_enum):
                return mock_adapter
            
            m.setattr("app.engine.compression.ProviderFactory.create", mock_factory_create)
            
            # When compressing with aggressive level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then verify the retry count never exceeds the limit
            total_attempts = mock_adapter.compress.call_count
            retry_attempts = total_attempts - 1  # Subtract initial attempt
            
            assert retry_attempts <= engine.MAX_RETRIES
            assert total_attempts <= engine.MAX_RETRIES + 1
            
            # For aggressive start with persistent low scores, expect exactly 3 attempts
            assert total_attempts == 3
            assert retry_attempts == 2
            
            # Verify all attempts used different compression levels
            calls = mock_adapter.compress.call_args_list
            prompts = [call[0][0] for call in calls]
            
            assert "Compression Level: aggressive" in prompts[0]
            assert "Compression Level: balanced" in prompts[1]
            assert "Compression Level: light" in prompts[2]
            
            # Warning should be set due to persistent low validation
            assert result.warning is True

    @pytest.mark.asyncio
    @given(
        input_text=text_inputs,
        provider=providers,
        model=models,
        content_type=st.sampled_from([
            ContentType.STACK_TRACE,
            ContentType.LOG_FILE,
            ContentType.CODE_SNIPPET,
            ContentType.CSV_TABULAR,
            ContentType.PROSE,
            ContentType.DIAGRAM,
            ContentType.MIXED
        ])
    )
    async def test_retry_limit_enforced_regardless_of_content_type(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        content_type: ContentType
    ):
        """
        Property: Retry limit is enforced regardless of detected content type.
        
        **Validates: Requirements 18.5**
        """
        # Given a compression engine with mocked dependencies
        mock_content_detector = Mock(spec=ContentDetector)
        mock_content_detector.detect.return_value = content_type
        
        mock_skill_registry = Mock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = f"{content_type.value} compression skill"
        
        mock_token_engine = Mock(spec=TokenEngine)
        mock_token_engine.count_tokens.side_effect = [100] + [80] * 5
        mock_token_engine.calculate_cost.side_effect = [0.01] + [0.008] * 5
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = Mock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=0.5)  # Low score
        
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
            
            # When compressing with aggressive level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            result = await engine.compress(request)
            
            # Then retry limit should be enforced regardless of content type
            assert mock_adapter.compress.call_count <= engine.MAX_RETRIES + 1
            assert engine.MAX_RETRIES == 2
            
            # For aggressive start with persistent low scores, expect exactly 3 attempts
            assert mock_adapter.compress.call_count == 3