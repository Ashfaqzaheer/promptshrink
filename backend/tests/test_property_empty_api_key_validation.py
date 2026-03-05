"""
Property-Based Test for Empty API Key Validation

**Property 47: Empty API Key Validation**

For any compression request with empty api_key, the system should reject
the request with an appropriate validation error message.

**Validates: Requirements 25.4**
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

# Strategy for generating valid input text
valid_input_text = st.text(min_size=1, max_size=1000)


class TestEmptyApiKeyValidation:
    """
    Property 47: Empty API Key Validation
    
    For any compression request with empty api_key, the system should
    reject the request with an appropriate validation error message.
    """

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    def test_empty_api_key_rejected(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Requests with empty api_key should be rejected.
        
        For any valid combination of input_text, provider, model, and
        compression_level, if api_key is empty, the request should
        be rejected with a validation error indicating that API key
        is required.
        
        **Validates: Requirements 25.4**
        """
        # When api_key is empty
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key="",
                compression_level=compression_level
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for api_key field
        assert any(
            error['loc'] == ('api_key',)
            for error in errors
        ), f"Expected validation error for api_key field, got: {errors}"
        
        # Verify that the error message indicates minimum length requirement
        assert any(
            error['loc'] == ('api_key',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error message, got: {errors}"

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models
    )
    def test_empty_api_key_rejected_with_default_compression_level(
        self,
        input_text: str,
        provider: Provider,
        model: str
    ):
        """
        Property: Requests with empty api_key should be rejected even
        when compression_level is omitted (defaults to BALANCED).
        
        **Validates: Requirements 25.4**
        """
        # When api_key is empty and compression_level uses default
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=""
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for api_key field
        assert any(
            error['loc'] == ('api_key',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error for api_key, got: {errors}"

    def test_empty_api_key_rejected_with_minimal_request(self):
        """
        Property: Empty api_key should be rejected with minimal valid
        parameters for other fields.
        
        **Validates: Requirements 25.4**
        """
        # When api_key is empty with minimal valid parameters
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key=""
            )
        
        # Then a validation error should be raised for api_key
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('api_key',)
            for error in errors
        ), f"Expected validation error for api_key, got: {errors}"

    @given(
        whitespace_key=st.sampled_from(['', ' ', '  ', '\t', '\n', '\r', ' \t\n\r']),
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models
    )
    def test_whitespace_only_api_key_accepted_by_pydantic(
        self,
        whitespace_key: str,
        input_text: str,
        provider: Provider,
        model: str
    ):
        """
        Property: Whitespace-only api_key is accepted by Pydantic validation
        (min_length counts whitespace characters).
        
        Note: This test verifies that Pydantic's min_length validator counts
        whitespace characters. Business logic validation for valid API keys
        would happen at the provider adapter layer when the key is actually used.
        
        **Validates: Requirements 25.4**
        """
        if len(whitespace_key) == 0:
            # Empty string should be rejected
            with pytest.raises(ValidationError):
                CompressionRequest(
                    input_text=input_text,
                    provider=provider,
                    model=model,
                    api_key=whitespace_key
                )
        else:
            # Whitespace-only strings with length > 0 pass Pydantic validation
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=whitespace_key
            )
            assert request.api_key == whitespace_key

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    def test_valid_api_key_accepted(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Non-empty api_key values should be accepted.
        
        Verifies that any non-empty string is accepted as a valid API key
        at the Pydantic validation layer. Actual API key validation happens
        when the provider adapter attempts to use it.
        
        **Validates: Requirements 25.4**
        """
        # Generate a valid API key (non-empty string)
        valid_api_key = "sk-test-key-12345"
        
        # When creating a request with a non-empty api_key
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=valid_api_key,
            compression_level=compression_level
        )
        
        # Then the request should be created successfully
        assert request.api_key == valid_api_key
        assert len(request.api_key) > 0

    def test_various_api_key_formats_accepted(self):
        """
        Property: Various API key formats should be accepted at validation layer.
        
        Tests that different API key formats (OpenAI, Anthropic, custom) are
        accepted by Pydantic validation. Format-specific validation happens
        at the provider adapter layer.
        
        **Validates: Requirements 25.4**
        """
        # Test various API key formats
        api_key_formats = [
            "sk-1234567890abcdef",  # OpenAI-style
            "sk-ant-1234567890",     # Anthropic-style
            "custom-key-format",     # Custom format
            "a",                     # Single character
            "x" * 100,               # Long key
            "key-with-special!@#",   # Special characters
        ]
        
        for api_key in api_key_formats:
            # When creating a request with various API key formats
            request = CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key=api_key
            )
            
            # Then the request should be created successfully
            assert request.api_key == api_key

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models
    )
    def test_missing_api_key_field_rejected(
        self,
        input_text: str,
        provider: Provider,
        model: str
    ):
        """
        Property: Requests missing the api_key field entirely should be rejected.
        
        Verifies that api_key is a required field and cannot be omitted.
        
        **Validates: Requirements 25.4**
        """
        # When api_key field is missing entirely
        with pytest.raises(ValidationError) as exc_info:
            # Create request dict without api_key field
            request_dict = {
                "input_text": input_text,
                "provider": provider.value,
                "model": model
            }
            CompressionRequest(**request_dict)
        
        # Then a validation error should be raised for api_key
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('api_key',) and error['type'] == 'missing'
            for error in errors
        ), f"Expected 'missing' validation error for api_key field, got: {errors}"

    def test_none_api_key_rejected(self):
        """
        Property: None value for api_key should be rejected.
        
        **Validates: Requirements 25.4**
        """
        # When api_key is None
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key=None  # type: ignore
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('api_key',)
            for error in errors
        ), f"Expected validation error for None api_key, got: {errors}"

    @given(
        non_string_key=st.one_of(
            st.integers(),
            st.floats(),
            st.booleans(),
            st.lists(st.text()),
            st.dictionaries(st.text(), st.text())
        ),
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models
    )
    def test_non_string_api_key_rejected(
        self,
        non_string_key,
        input_text: str,
        provider: Provider,
        model: str
    ):
        """
        Property: Non-string api_key values should be rejected.
        
        Verifies that api_key field only accepts string values, rejecting
        integers, floats, booleans, lists, and dictionaries.
        
        **Validates: Requirements 25.4**
        """
        # When api_key is a non-string type
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=non_string_key  # type: ignore
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('api_key',)
            for error in errors
        ), f"Expected validation error for non-string api_key {type(non_string_key)}, got: {errors}"
