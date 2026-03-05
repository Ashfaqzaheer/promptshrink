"""
Property-Based Tests for Data Privacy

**Property 3: Data Privacy - No Persistence**

For any compression request, after processing completes, no files or database
entries should contain the input_text or api_key values.

**Validates: Requirements 1.4, 9.1, 9.2**
"""
import os
import glob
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


# Strategy for generating sensitive input text
sensitive_input_text = st.text(
    min_size=10,
    max_size=200,
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd', 'P'),
        whitelist_characters=' \n\t'
    )
)

# Strategy for generating sensitive API keys
sensitive_api_keys = st.text(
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


class TestDataPrivacyNoPersistence:
    """
    Property 3: Data Privacy - No Persistence
    
    For any compression request, after processing completes, no files or
    database entries should contain the input_text or api_key values.
    """

    @given(
        input_text=sensitive_input_text,
        api_key=sensitive_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=5000)
    @pytest.mark.asyncio
    async def test_no_sensitive_data_in_files_after_compression(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: After compression completes, no files should contain
        input_text or api_key values.
        
        **Validates: Requirements 1.4, 9.1, 9.2**
        """
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress text efficiently."
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.side_effect = [100, 50]
        mock_token_engine.calculate_cost.side_effect = [0.003, 0.0015]
        mock_token_engine.calculate_tokens_saved.return_value = 50
        mock_token_engine.calculate_cost_saved.return_value = 0.0015
        mock_token_engine.calculate_savings_percentage.return_value = 50.0
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.return_value = 0.95
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request with sensitive data
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Get list of files before compression
        backend_dir = os.path.join(os.path.dirname(__file__), '..')
        files_before = set(glob.glob(os.path.join(backend_dir, '**', '*'), recursive=True))
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.return_value = "Compressed output"
            mock_factory.return_value = mock_adapter
            
            # Execute compression
            response = await engine.compress(request)
        
        # Get list of files after compression
        files_after = set(glob.glob(os.path.join(backend_dir, '**', '*'), recursive=True))
        
        # Check that no new files were created
        new_files = files_after - files_before
        assert len(new_files) == 0, f"New files created during compression: {new_files}"
        
        # Check that no existing files contain sensitive data
        # We'll check common locations where data might be persisted
        check_paths = [
            os.path.join(backend_dir, '*.log'),
            os.path.join(backend_dir, '*.db'),
            os.path.join(backend_dir, '*.sqlite'),
            os.path.join(backend_dir, '*.json'),
            os.path.join(backend_dir, 'data', '*'),
            os.path.join(backend_dir, 'logs', '*'),
            os.path.join(backend_dir, 'tmp', '*'),
        ]
        
        for pattern in check_paths:
            for filepath in glob.glob(pattern):
                if os.path.isfile(filepath):
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            
                            # Check for input_text (use substring to avoid false positives)
                            if len(input_text) > 20:
                                # Check for substantial substring
                                substring = input_text[:20]
                                assert substring not in content, \
                                    f"Sensitive input_text found in file: {filepath}"
                            
                            # Check for api_key
                            assert api_key not in content, \
                                f"Sensitive api_key found in file: {filepath}"
                    except (IOError, UnicodeDecodeError):
                        # Skip files that can't be read as text
                        pass
        
        # Verify response was successful
        assert response.compressed_text == "Compressed output"

    @given(
        input_text=sensitive_input_text,
        api_key=sensitive_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=5000)
    @pytest.mark.asyncio
    async def test_sensitive_data_cleared_from_request_object(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: After compression completes, the request object should have
        sensitive fields cleared from memory.
        
        **Validates: Requirements 1.4, 9.1, 9.2**
        """
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.CODE_SNIPPET
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Remove comments."
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.side_effect = [150, 80]
        mock_token_engine.calculate_cost.side_effect = [0.0045, 0.0024]
        mock_token_engine.calculate_tokens_saved.return_value = 70
        mock_token_engine.calculate_cost_saved.return_value = 0.0021
        mock_token_engine.calculate_savings_percentage.return_value = 46.67
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.return_value = 0.92
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request with sensitive data
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Store original values for verification
        original_input_text = request.input_text
        original_api_key = request.api_key
        
        # Verify original values are set
        assert request.input_text == input_text
        assert request.api_key == api_key
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.return_value = "def test(): pass"
            mock_factory.return_value = mock_adapter
            
            # Execute compression
            response = await engine.compress(request)
        
        # Verify sensitive data was cleared from request object
        assert request.input_text == "", \
            "input_text should be cleared after compression"
        assert request.api_key == "", \
            "api_key should be cleared after compression"
        
        # Verify original values are no longer present
        assert request.input_text != original_input_text, \
            "input_text should not contain original value"
        assert request.api_key != original_api_key, \
            "api_key should not contain original value"
        
        # Verify response was successful
        assert response.compressed_text == "def test(): pass"
        assert response.validation_score == 0.92

    @given(
        input_text=sensitive_input_text,
        api_key=sensitive_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=5000)
    @pytest.mark.asyncio
    async def test_sensitive_data_cleared_even_on_error(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: Even when compression fails with an error, sensitive data
        should still be cleared from the request object.
        
        **Validates: Requirements 1.4, 9.1, 9.2**
        """
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.LOG_FILE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Remove timestamps."
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.return_value = 200
        mock_token_engine.calculate_cost.return_value = 0.006
        
        mock_validation_engine = AsyncMock()
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request with sensitive data
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Verify original values are set
        assert request.input_text == input_text
        assert request.api_key == api_key
        
        # Mock provider adapter to raise an error
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.side_effect = Exception("Provider error")
            mock_factory.return_value = mock_adapter
            
            # Execute compression and expect error
            with pytest.raises(Exception):
                await engine.compress(request)
        
        # Verify sensitive data was still cleared despite the error
        assert request.input_text == "", \
            "input_text should be cleared even after error"
        assert request.api_key == "", \
            "api_key should be cleared even after error"

    @given(
        input_text=sensitive_input_text,
        api_key=sensitive_api_keys,
        provider=valid_providers,
        model=valid_models,
        compression_level=valid_compression_levels
    )
    @settings(max_examples=20, deadline=5000)
    @pytest.mark.asyncio
    async def test_no_database_persistence(
        self,
        input_text: str,
        api_key: str,
        provider: Provider,
        model: str,
        compression_level: CompressionLevel
    ):
        """
        Property: The system should not create or use any database files
        for storing compression requests or sensitive data.
        
        **Validates: Requirements 1.4, 9.1, 9.2**
        """
        # Create mock dependencies
        mock_content_detector = MagicMock()
        mock_content_detector.detect.return_value = ContentType.PROSE
        
        mock_skill_registry = MagicMock()
        mock_skill_registry.get_skill.return_value = "Compress efficiently."
        
        mock_token_engine = MagicMock()
        mock_token_engine.count_tokens.side_effect = [120, 60]
        mock_token_engine.calculate_cost.side_effect = [0.0036, 0.0018]
        mock_token_engine.calculate_tokens_saved.return_value = 60
        mock_token_engine.calculate_cost_saved.return_value = 0.0018
        mock_token_engine.calculate_savings_percentage.return_value = 50.0
        
        mock_validation_engine = AsyncMock()
        mock_validation_engine.validate.return_value = 0.88
        
        # Create engine with mocks
        engine = CompressionEngine(
            skill_registry=mock_skill_registry,
            token_engine=mock_token_engine,
            content_detector=mock_content_detector,
            validation_engine=mock_validation_engine,
        )
        
        # Create test request
        request = CompressionRequest(
            input_text=input_text,
            provider=provider,
            model=model,
            api_key=api_key,
            compression_level=compression_level
        )
        
        # Get backend directory
        backend_dir = os.path.join(os.path.dirname(__file__), '..')
        
        # Check for database files before compression
        db_patterns = ['*.db', '*.sqlite', '*.sqlite3']
        db_files_before = set()
        for pattern in db_patterns:
            db_files_before.update(glob.glob(os.path.join(backend_dir, '**', pattern), recursive=True))
        
        # Mock provider adapter
        with patch('app.engine.compression.ProviderFactory.create') as mock_factory:
            mock_adapter = AsyncMock()
            mock_adapter.compress.return_value = "Compressed text"
            mock_factory.return_value = mock_adapter
            
            # Execute compression
            response = await engine.compress(request)
        
        # Check for database files after compression
        db_files_after = set()
        for pattern in db_patterns:
            db_files_after.update(glob.glob(os.path.join(backend_dir, '**', pattern), recursive=True))
        
        # Verify no new database files were created
        new_db_files = db_files_after - db_files_before
        assert len(new_db_files) == 0, \
            f"Database files created during compression: {new_db_files}"
        
        # Verify response was successful
        assert response.compressed_text == "Compressed text"
