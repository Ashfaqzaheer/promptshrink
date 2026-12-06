"""
Property-Based Test for Empty Input Validation

**Property 44: Empty Input Validation**

For any compression request with empty input_text, the system should reject
the request with an appropriate validation error message.

**Validates: Requirements 25.1**
"""
import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from app.models import (
    CompressionRequest,
    Provider,
    CompressionLevel,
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
valid_models = st.text(min_size=1, alphabet=st.characters(
    whitelist_categories=('Lu', 'Ll', 'Nd'),
    whitelist_characters='-_.'
))

# Strategy for generating valid API keys
valid_api_keys = st.text(min_size=1, alphabet=st.characters(
    whitelist_categories=('Lu', 'Ll', 'Nd'),
    whitelist_characters='-_'
))


class TestEmptyInputValidation:
    """
    Property 44: Empty Input Validation
    
    For any compression request with empty input_text, the system should
    reject the request with an appropriate validation error message.
    """

    @given(
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_empty_input_text_rejected(
        self,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Requests with empty input_text should be rejected.
        
        For any valid combination of provider, model, api_key, and
        compression_level, if input_text is empty, the request should
        be rejected with a validation error indicating that input text
        is required.
        
        **Validates: Requirements 25.1**
        """
        # When input_text is empty
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="",
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for input_text field
        assert any(
            error['loc'] == ('input_text',)
            for error in errors
        ), f"Expected validation error for input_text field, got: {errors}"
        
        # Verify that the error message indicates minimum length requirement
        assert any(
            error['loc'] == ('input_text',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error message, got: {errors}"

    @given(
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_empty_input_text_rejected_with_default_compression_level(
        self,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Requests with empty input_text should be rejected even
        when compression_level is omitted (defaults to BALANCED).
        
        **Validates: Requirements 25.1**
        """
        # When input_text is empty and compression_level uses default
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="",
                provider=provider,
                model=model,
                api_key=api_key
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for input_text field
        assert any(
            error['loc'] == ('input_text',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error for input_text, got: {errors}"

    def test_empty_input_text_rejected_with_minimal_request(self):
        """
        Property: Empty input_text should be rejected with minimal valid
        parameters for other fields.
        
        **Validates: Requirements 25.1**
        """
        # When input_text is empty with minimal valid parameters
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key"
            )
        
        # Then a validation error should be raised for input_text
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('input_text',)
            for error in errors
        ), f"Expected validation error for input_text, got: {errors}"

    @given(
        whitespace_text=st.sampled_from(['', ' ', '  ', '\t', '\n', '\r', ' \t\n\r']),
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_whitespace_only_input_accepted_by_pydantic(
        self,
        whitespace_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Whitespace-only input_text is accepted by Pydantic validation
        (min_length counts whitespace characters).
        
        Note: This test verifies that Pydantic's min_length validator counts
        whitespace characters. Business logic validation for meaningful content
        would happen at a different layer if needed.
        
        **Validates: Requirements 25.1**
        """
        if len(whitespace_text) == 0:
            # Empty string should be rejected
            with pytest.raises(ValidationError):
                CompressionRequest(
                    input_text=whitespace_text,
                    provider=provider,
                    model=model,
                    api_key=api_key
                )
        else:
            # Whitespace-only strings with length > 0 pass Pydantic validation
            request = CompressionRequest(
                input_text=whitespace_text,
                provider=provider,
                model=model,
                api_key=api_key
            )
            assert request.input_text == whitespace_text
