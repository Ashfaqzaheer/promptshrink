"""
Property-Based Test for Invalid Compression Level Validation

**Property 46: Invalid Compression Level Validation**

For any compression request with an invalid compression_level value (not one of
light, balanced, or aggressive), the system should reject the request with an
appropriate validation error message.

**Validates: Requirements 25.3**
"""
import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from app.models import (
    CompressionRequest,
    Provider,
    CompressionLevel,
)


# Strategy for generating invalid compression level strings
# These are strings that are NOT valid CompressionLevel enum values
invalid_compression_levels = st.text(min_size=1, max_size=50).filter(
    lambda x: x not in [CompressionLevel.LIGHT.value, CompressionLevel.BALANCED.value, CompressionLevel.AGGRESSIVE.value]
)

# Strategy for generating valid providers
valid_providers = st.sampled_from([Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL])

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

# Strategy for generating valid input text
valid_input_text = st.text(min_size=1, max_size=1000)


class TestInvalidCompressionLevelValidation:
    """
    Property 46: Invalid Compression Level Validation
    
    For any compression request with an invalid compression_level value, the
    system should reject the request with an appropriate validation error message.
    """

    @given(
        invalid_compression_level=invalid_compression_levels,
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_invalid_compression_level_rejected(
        self,
        invalid_compression_level: str,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Requests with invalid compression_level values should be rejected.
        
        For any string that is not one of the valid compression level values
        (light, balanced, aggressive), the request should be rejected with
        a validation error indicating that the compression level is invalid.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is an invalid value
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=invalid_compression_level  # type: ignore
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for compression_level field
        assert any(
            error['loc'] == ('compression_level',)
            for error in errors
        ), f"Expected validation error for compression_level field, got: {errors}"
        
        # Verify that the error indicates an invalid enum value
        compression_level_errors = [e for e in errors if e['loc'] == ('compression_level',)]
        assert len(compression_level_errors) > 0, "Expected at least one compression_level validation error"
        
        # The error should mention the valid compression level values or indicate it's invalid
        error_msg = str(compression_level_errors[0]['msg']).lower()
        assert any(
            keyword in error_msg
            for keyword in ['light', 'balanced', 'aggressive', 'enum', 'invalid', 'not', 'permitted', 'allowed']
        ), f"Expected enum validation error message mentioning valid compression levels, got: {error_msg}"

    @given(
        invalid_compression_level=st.sampled_from([
            'medium', 'high', 'low', 'extreme', 'minimal', 'maximum',
            'Light', 'LIGHT', 'Balanced', 'BALANCED', 'Aggressive', 'AGGRESSIVE',
            'light-compression', 'balanced-compression', 'aggressive-compression',
            '', ' ', 'null', 'None', '123', 'true', 'false'
        ]),
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_common_invalid_compression_levels_rejected(
        self,
        invalid_compression_level: str,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Common invalid compression level values should be rejected.
        
        Tests specific invalid compression level values that users might commonly
        attempt, including case variations, similar names, and empty strings.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is a common invalid value
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=invalid_compression_level  # type: ignore
            )
        
        # Then a validation error should be raised for compression_level field
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('compression_level',)
            for error in errors
        ), f"Expected validation error for compression_level '{invalid_compression_level}', got: {errors}"

    def test_invalid_compression_level_with_minimal_request(self):
        """
        Property: Invalid compression level should be rejected with minimal valid
        parameters for other fields.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is invalid with minimal valid parameters
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="test input",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level="invalid-level"  # type: ignore
            )
        
        # Then a validation error should be raised for compression_level
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('compression_level',)
            for error in errors
        ), f"Expected validation error for compression_level, got: {errors}"

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_valid_compression_levels_accepted(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Valid compression level values should be accepted.
        
        Verifies that all valid CompressionLevel enum values (light, balanced,
        aggressive) are accepted by the validation.
        
        **Validates: Requirements 25.3**
        """
        # For each valid compression level
        for compression_level in [CompressionLevel.LIGHT, CompressionLevel.BALANCED, CompressionLevel.AGGRESSIVE]:
            # When creating a request with a valid compression level
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Then the request should be created successfully
            assert request.compression_level == compression_level
            assert request.compression_level.value in ['light', 'balanced', 'aggressive']

    def test_compression_level_case_sensitivity(self):
        """
        Property: Compression level validation should be case-sensitive.
        
        Verifies that compression_level values must match the exact case of the
        enum values (lowercase).
        
        **Validates: Requirements 25.3**
        """
        # Test uppercase variations
        for invalid_case in ['LIGHT', 'Light', 'BALANCED', 'Balanced', 'AGGRESSIVE', 'Aggressive']:
            with pytest.raises(ValidationError) as exc_info:
                CompressionRequest(
                    input_text="test",
                    provider=Provider.OPENAI,
                    model="test-model",
                    api_key="test-key",
                    compression_level=invalid_case  # type: ignore
                )
            
            errors = exc_info.value.errors()
            assert any(
                error['loc'] == ('compression_level',)
                for error in errors
            ), f"Expected validation error for case-variant compression_level '{invalid_case}'"

    @given(
        invalid_compression_level=st.one_of(
            st.integers(),
            st.floats(),
            st.booleans(),
            st.none(),
            st.lists(st.text()),
            st.dictionaries(st.text(), st.text())
        ),
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_non_string_compression_level_rejected(
        self,
        invalid_compression_level,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Non-string compression level values should be rejected.
        
        Verifies that compression_level field only accepts string values, rejecting
        integers, floats, booleans, None, lists, and dictionaries.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is a non-string type
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=invalid_compression_level  # type: ignore
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('compression_level',)
            for error in errors
        ), f"Expected validation error for non-string compression_level {type(invalid_compression_level)}, got: {errors}"

    def test_default_compression_level_when_omitted(self):
        """
        Property: When compression_level is omitted, it should default to BALANCED.
        
        Verifies that the compression_level field has a proper default value
        and doesn't require explicit specification.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is omitted
        request = CompressionRequest(
            input_text="test input",
            provider=Provider.OPENAI,
            model="gpt-4",
            api_key="test-key"
            # compression_level omitted
        )
        
        # Then it should default to BALANCED
        assert request.compression_level == CompressionLevel.BALANCED
        assert request.compression_level.value == "balanced"

    @given(
        input_text=valid_input_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_compression_level_order_independence(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: Compression level validation should work regardless of
        parameter order in the request.
        
        **Validates: Requirements 25.3**
        """
        # Test with compression_level specified in different positions
        request1 = CompressionRequest(
            compression_level=CompressionLevel.LIGHT,
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key
        )
        
        request2 = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=CompressionLevel.LIGHT
        )
        
        # Both should be valid and have the same compression level
        assert request1.compression_level == CompressionLevel.LIGHT
        assert request2.compression_level == CompressionLevel.LIGHT
        assert request1.compression_level == request2.compression_level
