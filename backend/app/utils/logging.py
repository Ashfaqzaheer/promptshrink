"""
Structured logging configuration with privacy safeguards.

This module configures structlog for JSON-formatted logging with privacy protections.
Ensures that sensitive data (input_text, api_key) is never logged.
"""

import logging
import sys
from typing import Any, Dict, List, Optional
import structlog
from structlog.types import EventDict, Processor


# Sensitive field names that should never be logged
SENSITIVE_FIELDS = {
    'input_text',
    'input',  # Added to catch user_input, raw_input, etc.
    'text',   # Added to catch raw_text, user_text, etc.
    'api_key',
    'password',
    'token',
    'secret',
    'key',
    'auth',
    'authorization'
}


def filter_sensitive_data(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """
    Filter out sensitive data from log entries.
    
    This processor removes any fields that contain sensitive information
    to ensure privacy compliance.
    
    Args:
        logger: The logger instance
        method_name: The logging method name
        event_dict: The event dictionary to filter
        
    Returns:
        Filtered event dictionary with sensitive data removed
    """
    filtered_dict = {}
    
    for key, value in event_dict.items():
        # Check if the key name indicates sensitive data
        key_lower = key.lower()
        is_sensitive = _is_sensitive_field(key_lower)
        
        if is_sensitive:
            # Replace sensitive data with placeholder
            filtered_dict[key] = "[REDACTED]"
        elif isinstance(value, dict):
            # Recursively filter nested dictionaries
            filtered_dict[key] = _filter_dict_recursive(value)
        elif isinstance(value, list):
            # Filter lists that might contain dictionaries
            filtered_dict[key] = _filter_list_recursive(value)
        else:
            filtered_dict[key] = value
    
    return filtered_dict


def _is_sensitive_field(field_name: str) -> bool:
    """Check if a field name indicates sensitive data."""
    # Exact matches for sensitive fields
    if field_name in SENSITIVE_FIELDS:
        return True
    
    # Check for fields that contain sensitive words but exclude safe variations
    safe_fields = {
        'token_count', 'tokens_saved', 'original_tokens', 'compressed_tokens',
        'key_id', 'key_name', 'auth_type', 'authorization_type',
        'content_type', 'event_type', 'error_type', 'log_level_text',
        'compressed_text', 'response_text', 'status_text'
    }
    
    if field_name in safe_fields:
        return False
    
    # Check if field contains sensitive words
    for sensitive in SENSITIVE_FIELDS:
        if sensitive in field_name:
            return True
    
    return False


def _filter_dict_recursive(data: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively filter sensitive data from nested dictionaries."""
    filtered = {}
    
    for key, value in data.items():
        key_lower = key.lower()
        is_sensitive = _is_sensitive_field(key_lower)
        
        if is_sensitive:
            filtered[key] = "[REDACTED]"
        elif isinstance(value, dict):
            filtered[key] = _filter_dict_recursive(value)
        elif isinstance(value, list):
            filtered[key] = _filter_list_recursive(value)
        else:
            filtered[key] = value
    
    return filtered


def _filter_list_recursive(data: List[Any]) -> List[Any]:
    """Recursively filter sensitive data from lists."""
    filtered = []
    
    for item in data:
        if isinstance(item, dict):
            filtered.append(_filter_dict_recursive(item))
        elif isinstance(item, list):
            filtered.append(_filter_list_recursive(item))
        else:
            filtered.append(item)
    
    return filtered


def add_request_context(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """
    Add request context information to log entries.
    
    Args:
        logger: The logger instance
        method_name: The logging method name
        event_dict: The event dictionary
        
    Returns:
        Event dictionary with request context added
    """
    # Add default fields if not present
    if 'timestamp' not in event_dict:
        import time
        event_dict['timestamp'] = time.time()
    
    if 'level' not in event_dict:
        event_dict['level'] = method_name.upper()
    
    return event_dict


def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structured logging with privacy safeguards.
    
    Sets up structlog with JSON formatting and sensitive data filtering.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )
    
    # Configure structlog processors
    processors: List[Processor] = [
        # Add request context
        add_request_context,
        # Filter sensitive data (CRITICAL: must be before JSON serialization)
        filter_sensitive_data,
        # Add timestamp
        structlog.processors.TimeStamper(fmt="iso"),
        # Add log level
        structlog.stdlib.add_log_level,
        # Add logger name
        structlog.stdlib.add_logger_name,
        # Format stack info
        structlog.processors.format_exc_info,
        # Convert to JSON
        structlog.processors.JSONRenderer()
    ]
    
    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        context_class=dict,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


# Convenience functions for common logging patterns
def log_api_request(
    logger: structlog.BoundLogger,
    endpoint: str,
    method: str,
    status_code: Optional[int] = None,
    **kwargs
) -> None:
    """
    Log API request with standard format.
    
    Args:
        logger: Logger instance
        endpoint: API endpoint path
        method: HTTP method
        status_code: HTTP status code (if available)
        **kwargs: Additional context fields
    """
    logger.info(
        "API request",
        event_type="api_request",
        endpoint=endpoint,
        method=method,
        status_code=status_code,
        **kwargs
    )


def log_compression_operation(
    logger: structlog.BoundLogger,
    content_type: str,
    compression_level: str,
    original_tokens: int,
    compressed_tokens: int,
    validation_score: float,
    **kwargs
) -> None:
    """
    Log compression operation with metrics.
    
    Args:
        logger: Logger instance
        content_type: Detected content type
        compression_level: Compression level used
        original_tokens: Original token count
        compressed_tokens: Compressed token count
        validation_score: Semantic validation score
        **kwargs: Additional context fields
    """
    tokens_saved = original_tokens - compressed_tokens
    savings_percentage = (tokens_saved / original_tokens * 100) if original_tokens > 0 else 0
    
    logger.info(
        "Compression operation completed",
        event_type="compression_operation",
        content_type=content_type,
        compression_level=compression_level,
        original_tokens=original_tokens,
        compressed_tokens=compressed_tokens,
        tokens_saved=tokens_saved,
        savings_percentage=round(savings_percentage, 2),
        validation_score=round(validation_score, 3),
        **kwargs
    )


def log_error(
    logger: structlog.BoundLogger,
    error_message: str,
    error_type: str,
    **kwargs
) -> None:
    """
    Log error with standard format.
    
    Args:
        logger: Logger instance
        error_message: Error message
        error_type: Type of error
        **kwargs: Additional context fields
    """
    logger.error(
        "Error occurred",
        event_type="error",
        error_message=error_message,
        error_type=error_type,
        **kwargs
    )


def log_provider_operation(
    logger: structlog.BoundLogger,
    provider: str,
    model: str,
    operation: str,
    success: bool,
    duration_ms: Optional[float] = None,
    **kwargs
) -> None:
    """
    Log provider operation (compress/validate).
    
    Args:
        logger: Logger instance
        provider: Provider name (openai, anthropic, local)
        model: Model name
        operation: Operation type (compress, validate)
        success: Whether operation succeeded
        duration_ms: Operation duration in milliseconds
        **kwargs: Additional context fields
    """
    logger.info(
        f"Provider {operation} operation",
        event_type="provider_operation",
        provider=provider,
        model=model,
        operation=operation,
        success=success,
        duration_ms=duration_ms,
        **kwargs
    )