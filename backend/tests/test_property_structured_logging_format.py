"""
Property test for structured logging format validation.

**Property 49: Structured Logging Format**
**Validates: Requirements 29.1, 29.2, 29.3, 29.5**
"""
import io
import json
import logging
import sys
import traceback
from typing import Any, Dict, List, Optional
import pytest
from hypothesis import given, strategies as st, settings
import structlog

from app.utils.logging import (
    configure_logging,
    get_logger,
    log_api_request,
    log_compression_operation,
    log_error,
    log_provider_operation
)


class LogCapture:
    """Capture log output for testing."""
    
    def __init__(self):
        self.logs: List[str] = []
        self.stream = io.StringIO()
        self.handler = None
        
    def __enter__(self):
        # Configure logging to capture to our stream
        self.handler = logging.StreamHandler(self.stream)
        self.handler.setLevel(logging.DEBUG)
        
        # Configure structlog to use our handler
        configure_logging("DEBUG")
        
        # Get the root logger and add our handler
        root_logger = logging.getLogger()
        root_logger.handlers.clear()  # Clear existing handlers
        root_logger.addHandler(self.handler)
        root_logger.setLevel(logging.DEBUG)
        
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Capture logs and restore
        if self.handler:
            self.handler.flush()
            
        self.stream.seek(0)
        self.logs = [line.strip() for line in self.stream.readlines() if line.strip()]
        
        # Clean up
        root_logger = logging.getLogger()
        if self.handler in root_logger.handlers:
            root_logger.removeHandler(self.handler)
        
        self.stream.close()
        
    def get_log_entries(self) -> List[Dict[str, Any]]:
        """Parse captured logs as JSON objects."""
        entries = []
        for log_line in self.logs:
            try:
                entry = json.loads(log_line)
                entries.append(entry)
            except json.JSONDecodeError as e:
                pytest.fail(f"Log entry is not valid JSON: {log_line}\nError: {e}")
        return entries


@given(
    endpoint=st.sampled_from(['/compress', '/health', '/api/test', '/status']),
    method=st.sampled_from(['GET', 'POST', 'PUT', 'DELETE', 'PATCH']),
    status_code=st.integers(min_value=100, max_value=599)
)
@settings(max_examples=50, deadline=5000)
def test_property_api_request_logging_format(
    endpoint: str,
    method: str,
    status_code: int
):
    """
    Property: For any API request logging, the log entry should be valid JSON 
    with required fields (timestamp, endpoint, status_code).
    
    **Validates: Requirements 29.1, 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log API request
        log_api_request(
            logger,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            duration_ms=123.45
        )
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    for entry in log_entries:
        # Verify it's a dictionary (valid JSON object)
        assert isinstance(entry, dict), f"Log entry is not a JSON object: {entry}"
        
        # Verify required fields for API requests (Requirement 29.1)
        assert 'timestamp' in entry, f"Missing timestamp field in log entry: {entry}"
        assert 'endpoint' in entry, f"Missing endpoint field in log entry: {entry}"
        assert 'status_code' in entry, f"Missing status_code field in log entry: {entry}"
        
        # Verify field values match input
        assert entry['endpoint'] == endpoint, f"Endpoint mismatch: expected {endpoint}, got {entry['endpoint']}"
        assert entry['status_code'] == status_code, f"Status code mismatch: expected {status_code}, got {entry['status_code']}"
        
        # Verify timestamp is a valid ISO format string
        timestamp = entry['timestamp']
        assert isinstance(timestamp, str), f"Timestamp should be string, got {type(timestamp)}"
        # Basic ISO format check (should contain T and Z or timezone info)
        assert 'T' in timestamp, f"Timestamp not in ISO format: {timestamp}"
        
        # Verify event_type is present for structured logging
        assert 'event_type' in entry, f"Missing event_type field in log entry: {entry}"
        assert entry['event_type'] == 'api_request', f"Wrong event_type: expected 'api_request', got {entry['event_type']}"


@given(
    content_type=st.sampled_from(['stack_trace', 'log_file', 'code_snippet', 'csv_tabular', 'prose', 'diagram', 'mixed']),
    compression_level=st.sampled_from(['light', 'balanced', 'aggressive']),
    original_tokens=st.integers(min_value=1, max_value=100000),
    compressed_tokens=st.integers(min_value=1, max_value=50000),
    validation_score=st.floats(min_value=0.0, max_value=1.0)
)
@settings(max_examples=50, deadline=5000)
def test_property_compression_operation_logging_format(
    content_type: str,
    compression_level: str,
    original_tokens: int,
    compressed_tokens: int,
    validation_score: float
):
    """
    Property: For any compression operation logging, the log entry should be valid JSON
    with required fields (Content_Type, Compression_Level, token metrics).
    
    **Validates: Requirements 29.2, 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log compression operation
        log_compression_operation(
            logger,
            content_type=content_type,
            compression_level=compression_level,
            original_tokens=original_tokens,
            compressed_tokens=compressed_tokens,
            validation_score=validation_score
        )
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    for entry in log_entries:
        # Verify it's a dictionary (valid JSON object)
        assert isinstance(entry, dict), f"Log entry is not a JSON object: {entry}"
        
        # Verify required fields for compression operations (Requirement 29.2)
        assert 'timestamp' in entry, f"Missing timestamp field in log entry: {entry}"
        assert 'content_type' in entry, f"Missing content_type field in log entry: {entry}"
        assert 'compression_level' in entry, f"Missing compression_level field in log entry: {entry}"
        assert 'original_tokens' in entry, f"Missing original_tokens field in log entry: {entry}"
        assert 'compressed_tokens' in entry, f"Missing compressed_tokens field in log entry: {entry}"
        assert 'tokens_saved' in entry, f"Missing tokens_saved field in log entry: {entry}"
        assert 'savings_percentage' in entry, f"Missing savings_percentage field in log entry: {entry}"
        assert 'validation_score' in entry, f"Missing validation_score field in log entry: {entry}"
        
        # Verify field values match input
        assert entry['content_type'] == content_type, f"Content type mismatch: expected {content_type}, got {entry['content_type']}"
        assert entry['compression_level'] == compression_level, f"Compression level mismatch: expected {compression_level}, got {entry['compression_level']}"
        assert entry['original_tokens'] == original_tokens, f"Original tokens mismatch: expected {original_tokens}, got {entry['original_tokens']}"
        assert entry['compressed_tokens'] == compressed_tokens, f"Compressed tokens mismatch: expected {compressed_tokens}, got {entry['compressed_tokens']}"
        
        # Verify calculated fields are correct
        expected_tokens_saved = original_tokens - compressed_tokens
        assert entry['tokens_saved'] == expected_tokens_saved, f"Tokens saved calculation error: expected {expected_tokens_saved}, got {entry['tokens_saved']}"
        
        expected_savings_percentage = (expected_tokens_saved / original_tokens * 100) if original_tokens > 0 else 0
        assert abs(entry['savings_percentage'] - round(expected_savings_percentage, 2)) < 0.01, f"Savings percentage calculation error: expected {expected_savings_percentage}, got {entry['savings_percentage']}"
        
        # Verify validation score is rounded to 3 decimal places
        assert abs(entry['validation_score'] - round(validation_score, 3)) < 0.0001, f"Validation score rounding error: expected {round(validation_score, 3)}, got {entry['validation_score']}"
        
        # Verify event_type is present for structured logging
        assert 'event_type' in entry, f"Missing event_type field in log entry: {entry}"
        assert entry['event_type'] == 'compression_operation', f"Wrong event_type: expected 'compression_operation', got {entry['event_type']}"


@given(
    error_message=st.text(min_size=5, max_size=200),
    error_type=st.sampled_from(['ValidationError', 'ProviderError', 'TimeoutError', 'NetworkError', 'ConfigError'])
)
@settings(max_examples=50, deadline=5000)
def test_property_error_logging_format(
    error_message: str,
    error_type: str
):
    """
    Property: For any error logging, the log entry should be valid JSON
    with required fields (error_message, error_type).
    
    **Validates: Requirements 29.3, 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log error
        log_error(
            logger,
            error_message=error_message,
            error_type=error_type,
            stack_trace="Traceback (most recent call last):\n  File test.py, line 1, in <module>\n    raise Exception('test')\nException: test"
        )
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    for entry in log_entries:
        # Verify it's a dictionary (valid JSON object)
        assert isinstance(entry, dict), f"Log entry is not a JSON object: {entry}"
        
        # Verify required fields for error logging (Requirement 29.3)
        assert 'timestamp' in entry, f"Missing timestamp field in log entry: {entry}"
        assert 'error_message' in entry, f"Missing error_message field in log entry: {entry}"
        assert 'error_type' in entry, f"Missing error_type field in log entry: {entry}"
        
        # Verify field values match input
        assert entry['error_message'] == error_message, f"Error message mismatch: expected {error_message}, got {entry['error_message']}"
        assert entry['error_type'] == error_type, f"Error type mismatch: expected {error_type}, got {entry['error_type']}"
        
        # Verify timestamp is a valid ISO format string
        timestamp = entry['timestamp']
        assert isinstance(timestamp, str), f"Timestamp should be string, got {type(timestamp)}"
        assert 'T' in timestamp, f"Timestamp not in ISO format: {timestamp}"
        
        # Verify event_type is present for structured logging
        assert 'event_type' in entry, f"Missing event_type field in log entry: {entry}"
        assert entry['event_type'] == 'error', f"Wrong event_type: expected 'error', got {entry['event_type']}"
        
        # Verify stack trace is included when provided
        if 'stack_trace' in entry:
            assert isinstance(entry['stack_trace'], str), f"Stack trace should be string, got {type(entry['stack_trace'])}"


@given(
    provider=st.sampled_from(['openai', 'anthropic', 'local']),
    model=st.text(min_size=3, max_size=30),
    operation=st.sampled_from(['compress', 'validate']),
    success=st.booleans(),
    duration_ms=st.one_of(st.none(), st.floats(min_value=0.1, max_value=30000.0))
)
@settings(max_examples=50, deadline=5000)
def test_property_provider_operation_logging_format(
    provider: str,
    model: str,
    operation: str,
    success: bool,
    duration_ms: Optional[float]
):
    """
    Property: For any provider operation logging, the log entry should be valid JSON
    with required fields and proper structure.
    
    **Validates: Requirements 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log provider operation
        log_provider_operation(
            logger,
            provider=provider,
            model=model,
            operation=operation,
            success=success,
            duration_ms=duration_ms
        )
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    for entry in log_entries:
        # Verify it's a dictionary (valid JSON object)
        assert isinstance(entry, dict), f"Log entry is not a JSON object: {entry}"
        
        # Verify required fields
        assert 'timestamp' in entry, f"Missing timestamp field in log entry: {entry}"
        assert 'provider' in entry, f"Missing provider field in log entry: {entry}"
        assert 'model' in entry, f"Missing model field in log entry: {entry}"
        assert 'operation' in entry, f"Missing operation field in log entry: {entry}"
        assert 'success' in entry, f"Missing success field in log entry: {entry}"
        
        # Verify field values match input
        assert entry['provider'] == provider, f"Provider mismatch: expected {provider}, got {entry['provider']}"
        assert entry['model'] == model, f"Model mismatch: expected {model}, got {entry['model']}"
        assert entry['operation'] == operation, f"Operation mismatch: expected {operation}, got {entry['operation']}"
        assert entry['success'] == success, f"Success mismatch: expected {success}, got {entry['success']}"
        
        # Verify duration_ms field if provided
        if duration_ms is not None:
            assert 'duration_ms' in entry, f"Missing duration_ms field in log entry: {entry}"
            assert entry['duration_ms'] == duration_ms, f"Duration mismatch: expected {duration_ms}, got {entry['duration_ms']}"
        
        # Verify event_type is present for structured logging
        assert 'event_type' in entry, f"Missing event_type field in log entry: {entry}"
        assert entry['event_type'] == 'provider_operation', f"Wrong event_type: expected 'provider_operation', got {entry['event_type']}"


@given(
    log_level=st.sampled_from(['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']),
    message=st.text(min_size=1, max_size=100),
    extra_fields=st.dictionaries(
        keys=st.text(min_size=1, max_size=20).filter(
            lambda x: x.isidentifier() and not any(
                sensitive in x.lower() for sensitive in [
                    'input_text', 'input', 'text', 'api_key', 'password', 
                    'token', 'secret', 'key', 'auth', 'authorization'
                ]
            )
        ),
        values=st.one_of(
            st.text(max_size=50),
            st.integers(min_value=-1000, max_value=1000),
            st.floats(min_value=-1000.0, max_value=1000.0),
            st.booleans()
        ),
        min_size=0,
        max_size=5
    )
)
@settings(max_examples=50, deadline=5000)
def test_property_general_logging_json_format(
    log_level: str,
    message: str,
    extra_fields: Dict[str, Any]
):
    """
    Property: For any log entry, it should be valid JSON with proper structure.
    
    **Validates: Requirements 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Get the appropriate logging method
        log_method = getattr(logger, log_level.lower())
        
        # Log with extra fields
        log_method(message, **extra_fields)
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    for entry in log_entries:
        # Verify it's a dictionary (valid JSON object)
        assert isinstance(entry, dict), f"Log entry is not a JSON object: {entry}"
        
        # Verify basic structure fields are present
        assert 'timestamp' in entry, f"Missing timestamp field in log entry: {entry}"
        assert 'level' in entry, f"Missing level field in log entry: {entry}"
        assert 'event' in entry, f"Missing event field in log entry: {entry}"
        
        # Verify log level matches (structlog converts to lowercase)
        assert entry['level'].upper() == log_level, f"Log level mismatch: expected {log_level}, got {entry['level']}"
        
        # Verify message is present
        assert entry['event'] == message, f"Message mismatch: expected {message}, got {entry['event']}"
        
        # Verify extra fields are present and have correct values
        for key, value in extra_fields.items():
            if key not in ['timestamp', 'level', 'event']:  # Don't override system fields
                assert key in entry, f"Missing extra field '{key}' in log entry: {entry}"
                assert entry[key] == value, f"Extra field '{key}' mismatch: expected {value}, got {entry[key]}"
        
        # Verify timestamp format
        timestamp = entry['timestamp']
        assert isinstance(timestamp, str), f"Timestamp should be string, got {type(timestamp)}"
        assert 'T' in timestamp, f"Timestamp not in ISO format: {timestamp}"


def test_json_serialization_of_complex_objects():
    """
    Test that complex objects are properly serialized to JSON.
    
    **Validates: Requirements 29.5**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log with complex nested structures
        complex_data = {
            'nested_dict': {
                'field_name': 'field_value',
                'numbers': [1, 2, 3.14, -5],
                'boolean': True,
                'null_value': None
            },
            'list_of_dicts': [
                {'item': 1, 'name': 'first'},
                {'item': 2, 'name': 'second'}
            ],
            'mixed_list': ['string', 42, True, None, {'field': 'value'}]
        }
        
        logger.info("Complex data test", data=complex_data)
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    entry = log_entries[0]
    
    # Verify the complex data was properly serialized
    assert 'data' in entry, f"Missing data field in log entry: {entry}"
    data = entry['data']
    
    # Verify nested dictionary
    assert 'nested_dict' in data
    nested = data['nested_dict']
    assert nested['field_name'] == 'field_value'
    assert nested['numbers'] == [1, 2, 3.14, -5]
    assert nested['boolean'] is True
    assert nested['null_value'] is None
    
    # Verify list of dictionaries
    assert 'list_of_dicts' in data
    list_data = data['list_of_dicts']
    assert len(list_data) == 2
    assert list_data[0]['item'] == 1
    assert list_data[1]['name'] == 'second'
    
    # Verify mixed list
    assert 'mixed_list' in data
    mixed = data['mixed_list']
    assert mixed == ['string', 42, True, None, {'field': 'value'}]


def test_exception_logging_with_stack_trace():
    """
    Test that exceptions are properly logged with stack traces.
    
    **Validates: Requirements 29.3**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        try:
            # Generate an exception with stack trace
            raise ValueError("Test exception for logging")
        except Exception as e:
            # Log the exception
            logger.error(
                "Exception occurred during test",
                error_type=type(e).__name__,
                error_message=str(e),
                exc_info=True
            )
    
    # Check all log entries are valid JSON
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0, "No log entries were captured"
    
    entry = log_entries[0]
    
    # Verify exception information is present
    assert 'error_type' in entry
    assert entry['error_type'] == 'ValueError'
    assert 'error_message' in entry
    assert 'Test exception for logging' in entry['error_message']
    
    # Verify stack trace information is included
    # structlog should include exception info in the log entry
    assert 'exception' in entry or 'exc_info' in entry or 'traceback' in entry or 'stack_info' in entry