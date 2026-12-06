"""
Property Test: Skill Injection

Property 10: For any compression request, the compression prompt sent to the LLM 
should contain the skill instructions corresponding to the detected content type.

Validates: Requirements 3.5
"""

import pytest
from hypothesis import given, strategies as st, assume
from unittest.mock import AsyncMock, MagicMock, patch

from app.models import CompressionRequest, Provider, CompressionLevel, ContentType
from app.engine.compression import CompressionEngine
from app.engine.content_detector import ContentDetector
from app.engine.skill_registry import SkillRegistry
from app.engine.token_engine import TokenEngine
from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter


class TestSkillInjection:
    """Property tests for skill injection into compression prompts."""

    @pytest.mark.asyncio
    @given(
        input_text=st.text(min_size=10, max_size=1000),
        provider=st.sampled_from(list(Provider)),
        model=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        api_key=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
        compression_level=st.sampled_from(list(CompressionLevel)),
        content_type=st.sampled_from(list(ContentType)),
        skill_content=st.text(min_size=10, max_size=500)
    )
    async def test_compression_prompt_contains_detected_skill(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        content_type: ContentType,
        skill_content: str
    ):
        """
        Property: For any compression request, the compression prompt sent to the LLM
        should contain the skill instructions corresponding to the detected content type.
        """
        # Arrange
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock all dependencies
        mock_content_detector = MagicMock(spec=ContentDetector)
        mock_content_detector.detect.return_value = content_type
        
        mock_skill_registry = MagicMock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = skill_content
        
        mock_token_engine = MagicMock(spec=TokenEngine)
        mock_token_engine.count_tokens.return_value = 100
        mock_token_engine.calculate_cost.return_value = 0.01
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = MagicMock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=0.9)
        
        mock_provider_adapter = AsyncMock(spec=ProviderAdapter)
        mock_provider_adapter.compress = AsyncMock(return_value="compressed text")
        
        # Create engine with mocked dependencies
        engine = CompressionEngine(
            content_detector=mock_content_detector,
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            # Act
            await engine.compress(request)
        
        # Assert: Verify skill was retrieved for detected content type
        mock_content_detector.detect.assert_called_once_with(input_text)
        mock_skill_registry.get_skill.assert_called_once_with(content_type)
        
        # Assert: Verify provider was called with prompt containing skill
        mock_provider_adapter.compress.assert_called_once()
        call_args = mock_provider_adapter.compress.call_args
        compression_prompt = call_args[0][0]  # First positional argument
        
        # The compression prompt should contain the skill content
        assert skill_content in compression_prompt, (
            f"Compression prompt should contain skill content '{skill_content}' "
            f"for content type {content_type.value}"
        )

    @pytest.mark.asyncio
    @given(
        input_text=st.text(min_size=10, max_size=1000),
        provider=st.sampled_from(list(Provider)),
        model=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        api_key=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
        compression_level=st.sampled_from(list(CompressionLevel)),
        content_type=st.sampled_from(list(ContentType))
    )
    async def test_compression_prompt_contains_compression_level(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        content_type: ContentType
    ):
        """
        Property: For any compression request, the compression prompt should contain
        the specified compression level.
        """
        # Arrange
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        skill_content = "Test skill instructions"
        
        # Mock all dependencies
        mock_content_detector = MagicMock(spec=ContentDetector)
        mock_content_detector.detect.return_value = content_type
        
        mock_skill_registry = MagicMock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = skill_content
        
        mock_token_engine = MagicMock(spec=TokenEngine)
        mock_token_engine.count_tokens.return_value = 100
        mock_token_engine.calculate_cost.return_value = 0.01
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = MagicMock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=0.9)
        
        mock_provider_adapter = AsyncMock(spec=ProviderAdapter)
        mock_provider_adapter.compress = AsyncMock(return_value="compressed text")
        
        # Create engine with mocked dependencies
        engine = CompressionEngine(
            content_detector=mock_content_detector,
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            # Act
            await engine.compress(request)
        
        # Assert: Verify provider was called with prompt containing compression level
        mock_provider_adapter.compress.assert_called_once()
        call_args = mock_provider_adapter.compress.call_args
        compression_prompt = call_args[0][0]  # First positional argument
        
        # The compression prompt should contain the compression level
        assert compression_level.value in compression_prompt, (
            f"Compression prompt should contain compression level '{compression_level.value}'"
        )

    @pytest.mark.asyncio
    @given(
        input_text=st.text(min_size=10, max_size=1000),
        provider=st.sampled_from(list(Provider)),
        model=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        api_key=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
        compression_level=st.sampled_from(list(CompressionLevel)),
        content_type=st.sampled_from(list(ContentType)),
        skill_content=st.text(min_size=10, max_size=500)
    )
    async def test_compression_prompt_contains_original_text(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        content_type: ContentType,
        skill_content: str
    ):
        """
        Property: For any compression request, the compression prompt should contain
        the original input text to be compressed.
        """
        # Arrange
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock all dependencies
        mock_content_detector = MagicMock(spec=ContentDetector)
        mock_content_detector.detect.return_value = content_type
        
        mock_skill_registry = MagicMock(spec=SkillRegistry)
        mock_skill_registry.get_skill.return_value = skill_content
        
        mock_token_engine = MagicMock(spec=TokenEngine)
        mock_token_engine.count_tokens.return_value = 100
        mock_token_engine.calculate_cost.return_value = 0.01
        mock_token_engine.calculate_tokens_saved.return_value = 20
        mock_token_engine.calculate_cost_saved.return_value = 0.002
        mock_token_engine.calculate_savings_percentage.return_value = 20.0
        
        mock_validation_engine = MagicMock(spec=ValidationEngine)
        mock_validation_engine.validate = AsyncMock(return_value=0.9)
        
        mock_provider_adapter = AsyncMock(spec=ProviderAdapter)
        mock_provider_adapter.compress = AsyncMock(return_value="compressed text")
        
        # Create engine with mocked dependencies
        engine = CompressionEngine(
            content_detector=mock_content_detector,
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            validation_engine=mock_validation_engine
        )
        
        # Mock the provider factory
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            # Act
            await engine.compress(request)
        
        # Assert: Verify provider was called with prompt containing original text
        mock_provider_adapter.compress.assert_called_once()
        call_args = mock_provider_adapter.compress.call_args
        compression_prompt = call_args[0][0]  # First positional argument
        
        # The compression prompt should contain the original input text
        assert input_text in compression_prompt, (
            f"Compression prompt should contain the original input text"
        )

    @given(
        content_type_1=st.sampled_from(list(ContentType)),
        content_type_2=st.sampled_from(list(ContentType)),
        skill_content_1=st.text(min_size=10, max_size=500),
        skill_content_2=st.text(min_size=10, max_size=500)
    )
    def test_different_content_types_use_different_skills(
        self,
        content_type_1: ContentType,
        content_type_2: ContentType,
        skill_content_1: str,
        skill_content_2: str
    ):
        """
        Property: Different content types should result in different skill instructions
        being injected into the compression prompt.
        """
        assume(content_type_1 != content_type_2)
        assume(skill_content_1 != skill_content_2)
        
        # Arrange
        engine = CompressionEngine()
        
        # Act: Build prompts for different content types
        prompt_1 = engine._build_compression_prompt(
            "test input",
            skill_content_1,
            CompressionLevel.BALANCED
        )
        
        prompt_2 = engine._build_compression_prompt(
            "test input",
            skill_content_2,
            CompressionLevel.BALANCED
        )
        
        # Assert: Different skills should result in different prompts
        assert prompt_1 != prompt_2, (
            f"Different content types should produce different compression prompts"
        )
        
        # Assert: Each prompt should contain its respective skill
        assert skill_content_1 in prompt_1
        assert skill_content_2 in prompt_2
        assert skill_content_1 not in prompt_2
        assert skill_content_2 not in prompt_1

    @given(
        input_text=st.text(min_size=10, max_size=1000),
        skill_content=st.text(min_size=10, max_size=500),
        compression_level=st.sampled_from(list(CompressionLevel))
    )
    def test_skill_injection_is_deterministic(
        self,
        input_text: str,
        skill_content: str,
        compression_level: CompressionLevel
    ):
        """
        Property: For the same inputs, skill injection should produce identical prompts.
        """
        # Arrange
        engine = CompressionEngine()
        
        # Act: Build the same prompt twice
        prompt_1 = engine._build_compression_prompt(input_text, skill_content, compression_level)
        prompt_2 = engine._build_compression_prompt(input_text, skill_content, compression_level)
        
        # Assert: Should be identical
        assert prompt_1 == prompt_2, (
            "Skill injection should be deterministic for the same inputs"
        )