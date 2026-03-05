"""
Property-Based Tests for JSON Content-Type Header

**Property 35: JSON Content-Type Header**
**Validates: Requirements 15.5**
"""
import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.models import (
    CompressionRequest,
    CompressionResponse,
    Provider,
    CompressionLevel,
    ContentType
)
from app.utils.errors import ProviderError
from main import app


# Strategies for generating test data
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])
valid_compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])
valid_content_types = st.sampled_from([
    ContentType.STACK_TRACE,
    ContentType.LOG_FILE,
    ContentType.CODE_SNIPPET,
    ContentType.CSV_TABULAR,
    ContentType.PROSE,
    ContentType.DIAGRAM,
    ContentType.MIXED
])

# Generate test inputs
test_texts = st.text(min_size=5, max_size=200).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters
)
test_models = st.sampled_from(["gpt-4", "gpt-3.5-turbo", "claude-3-opus", "claude-3-sonnet"])
test_api_keys = st.text(min_size=5, max_size=50).filter(
    lambda x: len(set(x)) > 1  # Ensure multiple unique characters
)

# Generate response data
non_negative_integers = st.integers(min_value=0, max_value=100000)
non_negative_floats = st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False)
validation_scores = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
savings_percentages = st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)

# Error scenarios
error_scenarios = st.sampled_from([
    "invalid_api_key",
    "unsupported_model",
    "provider_unavailable",
    "token_limit_exceeded",
    "timeout",
    "internal_error"
])


class TestJSONContentTypeHeader:
    """
    Property 35: JSON Content-Type Header
    
    For any API response (success or error), the Content-Type header should be
    set to "application/json".
    
    **Validates: Requirements 15.5**
    """

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels,
        compressed_text=test_texts,
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        original_cost=non_negative_floats,
        compressed_cost=non_negative_floats,
        content_type=valid_content_types,
        validation_score=validation_scores,
        savings_percentage=savings_percentages
    )
    @settings(max_examples=30, deadline=None)
    def test_successful_compression_has_json_content_type(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        compressed_text: str,
        original_tokens: int,
        compressed_tokens: int,
        original_cost: float,
        compressed_cost: float,
        content_type: ContentType,
        validation_score: float,
        savings_percentage: float
    ):
        """
        Property: Any successful compression response should have Content-Type
        header set to "application/json".
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given a valid compression request
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Calculate derived values for realistic response
            tokens_saved = original_tokens - compressed_tokens
            cost_saved = original_cost - compressed_cost
            warning = validation_score < 0.85
            
            # Create a mock successful response
            mock_response = CompressionResponse(
                compressed_text=compressed_text,
                original_tokens=original_tokens,
                compressed_tokens=compressed_tokens,
                tokens_saved=tokens_saved,
                original_cost=original_cost,
                compressed_cost=compressed_cost,
                cost_saved=cost_saved,
                savings_percentage=savings_percentage,
                content_type=content_type,
                validation_score=validation_score,
                warning=warning
            )
            
            # Mock the compression engine to return a successful response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, "Content-Type header should be present"
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json', got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels,
        error_scenario=error_scenarios
    )
    @settings(max_examples=30, deadline=None)
    def test_error_responses_have_json_content_type(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel,
        error_scenario: str
    ):
        """
        Property: Any error response should have Content-Type header set to
        "application/json".
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given a compression request that will trigger an error
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Mock the compression engine to simulate different error scenarios
            with patch('app.api.routes.compression_engine') as mock_engine:
                # Configure mock based on error scenario
                if error_scenario == "invalid_api_key":
                    mock_engine.compress.side_effect = ProviderError("Invalid API key for provider")
                elif error_scenario == "unsupported_model":
                    mock_engine.compress.side_effect = ProviderError("Model not supported for provider")
                elif error_scenario == "provider_unavailable":
                    mock_engine.compress.side_effect = ProviderError("Provider service unavailable")
                elif error_scenario == "token_limit_exceeded":
                    mock_engine.compress.side_effect = ProviderError("Input exceeds maximum token limit")
                elif error_scenario == "timeout":
                    mock_engine.compress.side_effect = TimeoutError("Request timeout")
                elif error_scenario == "internal_error":
                    mock_engine.compress.side_effect = Exception("Unexpected internal error")
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, (
                    f"Content-Type header should be present for error scenario: {error_scenario}"
                )
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json' for error scenario '{error_scenario}', "
                    f"got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_validation_error_has_json_content_type(self):
        """
        Property: Validation errors (400/422) should have Content-Type header
        set to "application/json".
        
        **Validates: Requirements 15.5**
        """
        # Create an invalid request (empty input_text to trigger validation error)
        invalid_request_data = {
            "input_text": "",  # This should trigger validation error
            "provider": Provider.OPENAI.value,
            "model": "gpt-4",
            "api_key": "test-api-key",
            "compression_level": CompressionLevel.BALANCED.value
        }
        
        # When making a request with invalid data
        client = TestClient(app)
        response = client.post("/compress", json=invalid_request_data)
        
        # Then the response should have Content-Type: application/json
        content_type_header = response.headers.get("content-type")
        assert content_type_header is not None, "Content-Type header should be present for validation error"
        assert "application/json" in content_type_header, (
            f"Expected Content-Type to contain 'application/json' for validation error, "
            f"got '{content_type_header}'"
        )

    def test_health_endpoint_has_json_content_type(self):
        """
        Property: The health endpoint should have Content-Type header set to
        "application/json".
        
        **Validates: Requirements 15.5**
        """
        # When making a request to the health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have Content-Type: application/json
        content_type_header = response.headers.get("content-type")
        assert content_type_header is not None, "Content-Type header should be present for health endpoint"
        assert "application/json" in content_type_header, (
            f"Expected Content-Type to contain 'application/json' for health endpoint, "
            f"got '{content_type_header}'"
        )

    @given(
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        validation_score=validation_scores
    )
    @settings(max_examples=20, deadline=None)
    def test_json_content_type_independent_of_response_content(
        self,
        original_tokens: int,
        compressed_tokens: int,
        validation_score: float
    ):
        """
        Property: The Content-Type header should be "application/json" regardless
        of the specific content of the response.
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given any valid compression request
            request = CompressionRequest(
                input_text="Test input text for compression",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-api-key-12345",
                compression_level=CompressionLevel.BALANCED
            )
            
            # Calculate derived values
            tokens_saved = original_tokens - compressed_tokens
            original_cost = (original_tokens / 1000) * 0.03
            compressed_cost = (compressed_tokens / 1000) * 0.03
            cost_saved = original_cost - compressed_cost
            
            # Ensure savings percentage is valid (0-100%)
            if original_tokens > 0:
                savings_percentage = max(0.0, min(100.0, (tokens_saved / original_tokens) * 100))
            else:
                savings_percentage = 0.0
            
            warning = validation_score < 0.85
            
            # Create a mock response with varying content
            mock_response = CompressionResponse(
                compressed_text="Compressed output text",
                original_tokens=original_tokens,
                compressed_tokens=compressed_tokens,
                tokens_saved=tokens_saved,
                original_cost=original_cost,
                compressed_cost=compressed_cost,
                cost_saved=cost_saved,
                savings_percentage=savings_percentage,
                content_type=ContentType.PROSE,
                validation_score=validation_score,
                warning=warning
            )
            
            # Mock the compression engine to return the response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should always have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, (
                    f"Content-Type header should be present regardless of response content. "
                    f"Response: original_tokens={original_tokens}, compressed_tokens={compressed_tokens}, "
                    f"validation_score={validation_score}"
                )
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json' regardless of response content, "
                    f"got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_json_content_type_with_warning_flag(self):
        """
        Property: Even when the warning flag is set, the Content-Type header
        should be "application/json".
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given a compression request
            request = CompressionRequest(
                input_text="Test input text for compression",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-api-key-12345",
                compression_level=CompressionLevel.BALANCED
            )
            
            # Create a mock response with low validation score (warning = True)
            mock_response = CompressionResponse(
                compressed_text="Compressed output text",
                original_tokens=1000,
                compressed_tokens=500,
                tokens_saved=500,
                original_cost=0.03,
                compressed_cost=0.015,
                cost_saved=0.015,
                savings_percentage=50.0,
                content_type=ContentType.PROSE,
                validation_score=0.75,  # Below 0.85 threshold
                warning=True  # Warning flag set
            )
            
            # Mock the compression engine to return the response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, (
                    "Content-Type header should be present even with warning flag"
                )
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json' even with warning flag, "
                    f"got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_json_content_type_with_zero_savings(self):
        """
        Property: Even when compression results in zero token savings, the
        Content-Type header should be "application/json".
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given a compression request
            request = CompressionRequest(
                input_text="Test input text for compression",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-api-key-12345",
                compression_level=CompressionLevel.LIGHT
            )
            
            # Create a mock response with zero savings
            mock_response = CompressionResponse(
                compressed_text="Test input text for compression",  # Same as input
                original_tokens=100,
                compressed_tokens=100,  # No compression achieved
                tokens_saved=0,
                original_cost=0.003,
                compressed_cost=0.003,
                cost_saved=0.0,
                savings_percentage=0.0,
                content_type=ContentType.PROSE,
                validation_score=1.0,  # Perfect preservation
                warning=False
            )
            
            # Mock the compression engine to return the response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, (
                    "Content-Type header should be present even with zero savings"
                )
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json' even with zero savings, "
                    f"got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    @given(
        provider=valid_providers,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_json_content_type_for_all_providers(
        self,
        provider: Provider,
        compression_level: CompressionLevel
    ):
        """
        Property: The Content-Type header should be "application/json" for all
        supported providers.
        
        **Validates: Requirements 15.5**
        """
        async def test_impl():
            # Given a compression request for any provider
            request = CompressionRequest(
                input_text="Test input text for compression",
                provider=provider,
                model="test-model",
                api_key="test-api-key-12345",
                compression_level=compression_level
            )
            
            # Create a mock successful response
            mock_response = CompressionResponse(
                compressed_text="Compressed text",
                original_tokens=100,
                compressed_tokens=50,
                tokens_saved=50,
                original_cost=0.003,
                compressed_cost=0.0015,
                cost_saved=0.0015,
                savings_percentage=50.0,
                content_type=ContentType.PROSE,
                validation_score=0.95,
                warning=False
            )
            
            # Mock the compression engine to return the response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should have Content-Type: application/json
                content_type_header = response.headers.get("content-type")
                assert content_type_header is not None, (
                    f"Content-Type header should be present for provider: {provider.value}"
                )
                assert "application/json" in content_type_header, (
                    f"Expected Content-Type to contain 'application/json' for provider '{provider.value}', "
                    f"got '{content_type_header}'"
                )
        
        # Run the async test
        asyncio.run(test_impl())
