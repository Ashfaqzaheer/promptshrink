"""
Property-Based Tests for Compression Level in Prompt

**Property 23: Compression Level in Prompt**
**Validates: Requirements 7.5**
"""
import pytest
from hypothesis import given, strategies as st, assume, settings
from unittest.mock import MagicMock, AsyncMock, patch

from app.models import CompressionRequest, Provider, CompressionLevel, ContentType
from app.engine.compression import CompressionEngine
from app.engine.content_detector import ContentDetector
from app.engine.skill_registry import SkillRegistry
from app.engine.token_engine import TokenEngine
from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter


# Strategy for generating valid input text
input_text_strategy = st.text(min_size=1, max_size=1000)

# Strategy for generating valid providers
provider_strategy = st.sampled_from(list(Provider))

# Strategy for generating valid models
model_strategy = st.text(min_size=1, max_size=50, alphabet=st.characters(
    whitelist_categories=('Lu', 'Ll', 'Nd'), 
    whitelist_characters='-_.'
))

# Strategy for generating valid API keys
api_key_strategy = st.text(min_size=10, max_size=100, alphabet=st.characters(
    whitelist_categories=('Lu', 'Ll', 'Nd'),
    whitelist_characters='-_.'
))

# Strategy for generating all compression levels
compression_level_strategy = st.sampled_from(list(CompressionLevel))

# Strategy for generating content types
content_type_strategy = st.sampled_from(list(ContentType))


class TestCompressionLevelInPrompt:
    """
    Property 23: Compression Level in Prompt
    
    For any compression request, the prompt sent to the LLM should include
    the specified compression_level value.
    """

    @given(
        input_text=input_text_strategy,
        provider=provider_strategy,
        model=model_strategy,
        api_key=api_key_strategy,
        compression_level=compression_level_strategy,
        content_type=content_type_strategy
    )
    @settings(max_examples=10, deadline=10000)
    @pytest.mark.asyncio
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
        Property: For any compression request, the compression prompt sent to the LLM
        should contain the specified compression_level value.
        
        **Validates: Requirements 7.5**
        """
        # Arrange
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        skill_content = "Test compression skill instructions"
        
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
        
        # The compression prompt should contain the compression level value
        assert compression_level.value in compression_prompt, (
            f"Compression prompt should contain compression level '{compression_level.value}'. "
            f"Prompt was: {compression_prompt[:200]}..."
        )

    @given(
        input_text=input_text_strategy,
        provider=provider_strategy,
        model=model_strategy,
        api_key=api_key_strategy,
        content_type=content_type_strategy
    )
    @settings(max_examples=5, deadline=10000)
    @pytest.mark.asyncio
    async def test_compression_prompt_contains_level_specific_instructions(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        content_type: ContentType
    ):
        """
        Property: For each compression level, the prompt should contain the appropriate
        level-specific instructions.
        
        **Validates: Requirements 7.5**
        """
        # Test each compression level
        for compression_level in CompressionLevel:
            # Arrange
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            skill_content = "Test compression skill instructions"
            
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
            
            # Assert: Verify prompt contains level-specific instructions
            mock_provider_adapter.compress.assert_called()
            call_args = mock_provider_adapter.compress.call_args
            compression_prompt = call_args[0][0]  # First positional argument
            
            # Define expected instructions for each level
            expected_instructions = {
                CompressionLevel.LIGHT: "Prioritize semantic preservation over token reduction",
                CompressionLevel.BALANCED: "Balance semantic preservation and token reduction equally",
                CompressionLevel.AGGRESSIVE: "Prioritize maximum token reduction"
            }
            
            expected_instruction = expected_instructions[compression_level]
            assert expected_instruction in compression_prompt, (
                f"Compression prompt should contain level-specific instruction for {compression_level.value}: "
                f"'{expected_instruction}'. Prompt was: {compression_prompt[:500]}..."
            )

    @given(
        input_text=input_text_strategy,
        provider=provider_strategy,
        model=model_strategy,
        api_key=api_key_strategy,
        compression_level=compression_level_strategy,
        content_type=content_type_strategy
    )
    @settings(max_examples=10, deadline=10000)
    @pytest.mark.asyncio
    async def test_compression_level_appears_in_structured_format(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        content_type: ContentType
    ):
        """
        Property: The compression level should appear in a structured format
        in the prompt (e.g., "Compression Level: light").
        
        **Validates: Requirements 7.5**
        """
        # Arrange
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        skill_content = "Test compression skill instructions"
        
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
        
        # Assert: Verify prompt contains structured compression level format
        mock_provider_adapter.compress.assert_called_once()
        call_args = mock_provider_adapter.compress.call_args
        compression_prompt = call_args[0][0]  # First positional argument
        
        # The compression prompt should contain the structured format
        expected_format = f"Compression Level: {compression_level.value}"
        assert expected_format in compression_prompt, (
            f"Compression prompt should contain structured format '{expected_format}'. "
            f"Prompt was: {compression_prompt[:300]}..."
        )

    @given(
        input_text=input_text_strategy,
        provider=provider_strategy,
        model=model_strategy,
        api_key=api_key_strategy,
        content_type=content_type_strategy
    )
    @settings(max_examples=5, deadline=10000)
    @pytest.mark.asyncio
    async def test_different_compression_levels_produce_different_prompts(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        content_type: ContentType
    ):
        """
        Property: Different compression levels should produce different prompts
        (at least in the compression level section).
        
        **Validates: Requirements 7.5**
        """
        prompts = {}
        
        # Test each compression level and collect prompts
        for compression_level in CompressionLevel:
            # Arrange
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            skill_content = "Test compression skill instructions"
            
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
            
            # Collect the prompt
            call_args = mock_provider_adapter.compress.call_args
            prompts[compression_level] = call_args[0][0]  # First positional argument
        
        # Assert: Verify that different compression levels produce different prompts
        levels = list(CompressionLevel)
        for i in range(len(levels)):
            for j in range(i + 1, len(levels)):
                level1, level2 = levels[i], levels[j]
                prompt1, prompt2 = prompts[level1], prompts[level2]
                
                assert prompt1 != prompt2, (
                    f"Prompts for {level1.value} and {level2.value} should be different. "
                    f"Both contained: {prompt1[:200]}..."
                )
                
                # Verify each prompt contains its specific level
                assert level1.value in prompt1, f"Prompt should contain {level1.value}"
                assert level2.value in prompt2, f"Prompt should contain {level2.value}"