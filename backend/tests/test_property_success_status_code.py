"""
Property-Based Tests for Success Status Code

**Property 33: Success Status Code**
**Validates: Requirements 15.1**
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


class TestSuccessStatusCode:
    """
    Property 33: Success Status Code
    
    For any successful compression operation, the HTTP response status code should be 200.
    
    **Validates: Requirements 15.1**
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
    def test_successful_compression_returns_200(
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
        Property: Any successful compression operation should return HTTP status code 200.
        
        **Validates: Requirements 15.1**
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
                
                # Then the response should have status code 200
                assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
                
                # And the response should be valid JSON
                response_data = response.json()
                assert isinstance(response_data, dict), "Response should be a JSON object"
                
                # And the response should contain the expected data
                assert response_data["compressed_text"] == compressed_text
                assert response_data["original_tokens"] == original_tokens
                assert response_data["compressed_tokens"] == compressed_tokens
                assert response_data["content_type"] == content_type.value
                assert response_data["validation_score"] == validation_score
                
                # And the response should have the correct Content-Type header
                assert response.headers.get("content-type") == "application/json"
        
        # Run the async test
        asyncio.run(test_impl())

    @given(
        input_text=test_texts,
        provider=valid_providers,
        model=test_models,
        api_key=test_api_keys,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=15, deadline=None)
    def test_health_endpoint_returns_200(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: The health endpoint should always return HTTP status code 200
        when functioning correctly.
        
        **Validates: Requirements 15.1**
        """
        # When making a request to the health endpoint
        client = TestClient(app)
        response = client.get("/health")
        
        # Then the response should have status code 200
        assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
        
        # And the response should be valid JSON
        response_data = response.json()
        assert isinstance(response_data, dict), "Response should be a JSON object"
        
        # And the response should contain the expected health status
        assert "status" in response_data, "Response should contain 'status' field"
        assert response_data["status"] == "healthy", "Health status should be 'healthy'"
        
        # And the response should have the correct Content-Type header
        assert response.headers.get("content-type") == "application/json"

    @given(
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        original_cost=non_negative_floats,
        compressed_cost=non_negative_floats,
        content_type=valid_content_types,
        validation_score=validation_scores
    )
    @settings(max_examples=20, deadline=None)
    def test_success_status_independent_of_response_content(
        self,
        original_tokens: int,
        compressed_tokens: int,
        original_cost: float,
        compressed_cost: float,
        content_type: ContentType,
        validation_score: float
    ):
        """
        Property: The success status code (200) should be returned regardless
        of the specific content of the successful response.
        
        **Validates: Requirements 15.1**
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
                content_type=content_type,
                validation_score=validation_score,
                warning=warning
            )
            
            # Mock the compression engine to return the response
            with patch('app.api.routes.compression_engine') as mock_engine:
                mock_engine.compress = AsyncMock(return_value=mock_response)
                
                # When making a request to the API
                client = TestClient(app)
                response = client.post("/compress", json=request.model_dump())
                
                # Then the response should always have status code 200 for success
                assert response.status_code == 200, (
                    f"Expected status code 200 regardless of response content, got {response.status_code}. "
                    f"Response content: original_tokens={original_tokens}, "
                    f"compressed_tokens={compressed_tokens}, validation_score={validation_score}, "
                    f"content_type={content_type.value}"
                )
                
                # And the response should be valid JSON
                response_data = response.json()
                assert isinstance(response_data, dict), "Response should be a JSON object"
                
                # And the response should have the correct Content-Type header
                assert response.headers.get("content-type") == "application/json"
        
        # Run the async test
        asyncio.run(test_impl())

    def test_success_status_code_with_warning_flag(self):
        """
        Property: Even when the warning flag is set (validation_score < 0.85),
        a successful compression should still return status code 200.
        
        **Validates: Requirements 15.1**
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
                
                # Then the response should still have status code 200
                assert response.status_code == 200, (
                    f"Expected status code 200 even with warning flag, got {response.status_code}"
                )
                
                # And the response should contain the warning flag
                response_data = response.json()
                assert response_data["warning"] is True, "Warning flag should be set in response"
                assert response_data["validation_score"] == 0.75, "Validation score should be preserved"
                
                # And the response should have the correct Content-Type header
                assert response.headers.get("content-type") == "application/json"
        
        # Run the async test
        asyncio.run(test_impl())

    def test_success_status_code_with_zero_savings(self):
        """
        Property: Even when compression results in zero token savings,
        a successful operation should still return status code 200.
        
        **Validates: Requirements 15.1**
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
                
                # Then the response should still have status code 200
                assert response.status_code == 200, (
                    f"Expected status code 200 even with zero savings, got {response.status_code}"
                )
                
                # And the response should contain the zero savings data
                response_data = response.json()
                assert response_data["tokens_saved"] == 0, "Tokens saved should be zero"
                assert response_data["cost_saved"] == 0.0, "Cost saved should be zero"
                assert response_data["savings_percentage"] == 0.0, "Savings percentage should be zero"
                
                # And the response should have the correct Content-Type header
                assert response.headers.get("content-type") == "application/json"
        
        # Run the async test
        asyncio.run(test_impl())