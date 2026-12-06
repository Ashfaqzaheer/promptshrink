"""
Property-Based Tests for Stateless Request Processing

**Property 27: Stateless Request Processing**

For any sequence of compression requests, each request should be processed
independently without state from previous requests affecting the result.

**Validates: Requirements 9.4**
"""
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, MagicMock, patch

from app.engine.compression import CompressionEngine
from app.models import (
    CompressionRequest,
    Provider,
    CompressionLevel,
    ContentType,
)


# Strategy for generating valid input text
valid_input_text = st.text(
    min_size=10,
    max_size=500,
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd', 'P'),
        whitelist_characters=' \n\t'
    )
)

# Strategy for generating valid API keys
valid_api_keys = st.text(
    min_size=20,
    max_size=64,
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='-_'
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

# Strategy for generating valid content types
valid_content_types = st.sampled_from([
    ContentType.STACK_TRACE,
    ContentType.LOG_FILE,
    ContentType.CODE_SNIPPET,
    ContentType.CSV_TABULAR,
    ContentType.PROSE,
    ContentType.DIAGRAM,
    ContentType.MIXED
])


class TestStatelessRequestProcessing:
    """
    Property 27: Stateless Request Processing
    
    For any sequence of compression requests, each request should be processed
    independently without state from previous requests affecting the result.
    """

    @given(
        # Generate two different requests
        input_text_1=valid_input_text,
        input_text_2=valid_input_text,
        api_key_1=valid_api_keys,
        api_key_2=valid_api_keys,
        provider_1=valid_providers,
        provider_2=valid_providers,
        model_1=valid_models,
        model_2=valid_models,
        compression_level_1=valid_compression_levels,
        compression_level_2=valid_compression_levels,
        content_type_1=valid_content_types,
        content_type_2=valid_content_types,
    )
    @settings(max_examples=20, deadline=10000)
    @pytest.mark.asyncio
    async def test_sequential_requests_are_independent(
        self,
        input_text_1: str,
        input_text_2: str,
        api_key_1: str,
        api_key_2: str,
        provider_1: Provider,
        provider_2: Provider,
        model_1: str,
        model_2: str,
        compression_level_1: CompressionLevel,
        compression_level_2: CompressionLevel,
        content_type_1: ContentType,
        content_type_2: ContentType,
    ):
        """
        Property: Sequential compression requests should be processed
        independently without state from previous requests affecting results.
        
        **Validates: Requirements 9.4**
        """
        # Ensure we have different inputs to test independence
        if input_text_1 == input_text_2:
            input_text_2 = input_text_2 + "_different"
        
        # Create mock dependencies that track call order
        call_order = []
        
        mock_content_detector = MagicMock()
        def detect_side_effect(text):
            call_order.append(f"detect_{text[:10]}")
            # Use text content to determine content type
            if text == input_text_1:
                return content_type_1
            else:
                return content_type_2
        mock_content_detector.detect.side_effect = detect_side_effect
        
        mock_skill_registry = MagicMock()
        def get_skill_side_effect(content_type):
            call_order.append(f"skill_{content_type.value}")
            return f"Compression instructions for {content_type.value}"
        mock_skill_registry.get_skill.side_effect = get_skill_side_effect
        
        mock_token_engine = MagicMock()
        def count_tokens_side_effect(text, model):
            call_order.append(f"count_{text[:10]}_{model}")
            # Return different token counts based on input text
            if text == input_text_1:
                return 100
            elif text == input_text_2:
                return 150
            elif f"compressed_1_{input_text_1[:20]}" in text:
                return 50
            elif f"compressed_2_{input_text_2[:20]}" in text:
                return 75
            else:
                # Default for other compressed text
                return 60
        mock_token_engine.count_tokens.side_effect = count_tokens_side_effect
        
        def calculate_cost_side_effect(tokens, model, provider, is_input=True):
            call_order.append(f"cost_{tokens}_{model}_{provider}")
            return tokens * 0.00003  # Simple cost calculation
        mock_token_engine.calculate_cost.side_effect = calculate_cost_side_effect
        
        mock_token_engine.calculate_tokens_saved.side_effect = lambda orig, comp: orig - comp
        mock_token_engine.calculate_cost_saved.side_effect = lambda orig, comp: orig - comp
        mock_token_engine.calculate_savings_percentage.side_effect = lambda saved, orig: (saved / orig) * 100 if orig > 0 else 0
        
        mock_validation_engine = AsyncMock()
        def validate_side_effect(original, compressed, adapter, model, api_key):
            call_order.append(f"validate_{original[:10]}_{compressed[:10]}")
            # Return different validation scores based on input
            if original == input_text_1:
                return 0.95
            else:
                return 0.88
        mock_validation_engine.validate.side_effect = validate_side_effect
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create first request
        request_1 = CompressionRequest(
            input_text=input_text_1,
            provider=provider_1,
            model=model_1,
            api_key=api_key_1,
            compression_level=compression_level_1
        )
        
        # Create second request
        request_2 = CompressionRequest(
            input_text=input_text_2,
            provider=provider_2,
            model=model_2,
            api_key=api_key_2,
            compression_level=compression_level_2
        )
        
        # Mock provider adapters
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter_1 = AsyncMock()
            mock_adapter_2 = AsyncMock()
            
            # Track which adapter to return based on call order
            adapter_call_count = 0
            
            def create_side_effect(provider):
                nonlocal adapter_call_count
                call_order.append(f"create_adapter_{provider.value}_{adapter_call_count}")
                # Return different adapters for each call to ensure independence
                if adapter_call_count == 0:
                    adapter_call_count += 1
                    return mock_adapter_1
                else:
                    adapter_call_count += 1
                    return mock_adapter_2
            mock_factory.side_effect = create_side_effect
            
            def compress_1_side_effect(prompt, model, api_key):
                call_order.append(f"compress_1_{model}_{api_key[:5]}")
                return f"compressed_1_{input_text_1[:20]}"
            mock_adapter_1.compress.side_effect = compress_1_side_effect
            
            def compress_2_side_effect(prompt, model, api_key):
                call_order.append(f"compress_2_{model}_{api_key[:5]}")
                return f"compressed_2_{input_text_2[:20]}"
            mock_adapter_2.compress.side_effect = compress_2_side_effect
            
            # Execute first compression
            call_order.clear()
            response_1 = await engine.compress(request_1)
            first_request_calls = call_order.copy()
            
            # Execute second compression
            call_order.clear()
            response_2 = await engine.compress(request_2)
            second_request_calls = call_order.copy()
        
        # Verify that each request was processed independently
        
        # 1. Each request should have its own complete workflow
        assert len(first_request_calls) > 0, "First request should have generated calls"
        assert len(second_request_calls) > 0, "Second request should have generated calls"
        
        # 2. Results should be based on individual request parameters, not previous state
        if input_text_1 == input_text_2:
            # When inputs are the same, compressed text should still be processed independently
            # but may have similar results
            assert "compressed_1_" in response_1.compressed_text or "compressed_2_" in response_1.compressed_text, \
                "First response should be based on first request processing"
            assert "compressed_1_" in response_2.compressed_text or "compressed_2_" in response_2.compressed_text, \
                "Second response should be based on second request processing"
        else:
            # When inputs are different, expect different compressed outputs
            assert response_1.compressed_text.startswith("compressed_1_"), \
                "First response should be based on first request input"
            assert response_2.compressed_text.startswith("compressed_2_"), \
                "Second response should be based on second request input"
        
        # 3. Content types should be detected independently
        if input_text_1 == input_text_2:
            # When inputs are the same, content types should be the same
            assert response_1.content_type == content_type_1, \
                "First response should have content type from first request"
            # Content type might be the same if inputs are identical
        else:
            # When inputs are different, content types should be based on individual detection
            assert response_1.content_type == content_type_1, \
                "First response should have content type from first request"
            assert response_2.content_type == content_type_2, \
                "Second response should have content type from second request"
        
        # 4. Token counts should be based on individual inputs
        # We expect different token counts based on our mock setup
        if input_text_1 == input_text_2:
            # When inputs are the same, we still expect consistent processing
            assert response_1.original_tokens == 100, \
                "First response should have 100 original tokens based on mock"
            assert response_2.original_tokens == 100, \
                "Second response should have 100 original tokens when inputs are same"
        else:
            # When inputs are different, expect different token counts
            assert response_1.original_tokens == 100, \
                "First response should have 100 original tokens based on mock"
            assert response_2.original_tokens == 150, \
                "Second response should have 150 original tokens based on mock"
        
        # 5. Validation scores should be independent
        assert response_1.validation_score == 0.95, \
            "First response should have validation score from first request"
        assert response_2.validation_score == 0.88, \
            "Second response should have validation score from second request"
        
        # 6. Sensitive data should be cleared from both requests
        assert request_1.input_text == "", \
            "First request input_text should be cleared"
        assert request_1.api_key == "", \
            "First request api_key should be cleared"
        assert request_2.input_text == "", \
            "Second request input_text should be cleared"
        assert request_2.api_key == "", \
            "Second request api_key should be cleared"

    @given(
        input_text=valid_input_text,
        api_key=valid_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels,
        content_type=valid_content_types,
    )
    @settings(max_examples=15, deadline=8000)
    @pytest.mark.asyncio
    async def test_same_request_produces_consistent_results(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel,
        content_type: ContentType,
    ):
        """
        Property: The same compression request should produce consistent
        results when processed multiple times (deterministic behavior).
        
        **Validates: Requirements 9.4**
        """
        # Create mock dependencies with deterministic behavior
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = content_type
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = f"Instructions for {content_type.value}"
        
        mock_token_engine = MagicMock()
        # Use deterministic token counts based on input length
        original_tokens = len(input_text.split())
        compressed_tokens = max(1, original_tokens // 2)
        
        def count_tokens_side_effect(text, model_name):
            if text == input_text:
                return original_tokens
            else:
                return compressed_tokens
        mock_token_engine.count_tokens.side_effect = count_tokens_side_effect
        
        mock_token_engine.calculate_cost.side_effect = lambda tokens, model_name, provider_name, is_input=True: tokens * 0.00003
        mock_token_engine.calculate_tokens_saved.return_value = original_tokens - compressed_tokens
        mock_token_engine.calculate_cost_saved.return_value = (original_tokens - compressed_tokens) * 0.00003
        mock_token_engine.calculate_savings_percentage.return_value = ((original_tokens - compressed_tokens) / original_tokens) * 100
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.return_value = 0.92
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create identical requests
        request_1 = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        request_2 = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter with deterministic behavior
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.return_value = f"compressed_{input_text[:20]}"
            mock_factory.return_value = mock_adapter
            
            # Execute first compression
            response_1 = await engine.compress(request_1)
            
            # Execute second compression with identical request
            response_2 = await engine.compress(request_2)
        
        # Verify that identical requests produce identical results
        assert response_1.compressed_text == response_2.compressed_text, \
            "Identical requests should produce identical compressed text"
        assert response_1.original_tokens == response_2.original_tokens, \
            "Identical requests should have same original token count"
        assert response_1.compressed_tokens == response_2.compressed_tokens, \
            "Identical requests should have same compressed token count"
        assert response_1.tokens_saved == response_2.tokens_saved, \
            "Identical requests should have same tokens saved"
        assert response_1.original_cost == response_2.original_cost, \
            "Identical requests should have same original cost"
        assert response_1.compressed_cost == response_2.compressed_cost, \
            "Identical requests should have same compressed cost"
        assert response_1.cost_saved == response_2.cost_saved, \
            "Identical requests should have same cost saved"
        assert response_1.savings_percentage == response_2.savings_percentage, \
            "Identical requests should have same savings percentage"
        assert response_1.content_type == response_2.content_type, \
            "Identical requests should have same content type"
        assert response_1.validation_score == response_2.validation_score, \
            "Identical requests should have same validation score"
        assert response_1.warning == response_2.warning, \
            "Identical requests should have same warning flag"

    @given(
        input_text_1=valid_input_text,
        input_text_2=valid_input_text,
        api_key=valid_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels,
    )
    @settings(max_examples=15, deadline=8000)
    @pytest.mark.asyncio
    async def test_engine_instance_has_no_request_state(
        self,
        input_text_1: str,
        input_text_2: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel,
    ):
        """
        Property: The CompressionEngine instance should not maintain any
        state between requests that affects processing.
        
        **Validates: Requirements 9.4**
        """
        # Ensure different inputs
        if input_text_1 == input_text_2:
            input_text_2 = input_text_2 + "_modified"
        
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.side_effect = [ContentType.PROSE, ContentType.CODE_SNIPPET]
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.side_effect = ["Prose instructions", "Code instructions"]
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.side_effect = [100, 50, 120, 60]  # orig1, comp1, orig2, comp2
        mock_token_engine.calculate_cost.side_effect = [0.003, 0.0015, 0.0036, 0.0018]
        mock_token_engine.calculate_tokens_saved.side_effect = [50, 60]
        mock_token_engine.calculate_cost_saved.side_effect = [0.0015, 0.0018]
        mock_token_engine.calculate_savings_percentage.side_effect = [50.0, 50.0]
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.side_effect = [0.93, 0.89]
        
        # Create single engine instance to test state isolation
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Capture initial engine state
        initial_skill_registry = engine.skill_registry
        initial_token_engine = engine.token_engine
        initial_content_detector = engine.content_detector
        initial_validation_engine = engine.validation_engine
        
        # Create requests
        request_1 = CompressionRequest(
            input_text=input_text_1,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        request_2 = CompressionRequest(
            input_text=input_text_2,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.side_effect = ["compressed_1", "compressed_2"]
            mock_factory.return_value = mock_adapter
            
            # Execute first compression
            response_1 = await engine.compress(request_1)
            
            # Verify engine state hasn't changed
            assert engine.skill_registry is initial_skill_registry, \
                "Engine skill_registry should not change between requests"
            assert engine.token_engine is initial_token_engine, \
                "Engine token_engine should not change between requests"
            assert engine.content_detector is initial_content_detector, \
                "Engine content_detector should not change between requests"
            assert engine.validation_engine is initial_validation_engine, \
                "Engine validation_engine should not change between requests"
            
            # Execute second compression
            response_2 = await engine.compress(request_2)
            
            # Verify engine state still hasn't changed
            assert engine.skill_registry is initial_skill_registry, \
                "Engine skill_registry should remain unchanged after multiple requests"
            assert engine.token_engine is initial_token_engine, \
                "Engine token_engine should remain unchanged after multiple requests"
            assert engine.content_detector is initial_content_detector, \
                "Engine content_detector should remain unchanged after multiple requests"
            assert engine.validation_engine is initial_validation_engine, \
                "Engine validation_engine should remain unchanged after multiple requests"
        
        # Verify responses are different (proving independence)
        assert response_1.compressed_text != response_2.compressed_text, \
            "Different inputs should produce different outputs"
        assert response_1.content_type != response_2.content_type, \
            "Different inputs should be detected as different content types"
        
        # Verify both requests had their sensitive data cleared
        assert request_1.input_text == "", "First request should have cleared input_text"
        assert request_1.api_key == "", "First request should have cleared api_key"
        assert request_2.input_text == "", "Second request should have cleared input_text"
        assert request_2.api_key == "", "Second request should have cleared api_key"

    @given(
        input_text=valid_input_text,
        api_key=valid_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels,
    )
    @settings(max_examples=10, deadline=6000)
    @pytest.mark.asyncio
    async def test_failed_request_does_not_affect_subsequent_requests(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel,
    ):
        """
        Property: A failed compression request should not affect the
        processing of subsequent requests.
        
        **Validates: Requirements 9.4**
        """
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress efficiently"
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.side_effect = [100, 50, 120, 60]
        mock_token_engine.calculate_cost.side_effect = [0.003, 0.0015, 0.0036, 0.0018]
        mock_token_engine.calculate_tokens_saved.side_effect = [50, 60]
        mock_token_engine.calculate_cost_saved.side_effect = [0.0015, 0.0018]
        mock_token_engine.calculate_savings_percentage.side_effect = [50.0, 50.0]
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.return_value = 0.91
        
        # Create engine
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create requests
        failing_request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key="invalid_key",
            compression_level=compression_level
        )
        
        successful_request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            # First call fails, second call succeeds
            mock_adapter.compress.side_effect = [
                Exception("Provider error"),
                "compressed_text"
            ]
            mock_factory.return_value = mock_adapter
            
            # Execute failing request
            with pytest.raises(Exception, match="Provider error"):
                await engine.compress(failing_request)
            
            # Verify failing request had sensitive data cleared
            assert failing_request.input_text == "", \
                "Failed request should still have input_text cleared"
            assert failing_request.api_key == "", \
                "Failed request should still have api_key cleared"
            
            # Reset the mock for the successful request
            mock_adapter.compress.side_effect = None
            mock_adapter.compress.return_value = "compressed_text"
            
            # Execute successful request after failure
            response = await engine.compress(successful_request)
        
        # Verify successful request processed normally despite previous failure
        assert response.compressed_text == "compressed_text", \
            "Successful request should work normally after previous failure"
        assert response.validation_score == 0.91, \
            "Successful request should have correct validation score"
        assert response.content_type == ContentType.PROSE, \
            "Successful request should have correct content type"
        
        # Verify successful request also had sensitive data cleared
        assert successful_request.input_text == "", \
            "Successful request should have input_text cleared"
        assert successful_request.api_key == "", \
            "Successful request should have api_key cleared"