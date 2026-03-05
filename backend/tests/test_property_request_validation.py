"""
Property-Based Tests for Request Validation

**Validates: Requirements 1.2, 25.1, 25.2, 25.3, 25.4**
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

# Strategy for generating invalid provider strings
invalid_providers = st.text(min_size=1).filter(
    lambda x: x not in ["openai", "anthropic", "local"]
)

# Strategy for generating valid compression levels
valid_compression_levels = st.sampled_from([
    CompressionLevel.LIGHT,
    CompressionLevel.BALANCED,
    CompressionLevel.AGGRESSIVE
])

# Strategy for generating invalid compression level strings
invalid_compression_levels = st.text(min_size=1).filter(
    lambda x: x not in ["light", "balanced", "aggressive"]
)

# Strategy for generating non-empty text
non_empty_text = st.text(min_size=1)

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


class TestRequestParameterValidation:
    """
    Property 1: Request Parameter Validation
    
    For any compression request, if it contains all required fields
    (input_text, provider, model, api_key, compression_level), then it
    should be accepted; if any required field is missing, it should be
    rejected with an appropriate error message.
    """

    @given(
        input_text=non_empty_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_valid_request_accepted(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Valid requests with all required fields should be accepted.
        
        **Validates: Requirements 1.2**
        """
        # When all required fields are provided with valid values
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Then the request should be successfully created
        assert request.input_text == input_text
        assert request.provider == provider
        assert request.model == model
        assert request.api_key == api_key
        assert request.compression_level == compression_level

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
        assert any(
            error['loc'] == ('input_text',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error for input_text, got: {errors}"

    @given(
        input_text=non_empty_text,
        invalid_provider=invalid_providers,
        model=valid_models,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_invalid_provider_rejected(
        self,
        input_text: str,
        invalid_provider: str,
        model: str,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Requests with invalid provider should be rejected.
        
        **Validates: Requirements 25.2**
        """
        # When provider is not one of openai, anthropic, or local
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
        assert any(
            error['loc'] == ('provider',)
            for error in errors
        ), f"Expected validation error for provider, got: {errors}"

    @given(
        input_text=non_empty_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys,
        invalid_level=invalid_compression_levels
    )
    def test_invalid_compression_level_rejected(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str,
        invalid_level: str
    ):
        """
        Property: Requests with invalid compression_level should be rejected.
        
        **Validates: Requirements 25.3**
        """
        # When compression_level is not one of light, balanced, or aggressive
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model=model,
                api_key=api_key,
                compression_level=invalid_level  # type: ignore
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('compression_level',)
            for error in errors
        ), f"Expected validation error for compression_level, got: {errors}"

    @given(
        input_text=non_empty_text,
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
        assert any(
            error['loc'] == ('api_key',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error for api_key, got: {errors}"

    @given(
        input_text=non_empty_text,
        provider=valid_providers,
        api_key=valid_api_keys,
        compression_level=valid_compression_levels
    )
    def test_empty_model_rejected(
        self,
        input_text: str,
        provider: Provider,
        api_key: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Requests with empty model should be rejected.
        
        **Validates: Requirements 1.2**
        """
        # When model is empty
        with pytest.raises(ValidationError) as exc_info:
            CompressionRequest(
                input_text=input_text,
                provider=provider,
                model="",
                api_key=api_key,
                compression_level=compression_level
            )
        
        # Then a validation error should be raised
        errors = exc_info.value.errors()
        assert any(
            error['loc'] == ('model',) and 
            'at least 1 character' in str(error['msg']).lower()
            for error in errors
        ), f"Expected min_length validation error for model, got: {errors}"

    @given(
        input_text=non_empty_text,
        provider=valid_providers,
        model=valid_models,
        api_key=valid_api_keys
    )
    def test_default_compression_level(
        self,
        input_text: str,
        provider: Provider,
        model: str,
        api_key: str
    ):
        """
        Property: When compression_level is omitted, it should default to BALANCED.
        
        **Validates: Requirements 1.2**
        """
        # When compression_level is not provided
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key
        )
        
        # Then it should default to BALANCED
        assert request.compression_level == CompressionLevel.BALANCED
