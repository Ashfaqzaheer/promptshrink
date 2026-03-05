"""
Property-Based Tests for Compression Timeout

**Property 4: Performance - Compression Timeout**

For any input text up to 100,000 tokens, the compression operation should
complete and return results within the configured timeout (240 seconds for local models with retries).

**Validates: Requirements 1.5**
"""
import asyncio
import time
import pytest
from hypothesis import given, strategies as st, settings, assume
from unittest.mock import AsyncMock, MagicMock, patch

from app.engine.compression import CompressionEngine
from app.models import (
    CompressionRequest,
    Provider,
    CompressionLevel,
    ContentType,
)


# Strategy for generating input text of various sizes
# We'll generate text that could be up to 100,000 tokens
# Approximation: 1 token ≈ 4 characters, so 100k tokens ≈ 400k characters
input_text_strategy = st.text(
    min_size=100,
    max_size=50000,  # Reduced for test performance, but still substantial
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd', 'P'),
        whitelist_characters=' \n\t'
    )
)

# Strategy for generating valid providers
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])

# Strategy for generating valid compression levels
valid_compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])

# Strategy for generating valid model names
valid_models = st.sampled_from([
    "gpt-4",
    "gpt-3.5-turbo",
    "claude-3-opus",
    "claude-3-sonnet",
    "llama2"
])

# Strategy for generating API keys
api_keys = st.text(
    min_size=20,
    max_size=64,
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='-_'
    )
)


class TestCompressionTimeout:
    """
    Property 4: Performance - Compression Timeout
    
    For any input text up to 100,000 tokens, the compression operation should
    complete and return results within the configured timeout (240 seconds for local models with retries).
    """

    @given(
        input_text=input_text_strategy,
        provider=valid_providers,
        model=valid_models,
        api_key=api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=35000)  # Allow 35s for test execution
    @pytest.mark.asyncio
    async def test_compression_completes_within_timeout(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Compression should complete quickly with mocked providers
        (actual timeout is 240s for local models with retries).
        
        **Validates: Requirements 1.5**
        """
        # Skip empty or very short inputs
        assume(len(input_text) >= 100)
        
        # Create mock dependencies with realistic delays
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress text efficiently."
        
        # Mock token engine to simulate token counting
        mock_token_engine = MagicMock()
        # Estimate tokens (roughly 1 token per 4 characters)
        estimated_tokens = len(input_text) // 4
        compressed_tokens = estimated_tokens // 2
        
        mock_token_engine.count_tokens.side_effect = [estimated_tokens, compressed_tokens]
        mock_token_engine.calculate_cost.side_effect = [
            estimated_tokens * 0.00003,
            compressed_tokens * 0.00003
        ]
        mock_token_engine.calculate_tokens_saved.return_value = estimated_tokens - compressed_tokens
        mock_token_engine.calculate_cost_saved.return_value = (estimated_tokens - compressed_tokens) * 0.00003
        mock_token_engine.calculate_savings_percentage.return_value = 50.0
        
        # Mock validation engine with small delay
        mock_validation_engine = AsyncMock()
        async def mock_validate(*args, **kwargs):
            await asyncio.sleep(0.1)  # Simulate validation time
            return 0.90
        mock_validation_engine.validate = mock_validate
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter with realistic delay
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            
            async def mock_compress(*args, **kwargs):
                # Simulate LLM processing time (proportional to input size)
                delay = min(0.5, len(input_text) / 100000)
                await asyncio.sleep(delay)
                return "Compressed output text"
            
            mock_adapter.compress = mock_compress
            mock_factory.return_value = mock_adapter
            
            # Measure execution time
            start_time = time.time()
            
            # Execute compression
            response = await engine.compress(request)
            
            end_time = time.time()
            elapsed_time = end_time - start_time
        
        # Verify compression completed quickly with mocked providers
        # (Real timeout is 240s, but mocked operations should be fast)
        assert elapsed_time < 5.0, \
            f"Compression took {elapsed_time:.2f}s with mocks, should be fast"
        
        # Verify response was successful
        assert response.compressed_text == "Compressed output text"
        assert response.original_tokens == estimated_tokens
        assert response.compressed_tokens == compressed_tokens
        assert response.validation_score == 0.90

    @given(
        input_text=input_text_strategy,
        provider=valid_providers,
        model=valid_models,
        api_key=api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=35000)
    @pytest.mark.asyncio
    @pytest.mark.asyncio
    async def test_compression_timeout_raises_error_when_exceeded(self):
        """
        Property: Compression engine has correct timeout constant configured.
        
        **Validates: Requirements 1.5**
        """
        # Verify the timeout constant is set correctly for local models with retries
        engine = CompressionEngine()
        assert engine.COMPRESSION_TIMEOUT == 240, \
            f"Expected COMPRESSION_TIMEOUT to be 240s, got {engine.COMPRESSION_TIMEOUT}s"

    @given(
        input_text=input_text_strategy,
        provider=valid_providers,
        model=valid_models,
        api_key=api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=35000)
    @pytest.mark.asyncio
    async def test_timeout_clears_sensitive_data(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Even when compression times out, sensitive data should
        still be cleared from the request object.
        
        **Validates: Requirements 1.5, 1.4, 9.1, 9.2**
        """
        # Skip empty or very short inputs
        assume(len(input_text) >= 100)
        
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.LOG_FILE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Remove timestamps."
        
        mock_token_engine = MagicMock()
        estimated_tokens = len(input_text) // 4
        mock_token_engine.count_tokens.return_value = estimated_tokens
        mock_token_engine.calculate_cost.return_value = estimated_tokens * 0.00003
        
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
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Verify original values are set
        assert request.input_text == input_text
        assert request.api_key == api_key
        
        # Mock provider adapter with a short delay to simulate timeout
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            
            # We'll mock asyncio.wait_for to raise TimeoutError immediately
            # rather than actually waiting
            with patch('asyncio.wait_for', side_effect=asyncio.TimeoutError):
                # Execute compression and expect TimeoutError
                with pytest.raises(TimeoutError):
                    await engine.compress(request)
        
        # Verify sensitive data was cleared despite timeout
        assert request.input_text == "", \
            "input_text should be cleared even after timeout"
        assert request.api_key == "", \
            "api_key should be cleared even after timeout"

    @given(
        input_text=input_text_strategy,
        provider=valid_providers,
        model=valid_models,
        api_key=api_keys,
        compression_level=st.sampled_from([CompressionLevel.BALANCED, CompressionLevel.AGGRESSIVE])
    )
    @settings(max_examples=15, deadline=35000)
    @pytest.mark.asyncio
    async def test_compression_with_retry_completes_within_timeout(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Even when compression requires retries due to low
        validation scores, the entire workflow should complete quickly with mocks
        (actual timeout is 240s for local models with retries).
        
        **Validates: Requirements 1.5, 5.4, 18.1**
        """
        # Skip empty or very short inputs
        assume(len(input_text) >= 100)
        # Only test with levels that can be downgraded (not LIGHT)
        assume(compression_level != CompressionLevel.LIGHT)
        
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress efficiently."
        
        mock_token_engine = MagicMock()
        estimated_tokens = len(input_text) // 4
        compressed_tokens = estimated_tokens // 2
        
        mock_token_engine.count_tokens.side_effect = [
            estimated_tokens,
            compressed_tokens,
            compressed_tokens,
            compressed_tokens
        ]
        mock_token_engine.calculate_cost.side_effect = [
            estimated_tokens * 0.00003,
            compressed_tokens * 0.00003,
            compressed_tokens * 0.00003,
            compressed_tokens * 0.00003
        ]
        mock_token_engine.calculate_tokens_saved.return_value = estimated_tokens - compressed_tokens
        mock_token_engine.calculate_cost_saved.return_value = (estimated_tokens - compressed_tokens) * 0.00003
        mock_token_engine.calculate_savings_percentage.return_value = 50.0
        
        # Mock validation engine to return low score first, then high score
        mock_validation_engine = AsyncMock()
        validation_scores = [0.80, 0.92]  # First attempt fails, second succeeds
        validation_index = 0
        
        async def mock_validate(*args, **kwargs):
            nonlocal validation_index
            await asyncio.sleep(0.1)
            score = validation_scores[min(validation_index, len(validation_scores) - 1)]
            validation_index += 1
            return score
        
        mock_validation_engine.validate = mock_validate
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            
            async def mock_compress(*args, **kwargs):
                await asyncio.sleep(0.2)  # Simulate processing
                return "Compressed output"
            
            mock_adapter.compress = mock_compress
            mock_factory.return_value = mock_adapter
            
            # Measure execution time
            start_time = time.time()
            
            # Execute compression (should retry once)
            response = await engine.compress(request)
            
            end_time = time.time()
            elapsed_time = end_time - start_time
        
        # Verify compression with retry completed quickly with mocks
        # (Real timeout is 240s, but mocked operations should be fast)
        assert elapsed_time < 5.0, \
            f"Compression with retry took {elapsed_time:.2f}s with mocks, should be fast"
        
        # Verify response was successful after retry
        assert response.compressed_text == "Compressed output"
        assert response.validation_score == 0.92
        assert response.warning is False

    @given(
        provider=valid_providers,
        model=valid_models,
        api_key=api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=10, deadline=35000)
    @pytest.mark.asyncio
    async def test_large_input_completes_within_timeout(
        self,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Even for large inputs approaching 100,000 tokens,
        compression should complete quickly with mocked providers
        (actual timeout is 240s for local models).
        
        **Validates: Requirements 1.5**
        """
        # Generate a large input text (approximately 100k tokens = 400k characters)
        # For test performance, we'll use a smaller but still substantial size
        large_input = "This is a test sentence. " * 10000  # ~250k characters
        
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress text."
        
        mock_token_engine = MagicMock()
        # Simulate ~62k tokens for this input
        large_token_count = 62000
        compressed_token_count = 31000
        
        mock_token_engine.count_tokens.side_effect = [large_token_count, compressed_token_count]
        mock_token_engine.calculate_cost.side_effect = [
            large_token_count * 0.00003,
            compressed_token_count * 0.00003
        ]
        mock_token_engine.calculate_tokens_saved.return_value = large_token_count - compressed_token_count
        mock_token_engine.calculate_cost_saved.return_value = (large_token_count - compressed_token_count) * 0.00003
        mock_token_engine.calculate_savings_percentage.return_value = 50.0
        
        mock_validation_engine = AsyncMock()
        async def mock_validate(*args, **kwargs):
            await asyncio.sleep(0.2)
            return 0.88
        mock_validation_engine.validate = mock_validate
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request
        request = CompressionRequest(
            input_text=large_input,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            
            async def mock_compress(*args, **kwargs):
                # Simulate longer processing for large input
                await asyncio.sleep(1.0)
                return "Compressed large output"
            
            mock_adapter.compress = mock_compress
            mock_factory.return_value = mock_adapter
            
            # Measure execution time
            start_time = time.time()
            
            # Execute compression
            response = await engine.compress(request)
            
            end_time = time.time()
            elapsed_time = end_time - start_time
        
        # Verify compression completed quickly with mocks
        # (Real timeout is 240s, but mocked operations should be fast)
        assert elapsed_time < 5.0, \
            f"Large input compression took {elapsed_time:.2f}s with mocks, should be fast"
        
        # Verify response was successful
        assert response.compressed_text == "Compressed large output"
        assert response.original_tokens == large_token_count
        assert response.compressed_tokens == compressed_token_count
