"""
Property-Based Tests for Response Completeness

**Validates: Requirements 1.3, 15.2**
"""
import pytest
from hypothesis import given, strategies as st

from app.models import (
    CompressionResponse,
    ContentType,
)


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

# Strategy for generating non-empty text
non_empty_text = st.text(min_size=1)

# Strategy for generating non-negative integers
non_negative_integers = st.integers(min_value=0, max_value=1_000_000)

# Strategy for generating non-negative floats
non_negative_floats = st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False)

# Strategy for generating validation scores (0.0 to 1.0)
validation_scores = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)

# Strategy for generating savings percentages (0.0 to 100.0)
savings_percentages = st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)

# Strategy for generating boolean values
boolean_values = st.booleans()


class TestResponseCompleteness:
    """
    Property 2: Response Completeness
    
    For any successful compression request, the response must contain all
    required fields: compressed_text, original_tokens, compressed_tokens,
    tokens_saved, original_cost, compressed_cost, cost_saved,
    savings_percentage, content_type, and validation_score.
    """

    @given(
        compressed_text=non_empty_text,
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        tokens_saved=st.integers(),
        original_cost=non_negative_floats,
        compressed_cost=non_negative_floats,
        cost_saved=st.floats(allow_nan=False, allow_infinity=False),
        savings_percentage=savings_percentages,
        content_type=valid_content_types,
        validation_score=validation_scores,
        warning=boolean_values
    )
    def test_response_contains_all_required_fields(
        self,
        compressed_text: str,
        original_tokens: int,
        compressed_tokens: int,
        tokens_saved: int,
        original_cost: float,
        compressed_cost: float,
        cost_saved: float,
        savings_percentage: float,
        content_type: ContentType,
        validation_score: float,
        warning: bool
    ):
        """
        Property: All successful responses must contain all required fields.
        
        **Validates: Requirements 1.3, 15.2**
        """
        # When a CompressionResponse is created with all required fields
        response = CompressionResponse(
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
        
        # Then all fields should be present and accessible
        assert hasattr(response, 'compressed_text')
        assert hasattr(response, 'original_tokens')
        assert hasattr(response, 'compressed_tokens')
        assert hasattr(response, 'tokens_saved')
        assert hasattr(response, 'original_cost')
        assert hasattr(response, 'compressed_cost')
        assert hasattr(response, 'cost_saved')
        assert hasattr(response, 'savings_percentage')
        assert hasattr(response, 'content_type')
        assert hasattr(response, 'validation_score')
        assert hasattr(response, 'warning')
        
        # And all fields should have the correct values
        assert response.compressed_text == compressed_text
        assert response.original_tokens == original_tokens
        assert response.compressed_tokens == compressed_tokens
        assert response.tokens_saved == tokens_saved
        assert response.original_cost == original_cost
        assert response.compressed_cost == compressed_cost
        assert response.cost_saved == cost_saved
        assert response.savings_percentage == savings_percentage
        assert response.content_type == content_type
        assert response.validation_score == validation_score
        assert response.warning == warning

    @given(
        compressed_text=non_empty_text,
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        tokens_saved=st.integers(),
        original_cost=non_negative_floats,
        compressed_cost=non_negative_floats,
        cost_saved=st.floats(allow_nan=False, allow_infinity=False),
        savings_percentage=savings_percentages,
        content_type=valid_content_types,
        validation_score=validation_scores
    )
    def test_response_warning_defaults_to_false(
        self,
        compressed_text: str,
        original_tokens: int,
        compressed_tokens: int,
        tokens_saved: int,
        original_cost: float,
        compressed_cost: float,
        cost_saved: float,
        savings_percentage: float,
        content_type: ContentType,
        validation_score: float
    ):
        """
        Property: When warning field is omitted, it should default to False.
        
        **Validates: Requirements 1.3**
        """
        # When a CompressionResponse is created without the warning field
        response = CompressionResponse(
            compressed_text=compressed_text,
            original_tokens=original_tokens,
            compressed_tokens=compressed_tokens,
            tokens_saved=tokens_saved,
            original_cost=original_cost,
            compressed_cost=compressed_cost,
            cost_saved=cost_saved,
            savings_percentage=savings_percentage,
            content_type=content_type,
            validation_score=validation_score
        )
        
        # Then warning should default to False
        assert response.warning is False

    @given(
        compressed_text=non_empty_text,
        original_tokens=non_negative_integers,
        compressed_tokens=non_negative_integers,
        tokens_saved=st.integers(),
        original_cost=non_negative_floats,
        compressed_cost=non_negative_floats,
        cost_saved=st.floats(allow_nan=False, allow_infinity=False),
        savings_percentage=savings_percentages,
        content_type=valid_content_types,
        validation_score=validation_scores,
        warning=boolean_values
    )
    def test_response_serializes_to_dict(
        self,
        compressed_text: str,
        original_tokens: int,
        compressed_tokens: int,
        tokens_saved: int,
        original_cost: float,
        compressed_cost: float,
        cost_saved: float,
        savings_percentage: float,
        content_type: ContentType,
        validation_score: float,
        warning: bool
    ):
        """
        Property: Response should be serializable to dictionary with all fields.
        
        **Validates: Requirements 15.2**
        """
        # When a CompressionResponse is created
        response = CompressionResponse(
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
        
        # Then it should serialize to a dictionary containing all fields
        response_dict = response.model_dump()
        
        assert 'compressed_text' in response_dict
        assert 'original_tokens' in response_dict
        assert 'compressed_tokens' in response_dict
        assert 'tokens_saved' in response_dict
        assert 'original_cost' in response_dict
        assert 'compressed_cost' in response_dict
        assert 'cost_saved' in response_dict
        assert 'savings_percentage' in response_dict
        assert 'content_type' in response_dict
        assert 'validation_score' in response_dict
        assert 'warning' in response_dict
        
        # And the serialized values should match the original values
        assert response_dict['compressed_text'] == compressed_text
        assert response_dict['original_tokens'] == original_tokens
        assert response_dict['compressed_tokens'] == compressed_tokens
        assert response_dict['tokens_saved'] == tokens_saved
        assert response_dict['original_cost'] == original_cost
        assert response_dict['compressed_cost'] == compressed_cost
        assert response_dict['cost_saved'] == cost_saved
        assert response_dict['savings_percentage'] == savings_percentage
        assert response_dict['content_type'] == content_type.value
        assert response_dict['validation_score'] == validation_score
        assert response_dict['warning'] == warning
