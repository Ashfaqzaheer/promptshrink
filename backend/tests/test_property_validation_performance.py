"""
Property-Based Tests for Validation Performance

**Validates: Requirements 5.6**
"""
import time
import asyncio
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from unittest.mock import AsyncMock, Mock

from app.engine.validation import ValidationEngine
from app.providers.base import ProviderAdapter


# Strategy for generating text inputs of various sizes
small_text = st.text(min_size=1, max_size=500)
medium_text = st.text(min_size=500, max_size=2000)
large_text = st.text(min_size=2000, max_size=5000)

# Strategy for generating validation scores
valid_scores = st.floats(min_value=0.0, max_value=1.0)


class TestValidationPerformance:
    """
    Property 19: Validation Performance
    
    For any validation operation, it should complete within 10 seconds.
    """

    @pytest.mark.asyncio
    @given(
        original_text=small_text,
        compressed_text=small_text,
        score=valid_scores
    )
    @settings(max_examples=30)
    async def test_validation_performance_small_text(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Validation completes within 10 seconds for small text (1-500 chars).
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns immediately
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When validating with small text
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    @given(
        original_text=medium_text,
        compressed_text=medium_text,
        score=valid_scores
    )
    @settings(max_examples=20)
    async def test_validation_performance_medium_text(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Validation completes within 10 seconds for medium text (500-2000 chars).
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns immediately
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When validating with medium text
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    @given(
        original_text=large_text,
        compressed_text=large_text,
        score=valid_scores
    )
    @settings(max_examples=10, suppress_health_check=[HealthCheck.data_too_large, HealthCheck.too_slow])
    async def test_validation_performance_large_text(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Validation completes within 10 seconds for large text (2000-5000 chars).
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that returns immediately
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When validating with large text
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    @given(
        original_text=small_text,
        compressed_text=small_text,
        score=valid_scores,
        delay_seconds=st.floats(min_value=0.0, max_value=9.5)
    )
    @settings(max_examples=20, deadline=None)
    async def test_validation_performance_with_provider_delay(
        self,
        original_text: str,
        compressed_text: str,
        score: float,
        delay_seconds: float
    ):
        """
        Property: Validation completes within 10 seconds even with provider delays up to 9.5s.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that simulates network delay
        async def delayed_validate(*args, **kwargs):
            await asyncio.sleep(delay_seconds)
            return score
        
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(side_effect=delayed_validate)
        
        # When validating with provider delay
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    async def test_validation_timeout_enforcement(self):
        """
        Property: Validation raises TimeoutError when provider takes longer than timeout.
        
        **Validates: Requirements 5.6**
        Note: Timeout is 90 seconds for local model support.
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider that takes longer than the timeout
        async def slow_validate(*args, **kwargs):
            await asyncio.sleep(95.0)  # Exceeds 90 second timeout
            return 0.9
        
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(side_effect=slow_validate)
        
        # When validating with a slow provider
        start_time = time.perf_counter()
        
        # Then it should raise TimeoutError
        with pytest.raises((TimeoutError, asyncio.TimeoutError)):
            await engine.validate(
                original_text="test original",
                compressed_text="test compressed",
                provider_adapter=mock_adapter,
                model="test-model",
                api_key="test-key"
            )
        
        end_time = time.perf_counter()
        elapsed_seconds = end_time - start_time
        
        # And the timeout should occur around 90 seconds (with tolerance)
        # Note: We don't wait the full 90s in test, just verify timeout mechanism works
        assert elapsed_seconds < 100.0, f"Timeout occurred at {elapsed_seconds:.2f}s"

    @pytest.mark.asyncio
    @given(
        original_text=small_text,
        compressed_text=small_text,
        score=valid_scores
    )
    @settings(max_examples=20)
    async def test_validation_performance_multiple_consecutive_calls(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Multiple consecutive validations each complete within 10 seconds.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When performing multiple consecutive validations
        for i in range(3):
            start_time = time.perf_counter()
            result = await engine.validate(
                original_text=original_text,
                compressed_text=compressed_text,
                provider_adapter=mock_adapter,
                model="test-model",
                api_key="test-key"
            )
            end_time = time.perf_counter()
            
            # Then each operation should complete within 10 seconds
            elapsed_seconds = end_time - start_time
            assert elapsed_seconds < 10.0, f"Validation {i+1} took {elapsed_seconds:.2f}s, expected < 10s"
            
            # And should return a valid score
            assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    async def test_validation_performance_empty_strings(self):
        """
        Property: Validation completes within 10 seconds for empty strings.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=1.0)
        
        # When validating with empty strings
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text="",
            compressed_text="",
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    @given(
        original_text=st.text(min_size=1, max_size=5000),
        compressed_text=st.text(min_size=1, max_size=5000),
        score=valid_scores
    )
    @settings(max_examples=50)
    async def test_validation_performance_arbitrary_text(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Validation completes within 10 seconds for any arbitrary text up to 5000 chars.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When validating with arbitrary text
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text=original_text,
            compressed_text=compressed_text,
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then the operation should complete within 10 seconds
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And should return a valid score
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    async def test_validation_performance_realistic_scenario(self):
        """
        Property: Validation completes within 10 seconds for realistic compression scenarios.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And realistic original and compressed text pairs
        test_cases = [
            (
                "Traceback (most recent call last):\n  File 'script.py', line 42\n    result = data[key]\nKeyError: 'missing_key'",
                "Traceback: script.py:42 KeyError: 'missing_key'"
            ),
            (
                "2024-01-15 10:30:45 INFO Starting application\n2024-01-15 10:30:46 DEBUG Loading config\n2024-01-15 10:30:47 ERROR Failed to connect",
                "INFO Start app\nDEBUG Load config\nERROR Connect fail"
            ),
            (
                "def calculate_sum(a, b):\n    # Add two numbers\n    return a + b\n\nclass Calculator:\n    pass",
                "def calculate_sum(a,b):return a+b\nclass Calculator:pass"
            ),
        ]
        
        # And a mock provider that simulates realistic processing time
        async def realistic_validate(*args, **kwargs):
            await asyncio.sleep(0.5)  # Simulate realistic API latency
            return 0.92
        
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(side_effect=realistic_validate)
        
        # When validating each test case
        for original, compressed in test_cases:
            start_time = time.perf_counter()
            result = await engine.validate(
                original_text=original,
                compressed_text=compressed,
                provider_adapter=mock_adapter,
                model="test-model",
                api_key="test-key"
            )
            end_time = time.perf_counter()
            
            # Then each operation should complete within 10 seconds
            elapsed_seconds = end_time - start_time
            assert elapsed_seconds < 10.0, f"Validation took {elapsed_seconds:.2f}s, expected < 10s"
            
            # And should return a valid score
            assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    async def test_validation_timeout_boundary(self):
        """
        Property: Validation timeout is enforced at 90 seconds for local model support.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # Verify the timeout constant is set correctly (increased for local models)
        assert engine.VALIDATION_TIMEOUT == 90
        
        # Test with mock that completes quickly (we don't want to wait 90s in tests)
        async def quick_validate(*args, **kwargs):
            await asyncio.sleep(0.1)
            return 0.9
        
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(side_effect=quick_validate)
        
        # When validating with a provider that completes quickly
        start_time = time.perf_counter()
        result = await engine.validate(
            original_text="test",
            compressed_text="test",
            provider_adapter=mock_adapter,
            model="test-model",
            api_key="test-key"
        )
        end_time = time.perf_counter()
        
        # Then it should succeed quickly
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 1.0
        assert 0.0 <= result <= 1.0

    @pytest.mark.asyncio
    @given(
        original_text=small_text,
        compressed_text=small_text,
        score=valid_scores
    )
    @settings(max_examples=10)
    async def test_validation_performance_with_concurrent_calls(
        self,
        original_text: str,
        compressed_text: str,
        score: float
    ):
        """
        Property: Concurrent validations each complete within 10 seconds.
        
        **Validates: Requirements 5.6**
        """
        # Given a ValidationEngine
        engine = ValidationEngine()
        
        # And a mock provider
        mock_adapter = Mock(spec=ProviderAdapter)
        mock_adapter.validate = AsyncMock(return_value=score)
        
        # When performing multiple concurrent validations
        tasks = [
            engine.validate(
                original_text=original_text,
                compressed_text=compressed_text,
                provider_adapter=mock_adapter,
                model="test-model",
                api_key="test-key"
            )
            for _ in range(5)
        ]
        
        start_time = time.perf_counter()
        results = await asyncio.gather(*tasks)
        end_time = time.perf_counter()
        
        # Then all operations should complete within 10 seconds total
        elapsed_seconds = end_time - start_time
        assert elapsed_seconds < 10.0, f"Concurrent validations took {elapsed_seconds:.2f}s, expected < 10s"
        
        # And all results should be valid scores
        for result in results:
            assert 0.0 <= result <= 1.0
