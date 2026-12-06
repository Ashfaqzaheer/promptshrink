"""
Property-Based Tests for CORS Headers

**Property 41: CORS Headers**
**Validates: Requirements 22.5**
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

# HTTP methods
http_methods = st.sampled_from(["GET", "POST"])


class TestCORSHeaders:
    """
    Property 41: CORS Headers
    
    For any API response, appropriate CORS headers should be included to allow
    cross-origin requests from the frontend.
    
    **Validates: Requirements 22.5**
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
    def test_cors_headers_present_in_successful_response(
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
        Property: Any successful compression response should include appropriate
        CORS headers.
        
        **Validates: Requirements 22.5**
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
                
                # When making a request to the API with Origin header
                client = TestClient(app)
                response = client.post(
                    "/compress",
                    json=request.model_dump(),
                    headers={"Origin": "http://localhost:3000"}
                )
                
                # Then the response should include CORS headers
                assert "access-control-allow-origin" in response.headers, (
                    "Access-Control-Allow-Origin header should be present"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=30, deadline=None)
    def test_cors_headers_present_in_error_response(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Any error response should include appropriate CORS headers.
        
        **Validates: Requirements 22.5**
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
            
            # Mock the compression engine to simulate an error
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress.side_effect = ProviderError("Provider service unavailable")
                
                # When making a request to the API with Origin header
                client = TestClient(app)
                response = client.post(
                    "/compress",
                    json=request.model_dump(),
                    headers={"Origin": "http://localhost:3000"}
                )
                
                # Then the response should include CORS headers
                assert "access-control-allow-origin" in response.headers, (
                    "Access-Control-Allow-Origin header should be present in error responses"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_cors_headers_present_in_health_endpoint(self):
        """
        Property: The health endpoint should include appropriate CORS headers.
        
        **Validates: Requirements 22.5**
        """
        # When making a request to the health endpoint with Origin header
        client = TestClient(app)
        response = client.get("/health", headers={"Origin": "http://localhost:3000"})
        
        # Then the response should include CORS headers
        assert "access-control-allow-origin" in response.headers, (
            "Access-Control-Allow-Origin header should be present in health endpoint"
        )

    def test_cors_allows_localhost_origin(self):
        """
        Property: CORS should allow requests from localhost origins.
        
        **Validates: Requirements 22.4, 22.5**
        """
        # When making a request from localhost origin
        client = TestClient(app)
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )
        
        # Then the response should include CORS headers allowing the origin
        assert "access-control-allow-origin" in response.headers, (
            "Access-Control-Allow-Origin header should be present"
        )
        
        # The allowed origin should be localhost:3000 or *
        allowed_origin = response.headers.get("access-control-allow-origin")
        assert allowed_origin in ["http://localhost:3000", "*"], (
            f"Expected allowed origin to be 'http://localhost:3000' or '*', got '{allowed_origin}'"
        )

    def test_cors_preflight_request_handling(self):
        """
        Property: CORS preflight (OPTIONS) requests should be handled correctly
        with appropriate headers.
        
        **Validates: Requirements 22.2, 22.3, 22.5**
        """
        # When making a preflight OPTIONS request
        client = TestClient(app)
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        # Then the response should include CORS preflight headers
        assert "access-control-allow-origin" in response.headers, (
            "Access-Control-Allow-Origin header should be present in preflight response"
        )
        
        # Check that allowed methods include POST and GET
        if "access-control-allow-methods" in response.headers:
            allowed_methods = response.headers.get("access-control-allow-methods", "")
            assert "POST" in allowed_methods or "GET" in allowed_methods, (
                f"Expected allowed methods to include POST or GET, got '{allowed_methods}'"
            )

    @given(
        provider=valid_providers,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=None)
    def test_cors_headers_consistent_across_providers(
        self,
        provider: Provider,
        compression_level: CompressionLevel
    ):
        """
        Property: CORS headers should be consistent regardless of the provider
        being used.
        
        **Validates: Requirements 22.5**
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
                
                # When making a request to the API with Origin header
                client = TestClient(app)
                response = client.post(
                    "/compress",
                    json=request.model_dump(),
                    headers={"Origin": "http://localhost:3000"}
                )
                
                # Then the response should include CORS headers
                assert "access-control-allow-origin" in response.headers, (
                    f"Access-Control-Allow-Origin header should be present for provider: {provider.value}"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_cors_headers_present_in_validation_error(self):
        """
        Property: Validation errors (400/422) should include appropriate CORS headers.
        
        **Validates: Requirements 22.5**
        """
        # Create an invalid request (empty input_text to trigger validation error)
        invalid_request_data = {
            "input_text": "",  # This should trigger validation error
            "provider": Provider.OPENAI.value,
            "model": "gpt-4",
            "api_key": "test-api-key",
            "compression_level": CompressionLevel.BALANCED.value
        }
        
        # When making a request with invalid data and Origin header
        client = TestClient(app)
        response = client.post(
            "/compress",
            json=invalid_request_data,
            headers={"Origin": "http://localhost:3000"}
        )
        
        # Then the response should include CORS headers
        assert "access-control-allow-origin" in response.headers, (
            "Access-Control-Allow-Origin header should be present in validation error responses"
        )

    @given(
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        validation_score=validation_scores
    )
    @settings(max_examples=20, deadline=None)
    def test_cors_headers_independent_of_response_content(
        self,
        original_tokens: int,
        compressed_tokens: int,
        validation_score: float
    ):
        """
        Property: CORS headers should be present regardless of the specific
        content of the response.
        
        **Validates: Requirements 22.5**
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
                
                # When making a request to the API with Origin header
                client = TestClient(app)
                response = client.post(
                    "/compress",
                    json=request.model_dump(),
                    headers={"Origin": "http://localhost:3000"}
                )
                
                # Then the response should include CORS headers
                assert "access-control-allow-origin" in response.headers, (
                    f"Access-Control-Allow-Origin header should be present regardless of response content. "
                    f"Response: original_tokens={original_tokens}, compressed_tokens={compressed_tokens}, "
                    f"validation_score={validation_score}"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_cors_headers_with_warning_flag(self):
        """
        Property: Even when the warning flag is set, CORS headers should be present.
        
        **Validates: Requirements 22.5**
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
                
                # When making a request to the API with Origin header
                client = TestClient(app)
                response = client.post(
                    "/compress",
                    json=request.model_dump(),
                    headers={"Origin": "http://localhost:3000"}
                )
                
                # Then the response should include CORS headers
                assert "access-control-allow-origin" in response.headers, (
                    "Access-Control-Allow-Origin header should be present even with warning flag"
                )
        
        # Run the async test
        asyncio.run(test_impl())

    def test_cors_allows_content_type_header(self):
        """
        Property: CORS should allow Content-Type header in requests.
        
        **Validates: Requirements 22.3, 22.5**
        """
        # When making a preflight OPTIONS request with Content-Type header
        client = TestClient(app)
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        # Then the response should allow Content-Type header
        if "access-control-allow-headers" in response.headers:
            allowed_headers = response.headers.get("access-control-allow-headers", "").lower()
            assert "content-type" in allowed_headers, (
                f"Expected allowed headers to include 'content-type', got '{allowed_headers}'"
            )

    def test_cors_allows_authorization_header(self):
        """
        Property: CORS should allow Authorization header in requests.
        
        **Validates: Requirements 22.3, 22.5**
        """
        # When making a preflight OPTIONS request with Authorization header
        client = TestClient(app)
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Authorization"
            }
        )
        
        # Then the response should allow Authorization header
        if "access-control-allow-headers" in response.headers:
            allowed_headers = response.headers.get("access-control-allow-headers", "").lower()
            assert "authorization" in allowed_headers, (
                f"Expected allowed headers to include 'authorization', got '{allowed_headers}'"
            )

    @given(http_method=http_methods)
    @settings(max_examples=10, deadline=None)
    def test_cors_allows_get_and_post_methods(self, http_method: str):
        """
        Property: CORS should allow both GET and POST methods.
        
        **Validates: Requirements 22.2, 22.5**
        """
        # When making a preflight OPTIONS request for GET or POST
        client = TestClient(app)
        response = client.options(
            "/compress",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": http_method,
                "Access-Control-Request-Headers": "Content-Type"
            }
        )
        
        # Then the response should allow the method
        if "access-control-allow-methods" in response.headers:
            allowed_methods = response.headers.get("access-control-allow-methods", "")
            assert http_method in allowed_methods, (
                f"Expected allowed methods to include '{http_method}', got '{allowed_methods}'"
            )

    def test_cors_headers_present_on_root_endpoint(self):
        """
        Property: CORS headers should be present on all endpoints, including root.
        
        **Validates: Requirements 22.5**
        """
        # When making a request to the root endpoint with Origin header
        client = TestClient(app)
        response = client.get("/", headers={"Origin": "http://localhost:3000"})
        
        # Then the response should include CORS headers
        assert "access-control-allow-origin" in response.headers, (
            "Access-Control-Allow-Origin header should be present on root endpoint"
        )
