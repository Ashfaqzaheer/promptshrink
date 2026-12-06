"""Unit tests for Compression Engine."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.engine.compression import CompressionEngine
from app.engine.skill_registry import SkillNotFoundError
from app.models import (
    CompressionRequest,
    CompressionResponse,
    Provider,
    CompressionLevel,
    ContentType,
)
from app.utils.errors import ProviderError


@pytest.mark.asyncio
async def test_compress_successful_workflow():
    """Test successful compression workflow with all components."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Remove redundancy and use concise phrasing."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.side_effect = [100, 50]  # original, compressed
    mock_token_engine.calculate_cost.side_effect = [0.003, 0.0015]  # original, compressed
    mock_token_engine.calculate_tokens_saved.return_value = 50
    mock_token_engine.calculate_cost_saved.return_value = 0.0015
    mock_token_engine.calculate_savings_percentage.return_value = 50.0
    
    mock_validation_engine = AsyncMock()
    mock_validation_engine.validate.return_value = 0.95
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="This is a test text that needs compression.",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.return_value = "Test text needs compression."
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        response = await engine.compress(request)
    
    # Verify response
    assert isinstance(response, CompressionResponse)
    assert response.compressed_text == "Test text needs compression."
    assert response.original_tokens == 100
    assert response.compressed_tokens == 50
    assert response.tokens_saved == 50
    assert response.original_cost == 0.003
    assert response.compressed_cost == 0.0015
    assert response.cost_saved == 0.0015
    assert response.savings_percentage == 50.0
    assert response.content_type == ContentType.PROSE
    assert response.validation_score == 0.95
    assert response.warning is False
    
    # Verify components were called
    mock_content_detector.detect.assert_called_once()
    mock_skill_registry.get_skill.assert_called_once_with(ContentType.PROSE)
    mock_adapter.compress.assert_called_once()
    mock_validation_engine.validate.assert_called_once()


@pytest.mark.asyncio
async def test_compress_retry_on_low_validation():
    """Test retry logic when validation score is below threshold."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.CODE_SNIPPET
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Remove comments and simplify."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.side_effect = [200, 150, 180]  # original, first attempt, retry
    mock_token_engine.calculate_cost.side_effect = [0.006, 0.0045, 0.0054]
    mock_token_engine.calculate_tokens_saved.return_value = 20
    mock_token_engine.calculate_cost_saved.return_value = 0.0006
    mock_token_engine.calculate_savings_percentage.return_value = 10.0
    
    mock_validation_engine = AsyncMock()
    # First validation fails, second passes
    mock_validation_engine.validate.side_effect = [0.75, 0.90]
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request with aggressive level
    request = CompressionRequest(
        input_text="def test(): pass",
        provider=Provider.OPENAI,
        model="gpt-4",
        api_key="test-key",
        compression_level=CompressionLevel.AGGRESSIVE
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.side_effect = ["def test():pass", "def test(): pass"]
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        response = await engine.compress(request)
    
    # Verify retry occurred
    assert mock_adapter.compress.call_count == 2
    assert mock_validation_engine.validate.call_count == 2
    
    # Verify response
    assert response.validation_score == 0.90
    assert response.warning is False


@pytest.mark.asyncio
async def test_compress_warning_flag_after_max_retries():
    """Test warning flag is set when validation remains low after retries."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress text."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.return_value = 100
    mock_token_engine.calculate_cost.return_value = 0.003
    mock_token_engine.calculate_tokens_saved.return_value = 50
    mock_token_engine.calculate_cost_saved.return_value = 0.0015
    mock_token_engine.calculate_savings_percentage.return_value = 50.0
    
    mock_validation_engine = AsyncMock()
    # All validations fail
    mock_validation_engine.validate.return_value = 0.70
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request with aggressive level
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.AGGRESSIVE
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.return_value = "Txt"
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        response = await engine.compress(request)
    
    # Verify max retries occurred (aggressive -> balanced -> light)
    assert mock_adapter.compress.call_count == 3
    
    # Verify warning flag is set
    assert response.warning is True
    assert response.validation_score == 0.70


@pytest.mark.asyncio
async def test_compress_timeout():
    """Test timeout handling for compression workflow."""
    # Create mock dependencies that take too long
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.return_value = 100
    mock_token_engine.calculate_cost.return_value = 0.003
    
    mock_validation_engine = AsyncMock()
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Override timeout for testing
    engine.COMPRESSION_TIMEOUT = 0.1
    
    # Create test request
    request = CompressionRequest(
        input_text="Test",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Mock provider adapter with slow response
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        
        async def slow_compress(*args, **kwargs):
            import asyncio
            await asyncio.sleep(1)
            return "Compressed"
        
        mock_adapter.compress = slow_compress
        mock_factory.return_value = mock_adapter
        
        # Execute compression and expect timeout
        with pytest.raises(TimeoutError) as exc_info:
            await engine.compress(request)
        
        assert "timed out" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_compress_clears_sensitive_data():
    """Test that sensitive data is cleared after compression."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.return_value = 100
    mock_token_engine.calculate_cost.return_value = 0.003
    mock_token_engine.calculate_tokens_saved.return_value = 50
    mock_token_engine.calculate_cost_saved.return_value = 0.0015
    mock_token_engine.calculate_savings_percentage.return_value = 50.0
    
    mock_validation_engine = AsyncMock()
    mock_validation_engine.validate.return_value = 0.95
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Sensitive data here",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="secret-api-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Store original values
    original_text = request.input_text
    original_key = request.api_key
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.return_value = "Compressed"
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        await engine.compress(request)
    
    # Verify sensitive data was cleared
    assert request.input_text == ""
    assert request.api_key == ""
    assert request.input_text != original_text
    assert request.api_key != original_key


@pytest.mark.asyncio
async def test_compress_downgrade_levels():
    """Test compression level downgrade sequence."""
    engine = CompressionEngine()
    
    # Test downgrade from aggressive
    assert engine._downgrade_compression_level(CompressionLevel.AGGRESSIVE) == CompressionLevel.BALANCED
    
    # Test downgrade from balanced
    assert engine._downgrade_compression_level(CompressionLevel.BALANCED) == CompressionLevel.LIGHT
    
    # Test downgrade from light (should return None)
    assert engine._downgrade_compression_level(CompressionLevel.LIGHT) is None


def test_build_compression_prompt():
    """Test compression prompt building with skill and level."""
    engine = CompressionEngine()
    
    input_text = "Test input"
    skill = "Remove redundancy"
    level = CompressionLevel.BALANCED
    
    prompt = engine._build_compression_prompt(input_text, skill, level)
    
    # Verify prompt contains all required elements
    assert "balance" in prompt.lower()  # Check for "balance" (part of "Balance semantic preservation")
    assert input_text in prompt
    assert "concise" in prompt.lower()
    assert "semantic" in prompt.lower()


@pytest.mark.asyncio
async def test_compress_skill_not_found_error():
    """Test error propagation when skill is not found."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.side_effect = SkillNotFoundError("Skill not found")
    
    mock_token_engine = MagicMock()
    mock_validation_engine = AsyncMock()
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Execute compression and expect ProviderError
    with pytest.raises(ProviderError) as exc_info:
        await engine.compress(request)
    
    assert "Compression skill not available" in str(exc_info.value)
    
    # Verify sensitive data was still cleared
    assert request.input_text == ""
    assert request.api_key == ""


@pytest.mark.asyncio
async def test_compress_provider_error_propagation():
    """Test error propagation from provider adapter."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress text."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.return_value = 100
    mock_token_engine.calculate_cost.return_value = 0.003
    
    mock_validation_engine = AsyncMock()
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="invalid-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Mock provider adapter to raise ProviderError
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.side_effect = ProviderError("Invalid API key for provider")
        mock_factory.return_value = mock_adapter
        
        # Execute compression and expect ProviderError to propagate
        with pytest.raises(ProviderError) as exc_info:
            await engine.compress(request)
        
        assert "Invalid API key for provider" in str(exc_info.value)
    
    # Verify sensitive data was still cleared
    assert request.input_text == ""
    assert request.api_key == ""


@pytest.mark.asyncio
async def test_compress_validation_error_propagation():
    """Test error propagation from validation engine."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress text."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.return_value = 100
    mock_token_engine.calculate_cost.return_value = 0.003
    
    mock_validation_engine = AsyncMock()
    mock_validation_engine.validate.side_effect = ProviderError("Validation service unavailable")
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.compress.return_value = "Compressed text"
        mock_factory.return_value = mock_adapter
        
        # Execute compression and expect validation error to propagate
        with pytest.raises(ProviderError) as exc_info:
            await engine.compress(request)
        
        assert "Validation service unavailable" in str(exc_info.value)
    
    # Verify sensitive data was still cleared
    assert request.input_text == ""
    assert request.api_key == ""


@pytest.mark.asyncio
async def test_compress_token_engine_error_propagation():
    """Test error propagation from token engine."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.PROSE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Compress text."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.side_effect = ValueError("Invalid model for tokenization")
    
    mock_validation_engine = AsyncMock()
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="invalid-model",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Execute compression and expect ValueError to propagate
    with pytest.raises(ValueError) as exc_info:
        await engine.compress(request)
    
    assert "Invalid model for tokenization" in str(exc_info.value)
    
    # Verify sensitive data was still cleared
    assert request.input_text == ""
    assert request.api_key == ""


@pytest.mark.asyncio
async def test_compress_content_detector_error_propagation():
    """Test error propagation from content detector."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.side_effect = RuntimeError("Content detection failed")
    
    mock_skill_registry = MagicMock()
    mock_token_engine = MagicMock()
    mock_validation_engine = AsyncMock()
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    request = CompressionRequest(
        input_text="Test text",
        provider=Provider.OPENAI,
        model="gpt-3.5-turbo",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    # Execute compression and expect RuntimeError to propagate
    with pytest.raises(RuntimeError) as exc_info:
        await engine.compress(request)
    
    assert "Content detection failed" in str(exc_info.value)
    
    # Verify sensitive data was still cleared
    assert request.input_text == ""
    assert request.api_key == ""


@pytest.mark.asyncio
async def test_compress_multiple_retries_with_different_errors():
    """Test retry logic with different errors on different attempts."""
    # Create mock dependencies
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.CODE_SNIPPET
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Remove comments and simplify."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.side_effect = [200, 150, 180]  # original, first attempt, retry
    mock_token_engine.calculate_cost.side_effect = [0.006, 0.0045, 0.0054]
    mock_token_engine.calculate_tokens_saved.return_value = 20
    mock_token_engine.calculate_cost_saved.return_value = 0.0006
    mock_token_engine.calculate_savings_percentage.return_value = 10.0
    
    mock_validation_engine = AsyncMock()
    # First validation fails, second passes
    mock_validation_engine.validate.side_effect = [0.75, 0.90]
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request with aggressive level
    request = CompressionRequest(
        input_text="def test(): pass  # This is a test",
        provider=Provider.ANTHROPIC,
        model="claude-3-sonnet",
        api_key="test-key",
        compression_level=CompressionLevel.AGGRESSIVE
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        # First compression succeeds, second compression succeeds
        mock_adapter.compress.side_effect = ["def test():pass", "def test(): pass"]
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        response = await engine.compress(request)
    
    # Verify retry occurred (aggressive -> balanced)
    assert mock_adapter.compress.call_count == 2
    assert mock_validation_engine.validate.call_count == 2
    
    # Verify final response
    assert response.validation_score == 0.90
    assert response.warning is False
    assert response.compressed_text == "def test(): pass"


@pytest.mark.asyncio
async def test_compress_successful_workflow_with_all_components():
    """Test complete successful workflow with realistic component interactions."""
    # Create mock dependencies with realistic behavior
    mock_content_detector = MagicMock()
    mock_content_detector.detect.return_value = ContentType.LOG_FILE
    
    mock_skill_registry = MagicMock()
    mock_skill_registry.get_skill.return_value = "Remove timestamps and deduplicate entries."
    
    mock_token_engine = MagicMock()
    mock_token_engine.count_tokens.side_effect = [500, 300]  # original, compressed
    mock_token_engine.calculate_cost.side_effect = [0.015, 0.009]  # original, compressed
    mock_token_engine.calculate_tokens_saved.return_value = 200
    mock_token_engine.calculate_cost_saved.return_value = 0.006
    mock_token_engine.calculate_savings_percentage.return_value = 40.0
    
    mock_validation_engine = AsyncMock()
    mock_validation_engine.validate.return_value = 0.92
    
    # Create engine with mocks
    engine = CompressionEngine(
        skill_registry=mock_skill_registry,
        token_engine=mock_token_engine,
        content_detector=mock_content_detector,
        validation_engine=mock_validation_engine,
    )
    
    # Create test request
    log_text = """
    2024-01-01 10:00:00 INFO Starting application
    2024-01-01 10:00:01 INFO Database connected
    2024-01-01 10:00:02 ERROR Connection failed
    2024-01-01 10:00:03 INFO Retrying connection
    2024-01-01 10:00:04 INFO Connection successful
    """
    
    request = CompressionRequest(
        input_text=log_text,
        provider=Provider.OPENAI,  # Changed from LOCAL to ensure validation runs
        model="gpt-4",
        api_key="test-api-key",
        compression_level=CompressionLevel.BALANCED  # Changed from LIGHT
    )
    
    # Mock provider adapter
    with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
        mock_adapter = AsyncMock()
        compressed_log = "INFO Starting app\nINFO DB connected\nERROR Connection failed\nINFO Retry\nINFO Connected"
        mock_adapter.compress.return_value = compressed_log
        mock_factory.return_value = mock_adapter
        
        # Execute compression
        response = await engine.compress(request)
    
    # Verify all components were called correctly
    mock_content_detector.detect.assert_called_once_with(log_text)
    mock_skill_registry.get_skill.assert_called_once_with(ContentType.LOG_FILE)
    
    # Verify token counting was called for both original and compressed
    assert mock_token_engine.count_tokens.call_count == 2
    assert mock_token_engine.calculate_cost.call_count == 2
    
    # Verify provider adapter was called
    mock_adapter.compress.assert_called_once()
    
    # Verify validation was performed
    mock_validation_engine.validate.assert_called_once()
    
    # Verify response structure and values
    assert isinstance(response, CompressionResponse)
    assert response.compressed_text == compressed_log
    assert response.original_tokens == 500
    assert response.compressed_tokens == 300
    assert response.tokens_saved == 200
    assert response.original_cost == 0.015
    assert response.compressed_cost == 0.009
    assert response.cost_saved == 0.006
    assert response.savings_percentage == 40.0
    assert response.content_type == ContentType.LOG_FILE
    assert response.validation_score == 0.92
    assert response.warning is False
    
    # Verify sensitive data was cleared
    assert request.input_text == ""
    assert request.api_key == ""
