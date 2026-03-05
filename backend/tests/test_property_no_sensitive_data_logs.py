"""
Property test for ensuring no sensitive data appears in logs.

**Validates: Requirements 9.3, 29.4**
"""
import io
import json
import logging
import sys
from typing import Any, Dict, List
import pytest
from hypothesis import given, strategies as st, settings
import structlog

from app.utils.logging import (
    configure_logging,
    get_logger,
    log_api_request,
    log_compression_operation,
    log_error,
    log_provider_operation,
    SENSITIVE_FIELDS,
    _is_sensitive_field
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
            except json.JSONDecodeError:
                # Skip non-JSON log lines
                continue
        return entries


# Strategy for generating sensitive data
sensitive_data_strategy = st.one_of(
    st.text(min_size=15, max_size=100),  # input_text - longer to avoid false positives
    st.text(min_size=20, max_size=50).filter(lambda x: 'sk-' in x or 'claude-' in x),  # api_key
    st.text(min_size=12, max_size=32),  # password - longer to avoid false positives
    st.text(min_size=16, max_size=64),  # token - longer to avoid false positives
)

# Strategy for generating field names that might contain sensitive data
sensitive_field_strategy = st.sampled_from([
    'input_text', 'api_key', 'password', 'token', 'secret', 'key',
    'auth', 'authorization', 'user_input', 'raw_text', 'private_key'
])

# Strategy for generating non-sensitive data
non_sensitive_data_strategy = st.one_of(
    st.text(min_size=1, max_size=50),
    st.integers(min_value=0, max_value=10000),
    st.floats(min_value=0.0, max_value=1.0),
    st.booleans(),
)


@given(
    sensitive_field=sensitive_field_strategy,
    sensitive_value=sensitive_data_strategy,
    endpoint=st.sampled_from(['/compress', '/health', '/api/test']),
    method=st.sampled_from(['GET', 'POST', 'PUT', 'DELETE']),
    status_code=st.integers(min_value=200, max_value=599)
)
@settings(max_examples=30, deadline=5000)
def test_property_no_sensitive_data_in_api_logs(
    sensitive_field: str,
    sensitive_value: str,
    endpoint: str,
    method: str,
    status_code: int
):
    """
    Property: For any API request logging, sensitive fields should be redacted.
    
    **Validates: Requirements 9.3, 29.4**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Create kwargs with sensitive data
        kwargs = {
            sensitive_field: sensitive_value,
            'safe_field': 'safe_value',
            'duration_ms': 123.45
        }
        
        # Log API request with sensitive data in kwargs
        log_api_request(
            logger,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            **kwargs
        )
    
    # Check all log entries
    log_entries = capture.get_log_entries()
    
    for entry in log_entries:
        # Check that the sensitive field is redacted
        if sensitive_field in entry:
            assert entry[sensitive_field] == "[REDACTED]", f"Sensitive field '{sensitive_field}' was not redacted: {entry[sensitive_field]}"


@given(
    content_type=st.sampled_from(['stack_trace', 'log_file', 'code_snippet', 'prose']),
    compression_level=st.sampled_from(['light', 'balanced', 'aggressive']),
    original_tokens=st.integers(min_value=1, max_value=10000),
    compressed_tokens=st.integers(min_value=1, max_value=5000),
    validation_score=st.floats(min_value=0.0, max_value=1.0),
    sensitive_data=sensitive_data_strategy
)
@settings(max_examples=30, deadline=5000)
def test_property_no_sensitive_data_in_compression_logs(
    content_type: str,
    compression_level: str,
    original_tokens: int,
    compressed_tokens: int,
    validation_score: float,
    sensitive_data: str
):
    """
    Property: For any compression operation logging, sensitive fields should be redacted.
    
    **Validates: Requirements 9.3, 29.4**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log compression operation with sensitive data in kwargs
        log_compression_operation(
            logger,
            content_type=content_type,
            compression_level=compression_level,
            original_tokens=original_tokens,
            compressed_tokens=compressed_tokens,
            validation_score=validation_score,
            input_text=sensitive_data,  # This should be filtered out
            api_key=f"sk-{sensitive_data}",  # This should be filtered out
        )
    
    # Check all log entries
    log_entries = capture.get_log_entries()
    
    for entry in log_entries:
        # Check that sensitive fields are redacted
        if 'input_text' in entry:
            assert entry['input_text'] == "[REDACTED]", f"input_text was not redacted: {entry['input_text']}"
        if 'api_key' in entry:
            assert entry['api_key'] == "[REDACTED]", f"api_key was not redacted: {entry['api_key']}"


@given(
    provider=st.sampled_from(['openai', 'anthropic', 'local']),
    model=st.text(min_size=3, max_size=20),
    operation=st.sampled_from(['compress', 'validate']),
    success=st.booleans(),
    sensitive_data=sensitive_data_strategy
)
@settings(max_examples=30, deadline=5000)
def test_property_no_sensitive_data_in_provider_logs(
    provider: str,
    model: str,
    operation: str,
    success: bool,
    sensitive_data: str
):
    """
    Property: For any provider operation logging, sensitive fields should be redacted.
    
    **Validates: Requirements 9.3, 29.4**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log provider operation with sensitive data in kwargs
        log_provider_operation(
            logger,
            provider=provider,
            model=model,
            operation=operation,
            success=success,
            duration_ms=100.0,
            api_key=f"key-{sensitive_data}",  # This should be filtered out
            input_text=sensitive_data,  # This should be filtered out
        )
    
    # Check all log entries
    log_entries = capture.get_log_entries()
    
    for entry in log_entries:
        # Check that sensitive fields are redacted
        if 'api_key' in entry:
            assert entry['api_key'] == "[REDACTED]", f"api_key was not redacted: {entry['api_key']}"
        if 'input_text' in entry:
            assert entry['input_text'] == "[REDACTED]", f"input_text was not redacted: {entry['input_text']}"


@given(
    error_message=st.text(min_size=5, max_size=100),
    error_type=st.text(min_size=3, max_size=20),
    sensitive_data=sensitive_data_strategy
)
@settings(max_examples=30, deadline=5000)
def test_property_no_sensitive_data_in_error_logs(
    error_message: str,
    error_type: str,
    sensitive_data: str
):
    """
    Property: For any error logging, sensitive fields should be redacted.
    
    **Validates: Requirements 9.3, 29.4**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log error with sensitive data in kwargs
        log_error(
            logger,
            error_message=error_message,
            error_type=error_type,
            input_text=sensitive_data,  # This should be filtered out
            api_key=f"bearer-{sensitive_data}",  # This should be filtered out
            password=sensitive_data,  # This should be filtered out
        )
    
    # Check all log entries
    log_entries = capture.get_log_entries()
    
    for entry in log_entries:
        # Check that sensitive fields are redacted
        if 'input_text' in entry:
            assert entry['input_text'] == "[REDACTED]", f"input_text was not redacted: {entry['input_text']}"
        if 'api_key' in entry:
            assert entry['api_key'] == "[REDACTED]", f"api_key was not redacted: {entry['api_key']}"
        if 'password' in entry:
            assert entry['password'] == "[REDACTED]", f"password was not redacted: {entry['password']}"


@given(
    nested_data=st.dictionaries(
        keys=st.sampled_from(['input_text', 'api_key', 'password', 'safe_field']),
        values=st.one_of(sensitive_data_strategy, non_sensitive_data_strategy),
        min_size=1,
        max_size=5
    )
)
@settings(max_examples=30, deadline=5000)
def test_property_no_sensitive_data_in_nested_structures(nested_data: Dict[str, Any]):
    """
    Property: For any nested data structures in logs, sensitive data should be filtered recursively.
    
    **Validates: Requirements 9.3, 29.4**
    """
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log with nested sensitive data
        logger.info(
            "Test log with nested data",
            nested_object=nested_data,
            list_with_objects=[nested_data, {'more_data': nested_data}]
        )
    
    # Check all log entries
    log_entries = capture.get_log_entries()
    
    for entry in log_entries:
        # Check that sensitive fields in nested structures are redacted
        _assert_nested_sensitive_data_filtered(entry, nested_data)


def _assert_no_sensitive_data_recursive(data: Any, sensitive_value: str) -> None:
    """Recursively check that sensitive data doesn't appear in log data."""
    if isinstance(data, dict):
        for key, value in data.items():
            # Check if this is a sensitive field that should be redacted
            key_lower = key.lower()
            is_sensitive_field = _is_sensitive_field(key_lower)
            
            if is_sensitive_field:
                # Sensitive fields should be redacted, not contain original value
                assert value == "[REDACTED]", f"Sensitive field '{key}' was not redacted: {value}"
            else:
                # For non-sensitive fields, only check if they're strings and not redaction markers
                # Skip checking if the sensitive value accidentally matches legitimate field values
                if isinstance(value, str) and value != "[REDACTED]" and len(sensitive_value) > 5:
                    # Only check for longer sensitive values to avoid false positives
                    assert sensitive_value not in value, f"Sensitive data found in field '{key}': {value}"
                
                # Recursively check nested structures
                _assert_no_sensitive_data_recursive(value, sensitive_value)
                
    elif isinstance(data, list):
        for item in data:
            _assert_no_sensitive_data_recursive(item, sensitive_value)
    elif isinstance(data, str):
        # String values should not contain sensitive data (unless it's a redaction marker)
        # Only check for longer sensitive values to avoid false positives
        if data != "[REDACTED]" and len(sensitive_value) > 5:
            assert sensitive_value not in data, f"Sensitive data found in string: {data}"


def _assert_nested_sensitive_data_filtered(log_entry: Dict[str, Any], original_data: Dict[str, Any]) -> None:
    """Check that nested sensitive data is properly filtered."""
    for key, original_value in original_data.items():
        key_lower = key.lower()
        is_sensitive_field = _is_sensitive_field(key_lower)
        
        if is_sensitive_field:
            # Find this field in the log entry and verify it's redacted
            _find_and_verify_redacted_field(log_entry, key, original_value)


def _find_and_verify_redacted_field(data: Any, field_name: str, original_value: Any) -> None:
    """Find a field in nested data and verify it's redacted."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key == field_name:
                assert value == "[REDACTED]", f"Field '{field_name}' should be redacted but contains: {value}"
            else:
                _find_and_verify_redacted_field(value, field_name, original_value)
    elif isinstance(data, list):
        for item in data:
            _find_and_verify_redacted_field(item, field_name, original_value)


# Unit tests for specific logging functions
def test_sensitive_field_detection():
    """Test that sensitive fields are properly detected."""
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        # Log with various sensitive field names
        logger.info(
            "Test message",
            input_text="secret content",
            api_key="sk-1234567890",
            password="mypassword",
            user_token="token123",
            authorization="Bearer xyz",
            safe_field="public data"
        )
    
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0
    
    entry = log_entries[0]
    
    # Sensitive fields should be redacted
    assert entry.get('input_text') == "[REDACTED]"
    assert entry.get('api_key') == "[REDACTED]"
    assert entry.get('password') == "[REDACTED]"
    assert entry.get('user_token') == "[REDACTED]"
    assert entry.get('authorization') == "[REDACTED]"
    
    # Non-sensitive fields should remain
    assert entry.get('safe_field') == "public data"


def test_nested_sensitive_data_filtering():
    """Test that nested sensitive data is properly filtered."""
    with LogCapture() as capture:
        logger = get_logger(__name__)
        
        nested_data = {
            'request': {
                'input_text': 'sensitive prompt',
                'api_key': 'sk-secret123',
                'metadata': {
                    'user_id': 'user123',
                    'password': 'secret_pass'
                }
            },
            'response': {
                'result': 'compressed text',
                'token_count': 150
            }
        }
        
        logger.info("Processing request", data=nested_data)
    
    log_entries = capture.get_log_entries()
    assert len(log_entries) > 0
    
    entry = log_entries[0]
    data = entry.get('data', {})
    
    # Check nested sensitive data is redacted
    request_data = data.get('request', {})
    assert request_data.get('input_text') == "[REDACTED]"
    assert request_data.get('api_key') == "[REDACTED]"
    
    metadata = request_data.get('metadata', {})
    assert metadata.get('password') == "[REDACTED]"
    assert metadata.get('user_id') == 'user123'  # Not sensitive
    
    # Non-sensitive data should remain
    response_data = data.get('response', {})
    assert response_data.get('result') == 'compressed text'
    assert response_data.get('token_count') == 150