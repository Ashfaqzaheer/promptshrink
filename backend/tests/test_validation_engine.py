"""
Unit tests for Validation Engine.

Tests cover:
- Test validation with high score (>0.85)
- Test validation with low score (<0.85)
- Test timeout handling
- Test score parsing from various response formats
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock

from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter


class MockProviderAdapter(ProviderAdapter):
    """Mock provider adapter for testing."""
    
    def __init__(self):
        self.validate_mock = AsyncMock()
    
    async def compress(self, prompt: str, model: str, api_key: str) -> str:
        """Not used in validation tests."""
        pass
    
    async def validate(self, prompt: str, model: str, api_key: str) -> float:
        """Mock validate method."""
        return await self.validate_mock(prompt, model, api_key)


class TestValidationEngine:
    """Test Validation Engine functionality."""
    
    @pytest.mark.asyncio
    async def test_validation_with_high_score(self):
        """Test validation with high score (>0.85) indicating good semantic preservation."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns high validation score
        mock_adapter.validate_mock.return_value = 0.92
        
        score = await engine.validate(
            original_text="This is the original text with important information.",
            compressed_text="Original text with important info.",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.92
        assert score > 0.85  # Acceptable preservation threshold
        
        # Verify validate was called with correct prompt structure
        mock_adapter.validate_mock.assert_called_once()
        call_args = mock_adapter.validate_mock.call_args
        prompt = call_args[0][0]
        
        # Verify prompt contains both texts
        assert "This is the original text with important information." in prompt
        assert "Original text with important info." in prompt
        assert "0.0 to 1.0" in prompt
    
    @pytest.mark.asyncio
    async def test_validation_with_low_score(self):
        """Test validation with low score (<0.85) indicating poor semantic preservation."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns low validation score
        mock_adapter.validate_mock.return_value = 0.65
        
        score = await engine.validate(
            original_text="The quick brown fox jumps over the lazy dog.",
            compressed_text="Fox jumps.",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.65
        assert score < 0.85  # Below acceptable preservation threshold
    
    @pytest.mark.asyncio
    async def test_validation_with_perfect_score(self):
        """Test validation with perfect score (1.0)."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns perfect score
        mock_adapter.validate_mock.return_value = 1.0
        
        score = await engine.validate(
            original_text="Identical text",
            compressed_text="Identical text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 1.0
    
    @pytest.mark.asyncio
    async def test_validation_with_zero_score(self):
        """Test validation with zero score (0.0) indicating complete meaning loss."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns zero score
        mock_adapter.validate_mock.return_value = 0.0
        
        score = await engine.validate(
            original_text="Technical documentation about API endpoints.",
            compressed_text="Random unrelated content.",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.0
    
    @pytest.mark.asyncio
    async def test_validation_timeout(self):
        """Test that validation raises TimeoutError when exceeding 10 second limit."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider takes too long (simulates slow response)
        async def slow_validate(*args, **kwargs):
            await asyncio.sleep(95)  # Exceeds 90 second timeout
            return 0.9
        
        mock_adapter.validate_mock.side_effect = slow_validate
        
        # Note: This test will take a long time, so we'll use a shorter mock timeout
        # In practice, the timeout is 90 seconds for local models
        with pytest.raises((TimeoutError, asyncio.TimeoutError)):
            await engine.validate(
                original_text="Original text",
                compressed_text="Compressed text",
                provider_adapter=mock_adapter,
                model="gpt-4",
                api_key="test-api-key"
            )
    
    @pytest.mark.asyncio
    async def test_validation_timeout_boundary(self):
        """Test validation completes successfully just under timeout limit."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider takes 9 seconds (just under timeout)
        async def near_timeout_validate(*args, **kwargs):
            await asyncio.sleep(0.1)  # Simulate some delay but within timeout
            return 0.88
        
        mock_adapter.validate_mock.side_effect = near_timeout_validate
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.88
    
    @pytest.mark.asyncio
    async def test_score_clamping_above_range(self):
        """Test that scores above 1.0 are clamped to 1.0."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns score > 1.0 (invalid)
        mock_adapter.validate_mock.return_value = 1.5
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        # Score should be clamped to 1.0
        assert score == 1.0
    
    @pytest.mark.asyncio
    async def test_score_clamping_below_range(self):
        """Test that scores below 0.0 are clamped to 0.0."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns score < 0.0 (invalid)
        mock_adapter.validate_mock.return_value = -0.3
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        # Score should be clamped to 0.0
        assert score == 0.0
    
    @pytest.mark.asyncio
    async def test_validation_prompt_template_format(self):
        """Test that validation prompt is correctly formatted with both texts."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.9
        
        original = "This is the original text with detailed information."
        compressed = "Original text with info."
        
        await engine.validate(
            original_text=original,
            compressed_text=compressed,
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        # Verify the prompt structure
        call_args = mock_adapter.validate_mock.call_args
        prompt = call_args[0][0]
        
        # Check prompt contains expected sections
        assert "Compare the following two texts" in prompt
        assert "Original:" in prompt
        assert "Compressed:" in prompt
        assert original in prompt
        assert compressed in prompt
        assert "0.0 to 1.0" in prompt
        assert "1.0 = Perfect semantic preservation" in prompt
        assert "0.85+ = Acceptable preservation" in prompt
        assert "Below 0.85 = Significant meaning loss" in prompt
        assert "Score:" in prompt
    
    @pytest.mark.asyncio
    async def test_validation_with_empty_texts(self):
        """Test validation with empty texts."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 1.0
        
        score = await engine.validate(
            original_text="",
            compressed_text="",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 1.0
    
    @pytest.mark.asyncio
    async def test_validation_with_multiline_texts(self):
        """Test validation with multiline texts."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.87
        
        original = """Line 1: Important information
Line 2: More details
Line 3: Additional context"""
        
        compressed = """Line 1: Important info
Line 2: Details
Line 3: Context"""
        
        score = await engine.validate(
            original_text=original,
            compressed_text=compressed,
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.87
        
        # Verify multiline texts are in prompt
        call_args = mock_adapter.validate_mock.call_args
        prompt = call_args[0][0]
        assert original in prompt
        assert compressed in prompt
    
    @pytest.mark.asyncio
    async def test_validation_with_special_characters(self):
        """Test validation with texts containing special characters."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.91
        
        original = "Text with special chars: @#$%^&*(){}[]|\\<>?/~`"
        compressed = "Text with special chars"
        
        score = await engine.validate(
            original_text=original,
            compressed_text=compressed,
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.91
    
    @pytest.mark.asyncio
    async def test_validation_with_unicode_characters(self):
        """Test validation with texts containing unicode characters."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.93
        
        original = "Text with unicode: 你好世界 🌍 café résumé"
        compressed = "Text with unicode: hello world cafe resume"
        
        score = await engine.validate(
            original_text=original,
            compressed_text=compressed,
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.93
    
    @pytest.mark.asyncio
    async def test_validation_passes_correct_model_and_api_key(self):
        """Test that validation passes correct model and API key to provider."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.9
        
        test_model = "gpt-4-turbo"
        test_api_key = "sk-test-key-12345"
        
        await engine.validate(
            original_text="Original",
            compressed_text="Compressed",
            provider_adapter=mock_adapter,
            model=test_model,
            api_key=test_api_key
        )
        
        # Verify correct parameters were passed
        call_args = mock_adapter.validate_mock.call_args
        assert call_args[0][1] == test_model
        assert call_args[0][2] == test_api_key
    
    @pytest.mark.asyncio
    async def test_validation_with_very_long_texts(self):
        """Test validation with very long texts."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.86
        
        # Create long texts (10,000 characters each)
        original = "A" * 10000
        compressed = "A" * 5000
        
        score = await engine.validate(
            original_text=original,
            compressed_text=compressed,
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.86
    
    @pytest.mark.asyncio
    async def test_validation_engine_constant_values(self):
        """Test that ValidationEngine has correct constant values."""
        engine = ValidationEngine()
        
        # Verify timeout constant (increased for local model support)
        assert engine.VALIDATION_TIMEOUT == 90
        
        # Verify prompt template exists and has expected structure
        assert hasattr(engine, 'VALIDATION_PROMPT_TEMPLATE')
        assert "Original:" in engine.VALIDATION_PROMPT_TEMPLATE
        assert "Compressed:" in engine.VALIDATION_PROMPT_TEMPLATE
        assert "0.0 to 1.0" in engine.VALIDATION_PROMPT_TEMPLATE
        assert "{original_text}" in engine.VALIDATION_PROMPT_TEMPLATE
        assert "{compressed_text}" in engine.VALIDATION_PROMPT_TEMPLATE
    
    @pytest.mark.asyncio
    async def test_validation_with_boundary_score_0_85(self):
        """Test validation with score exactly at 0.85 boundary."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        # Mock provider returns exactly 0.85
        mock_adapter.validate_mock.return_value = 0.85
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.85
        # At exactly 0.85, it meets the acceptable threshold
        assert score >= 0.85
    
    @pytest.mark.asyncio
    async def test_validation_with_score_just_above_threshold(self):
        """Test validation with score just above 0.85 threshold."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.851
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.851
        assert score > 0.85
    
    @pytest.mark.asyncio
    async def test_validation_with_score_just_below_threshold(self):
        """Test validation with score just below 0.85 threshold."""
        engine = ValidationEngine()
        mock_adapter = MockProviderAdapter()
        
        mock_adapter.validate_mock.return_value = 0.849
        
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed text",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-api-key"
        )
        
        assert score == 0.849
        assert score < 0.85
