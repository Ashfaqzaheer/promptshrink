"""
Property-Based Test for Invalid Provider Validation

**Property 45: Invalid Provider Validation**

For any compression request with an invalid provider value (not one of openai,
anthropic, or local), the system should reject the request with an appropriate
validation error message.

**Validates: Requirements 25.2**
"""
import pytest
from hypothesis import given, strategies as st
from pydantic import ValidationError

from app.models import (
    CompressionRequest,
    Provider,
    CompressionLevel,
)


# Strategy for generating invalid provider strings
# These are strings that are NOT valid Provider enum values
invalid_providers = st.text(min_size=1, max_size=50).filter(
    lambda x: x not in [Provider.OPENAI.value, Provider.ANTHROPIC.value, Provider.LOCAL.value]
)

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

# Strategy for generating valid input text
valid_input_text = st.text(min_size=1, max_size=1000)


class TestInvalidProviderValidation:
    """
    Property 45: Invalid Provider Validation
    
    For any compression request with an invalid provider value, the system
    should reject the request with an appropriate validation error message.
    """

    @given(
        invalid_provider=invalid_providers,
        input_text=valid_input_text,
        model=valid_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_invalid_provider_rejected(
        self,
        invalid_provider: str,
        input_text: str,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Requests with invalid provider values should be rejected.
        
        For any string that is not one of the valid provider values
        (openai, anthropic, local), the request should be rejected with
        a validation error indicating that the provider is invalid.
        
        **Validates: Requirements 25.2**
        """
        # When provider is an invalid value
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=invalid_provider,  # type: ignore
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        
        # Verify that the error is for provider field
        assert any(
            error['loc'] == ('provider',)
            for error in errors
        ), f"Expected validation error for provider field, got: {errors}"
        
        # Verify that the error indicates an invalid enum value
        provider_errors = [e for e in errors if e['loc'] == ('provider',)]
        assert len(provider_errors) > 0, "Expected at least one provider validation error"
        
        # The error should mention the valid provider values or indicate it's invalid
        error_msg = str(provider_errors[0]['msg']).lower()
        assert any(
            keyword in error_msg
            for keyword in ['openai', 'anthropic', 'local', 'enum', 'invalid', 'not', 'permitted', 'allowed']
        ), f"Expected enum validation error message mentioning valid providers, got: {error_msg}"

    @given(
        invalid_provider=st.sampled_from([
            'gpt4', 'claude', 'ollama', 'gemini', 'llama',
            'OpenAI', 'OPENAI', 'Anthropic', 'ANTHROPIC', 'Local', 'LOCAL',
            'open_ai', 'open-ai', 'anthropic-ai', 'local-llm',
            '', ' ', 'null', 'None', '123', 'true', 'false'
        ]),
        input_text=valid_input_text,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_common_invalid_providers_rejected(
        self,
        invalid_provider: str,
        input_text: str,
        model: str,
        api_key: str
    ):
        """
        Property: Common invalid provider values should be rejected.
        
        Tests specific invalid provider values that users might commonly
        attempt, including case variations, similar names, and empty strings.
        
        **Validates: Requirements 25.2**
        """
        # When provider is a common invalid value
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=invalid_provider,  # type: ignore
                model=model,
                api_key=api_key
            )
        
        # Then a validation error should be raised for provider field
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('provider',)
            for error in errors
        ), f"Expected validation error for provider '{invalid_provider}', got: {errors}"

    def test_invalid_provider_with_minimal_request(self):
        """
        Property: Invalid provider should be rejected with minimal valid
        parameters for other fields.
        
        **Validates: Requirements 25.2**
        """
        # When provider is invalid with minimal valid parameters
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text="test input",
                provider="invalid-provider",  # type: ignore
                model="gpt-4",
                api_key="test-key"
            )
        
        # Then a validation error should be raised for provider
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('provider',)
            for error in errors
        ), f"Expected validation error for provider, got: {errors}"

    @given(
        input_text=valid_input_text,
        model=valid_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_valid_providers_accepted(
        self,
        input_text: str,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Valid provider values should be accepted.
        
        Verifies that all valid Provider enum values (openai, anthropic, local)
        are accepted by the validation.
        
        **Validates: Requirements 25.2**
        """
        # For each valid provider
        for provider in [Provider.OPENAI, Provider.ANTHROPIC, Provider.LOCAL]:
            # When creating a request with a valid provider
            request = CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=compression_level
            )
            
            # Then the request should be created successfully
            assert request.provider == provider
            assert request.provider.value in ['openai', 'anthropic', 'local']

    def test_provider_case_sensitivity(self):
        """
        Property: Provider validation should be case-sensitive.
        
        Verifies that provider values must match the exact case of the
        enum values (lowercase).
        
        **Validates: Requirements 25.2**
        """
        # Test uppercase variations
        for invalid_case in ['OPENAI', 'OpenAI', 'ANTHROPIC', 'Anthropic', 'LOCAL', 'Local']:
            with pytest.raises(ValidationError) as exc_info:
                CompressionRequest(
                    input_text="test",
                    provider=invalid_case,  # type: ignore
                    model="test-model",
                    api_key="test-key"
                )
            
            errors = exc_info.value.errors()
            assert any(
                error['loc'] == ('provider',)
                for error in errors
            ), f"Expected validation error for case-variant provider '{invalid_case}'"

    @given(
        invalid_provider=st.one_of(
            st.integers(),
            st.floats(),
            st.booleans(),
            st.none(),
            st.lists(st.text()),
            st.dictionaries(st.text(), st.text())
        ),
        input_text=valid_input_text,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_non_string_provider_rejected(
        self,
        invalid_provider,
        input_text: str,
        model: str,
        api_key: str
    ):
        """
        Property: Non-string provider values should be rejected.
        
        Verifies that provider field only accepts string values, rejecting
        integers, floats, booleans, None, lists, and dictionaries.
        
        **Validates: Requirements 25.2**
        """
        # When provider is a non-string type
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=invalid_provider,  # type: ignore
                model=model,
                api_key=api_key
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('provider',)
            for error in errors
        ), f"Expected validation error for non-string provider {type(invalid_provider)}, got: {errors}"
