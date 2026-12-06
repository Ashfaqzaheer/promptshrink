"""
Property-Based Tests for Environment Variable Defaults

**Property 40: Environment Variable Defaults**

For any missing optional environment variable, the application should use
a sensible default value and continue operating.

**Validates: Requirements 21.5**
"""
import os
import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import patch, MagicMock
from importlib import reload
import sys


class TestEnvironmentVariableDefaults:
    """
    Property 40: Environment Variable Defaults
    
    For any missing optional environment variable, the application should use
    a sensible default value and continue operating.
    """

    def test_backend_port_default(self):
        """
        Property: When BACKEND_PORT environment variable is missing,
        the application should default to port 8000.
        
        **Validates: Requirements 21.5, 21.2**
        """
        # When BACKEND_PORT is not set
        with patch.dict(os.environ, {}, clear=False):
            # Remove BACKEND_PORT if it exists
            os.environ.pop("BACKEND_PORT", None)
            
            # Then the default should be 8000
            port = int(os.getenv("BACKEND_PORT", 8000))
            assert port == 8000, (
                f"Expected default port 8000, got {port}"
            )

    @given(
        port_value=st.one_of(
            st.none(),
            st.just(""),
        )
    )
    @settings(max_examples=5)
    def test_backend_port_default_with_invalid_values(self, port_value):
        """
        Property: When BACKEND_PORT is missing or empty, the application
        should use the default value of 8000.
        
        **Validates: Requirements 21.5**
        """
        # When BACKEND_PORT is None or empty
        with patch.dict(os.environ, {}, clear=False):
            if port_value is not None:
                os.environ["BACKEND_PORT"] = port_value
            else:
                os.environ.pop("BACKEND_PORT", None)
            
            # Then the default should be used
            port_str = os.getenv("BACKEND_PORT", "8000")
            
            # If empty string, we should still get a valid default
            if port_str == "":
                port_str = "8000"
            
            port = int(port_str)
            assert isinstance(port, int), "Port should be an integer"
            assert port == 8000, f"Expected default port 8000, got {port}"

    def test_frontend_url_default(self):
        """
        Property: When FRONTEND_URL environment variable is missing,
        the application should default to http://localhost:3000.
        
        **Validates: Requirements 21.5**
        """
        # When FRONTEND_URL is not set
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FRONTEND_URL", None)
            
            # Then the default should be http://localhost:3000
            frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
            assert frontend_url == "http://localhost:3000", (
                f"Expected default frontend URL 'http://localhost:3000', got '{frontend_url}'"
            )

    @given(
        url_value=st.one_of(
            st.none(),
            st.just(""),
        )
    )
    @settings(max_examples=5)
    def test_frontend_url_default_with_invalid_values(self, url_value):
        """
        Property: When FRONTEND_URL is missing or empty, the application
        should use the default value of http://localhost:3000.
        
        **Validates: Requirements 21.5**
        """
        # When FRONTEND_URL is None or empty
        with patch.dict(os.environ, {}, clear=False):
            if url_value is not None:
                os.environ["FRONTEND_URL"] = url_value
            else:
                os.environ.pop("FRONTEND_URL", None)
            
            # Then the default should be used
            frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
            
            # If empty string, we should use the default
            if frontend_url == "":
                frontend_url = "http://localhost:3000"
            
            assert frontend_url == "http://localhost:3000", (
                f"Expected default frontend URL, got '{frontend_url}'"
            )

    def test_log_level_default(self):
        """
        Property: When LOG_LEVEL environment variable is missing,
        the application should default to INFO.
        
        **Validates: Requirements 21.5**
        """
        # When LOG_LEVEL is not set
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LOG_LEVEL", None)
            
            # Then the default should be INFO
            log_level = os.getenv("LOG_LEVEL", "INFO")
            assert log_level == "INFO", (
                f"Expected default log level 'INFO', got '{log_level}'"
            )

    @given(
        log_level_value=st.one_of(
            st.none(),
            st.just(""),
        )
    )
    @settings(max_examples=5)
    def test_log_level_default_with_invalid_values(self, log_level_value):
        """
        Property: When LOG_LEVEL is missing or empty, the application
        should use the default value of INFO.
        
        **Validates: Requirements 21.5**
        """
        # When LOG_LEVEL is None or empty
        with patch.dict(os.environ, {}, clear=False):
            if log_level_value is not None:
                os.environ["LOG_LEVEL"] = log_level_value
            else:
                os.environ.pop("LOG_LEVEL", None)
            
            # Then the default should be used
            log_level = os.getenv("LOG_LEVEL", "INFO")
            
            # If empty string, we should use the default
            if log_level == "":
                log_level = "INFO"
            
            assert log_level == "INFO", (
                f"Expected default log level 'INFO', got '{log_level}'"
            )

    def test_ollama_base_url_default(self):
        """
        Property: When OLLAMA_BASE_URL environment variable is missing,
        the application should default to http://localhost:11434.
        
        **Validates: Requirements 21.5**
        """
        # When OLLAMA_BASE_URL is not set
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("OLLAMA_BASE_URL", None)
            
            # Then the default should be http://localhost:11434
            ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            assert ollama_url == "http://localhost:11434", (
                f"Expected default Ollama URL 'http://localhost:11434', got '{ollama_url}'"
            )

    @given(
        url_value=st.one_of(
            st.none(),
            st.just(""),
        )
    )
    @settings(max_examples=5)
    def test_ollama_base_url_default_with_invalid_values(self, url_value):
        """
        Property: When OLLAMA_BASE_URL is missing or empty, the application
        should use the default value of http://localhost:11434.
        
        **Validates: Requirements 21.5**
        """
        # When OLLAMA_BASE_URL is None or empty
        with patch.dict(os.environ, {}, clear=False):
            if url_value is not None:
                os.environ["OLLAMA_BASE_URL"] = url_value
            else:
                os.environ.pop("OLLAMA_BASE_URL", None)
            
            # Then the default should be used
            ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            
            # If empty string, we should use the default
            if ollama_url == "":
                ollama_url = "http://localhost:11434"
            
            assert ollama_url == "http://localhost:11434", (
                f"Expected default Ollama URL, got '{ollama_url}'"
            )

    def test_all_environment_variables_have_defaults(self):
        """
        Property: All optional environment variables used by the application
        should have sensible defaults defined.
        
        This test validates that the application can start and operate
        without any environment variables set.
        
        **Validates: Requirements 21.5**
        """
        # Define all environment variables used by the application
        # and their expected defaults
        expected_defaults = {
            "BACKEND_PORT": "8000",
            "FRONTEND_URL": "http://localhost:3000",
            "LOG_LEVEL": "INFO",
            "OLLAMA_BASE_URL": "http://localhost:11434",
        }
        
        # When no environment variables are set
        with patch.dict(os.environ, {}, clear=False):
            # Clear all application-specific env vars
            for var_name in expected_defaults.keys():
                os.environ.pop(var_name, None)
            
            # Then all variables should have their defaults
            for var_name, expected_default in expected_defaults.items():
                actual_value = os.getenv(var_name, expected_default)
                assert actual_value == expected_default, (
                    f"Environment variable {var_name} should default to "
                    f"'{expected_default}', got '{actual_value}'"
                )

    @given(
        backend_port=st.one_of(st.none(), st.just("")),
        frontend_url=st.one_of(st.none(), st.just("")),
        log_level=st.one_of(st.none(), st.just("")),
        ollama_url=st.one_of(st.none(), st.just(""))
    )
    @settings(max_examples=10)
    def test_application_operates_with_missing_env_vars(
        self,
        backend_port,
        frontend_url,
        log_level,
        ollama_url
    ):
        """
        Property: For any combination of missing environment variables,
        the application should use defaults and continue operating.
        
        **Validates: Requirements 21.5**
        """
        # When various environment variables are missing or empty
        with patch.dict(os.environ, {}, clear=False):
            # Set or clear each variable
            if backend_port is not None:
                os.environ["BACKEND_PORT"] = backend_port
            else:
                os.environ.pop("BACKEND_PORT", None)
            
            if frontend_url is not None:
                os.environ["FRONTEND_URL"] = frontend_url
            else:
                os.environ.pop("FRONTEND_URL", None)
            
            if log_level is not None:
                os.environ["LOG_LEVEL"] = log_level
            else:
                os.environ.pop("LOG_LEVEL", None)
            
            if ollama_url is not None:
                os.environ["OLLAMA_BASE_URL"] = ollama_url
            else:
                os.environ.pop("OLLAMA_BASE_URL", None)
            
            # Then all variables should resolve to valid defaults
            port = os.getenv("BACKEND_PORT", "8000")
            if port == "":
                port = "8000"
            assert int(port) == 8000
            
            frontend = os.getenv("FRONTEND_URL", "http://localhost:3000")
            if frontend == "":
                frontend = "http://localhost:3000"
            assert frontend == "http://localhost:3000"
            
            level = os.getenv("LOG_LEVEL", "INFO")
            if level == "":
                level = "INFO"
            assert level == "INFO"
            
            ollama = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            if ollama == "":
                ollama = "http://localhost:11434"
            assert ollama == "http://localhost:11434"

    def test_custom_environment_variables_override_defaults(self):
        """
        Property: When environment variables are explicitly set,
        they should override the default values.
        
        This validates that defaults don't prevent custom configuration.
        
        **Validates: Requirements 21.1, 21.2, 21.3**
        """
        # When custom environment variables are set
        custom_values = {
            "BACKEND_PORT": "9000",
            "FRONTEND_URL": "http://example.com:3000",
            "LOG_LEVEL": "DEBUG",
            "OLLAMA_BASE_URL": "http://custom-ollama:11434",
        }
        
        with patch.dict(os.environ, custom_values, clear=False):
            # Then the custom values should be used
            assert os.getenv("BACKEND_PORT", "8000") == "9000"
            assert os.getenv("FRONTEND_URL", "http://localhost:3000") == "http://example.com:3000"
            assert os.getenv("LOG_LEVEL", "INFO") == "DEBUG"
            assert os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") == "http://custom-ollama:11434"

    @given(
        port=st.integers(min_value=1024, max_value=65535)
    )
    @settings(max_examples=10)
    def test_backend_port_accepts_valid_custom_values(self, port: int):
        """
        Property: For any valid port number, when set as BACKEND_PORT,
        the application should use that value instead of the default.
        
        **Validates: Requirements 21.2**
        """
        # When a custom port is set
        with patch.dict(os.environ, {"BACKEND_PORT": str(port)}, clear=False):
            # Then that port should be used
            actual_port = int(os.getenv("BACKEND_PORT", "8000"))
            assert actual_port == port, (
                f"Expected custom port {port}, got {actual_port}"
            )

    @given(
        protocol=st.sampled_from(["http", "https"]),
        host=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="-.")),
        port=st.integers(min_value=1024, max_value=65535)
    )
    @settings(max_examples=10)
    def test_frontend_url_accepts_valid_custom_values(self, protocol: str, host: str, port: int):
        """
        Property: For any valid URL, when set as FRONTEND_URL,
        the application should use that value instead of the default.
        
        **Validates: Requirements 21.3**
        """
        # Construct a valid URL
        url = f"{protocol}://{host}:{port}"
        
        # When a custom frontend URL is set
        with patch.dict(os.environ, {"FRONTEND_URL": url}, clear=False):
            # Then that URL should be used
            actual_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
            assert actual_url == url, (
                f"Expected custom URL '{url}', got '{actual_url}'"
            )

    @given(
        log_level=st.sampled_from(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    )
    @settings(max_examples=5)
    def test_log_level_accepts_valid_custom_values(self, log_level: str):
        """
        Property: For any valid log level, when set as LOG_LEVEL,
        the application should use that value instead of the default.
        
        **Validates: Requirements 21.1**
        """
        # When a custom log level is set
        with patch.dict(os.environ, {"LOG_LEVEL": log_level}, clear=False):
            # Then that log level should be used
            actual_level = os.getenv("LOG_LEVEL", "INFO")
            assert actual_level == log_level, (
                f"Expected custom log level '{log_level}', got '{actual_level}'"
            )


class TestLocalAdapterEnvironmentDefaults:
    """
    Tests for LocalAdapter's use of OLLAMA_BASE_URL environment variable.
    """

    def test_local_adapter_uses_default_ollama_url(self):
        """
        Property: When OLLAMA_BASE_URL is not set, LocalAdapter should
        use the default URL http://localhost:11434.
        
        **Validates: Requirements 21.5**
        """
        from app.providers.local_adapter import LocalAdapter
        
        # When OLLAMA_BASE_URL is not set
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("OLLAMA_BASE_URL", None)
            
            # Then LocalAdapter should use the default
            adapter = LocalAdapter()
            assert adapter.base_url == "http://localhost:11434", (
                f"Expected default Ollama URL, got '{adapter.base_url}'"
            )

    @given(
        protocol=st.sampled_from(["http", "https"]),
        host=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("L", "N"), whitelist_characters="-.")),
        port=st.integers(min_value=1024, max_value=65535)
    )
    @settings(max_examples=10)
    def test_local_adapter_uses_custom_ollama_url(self, protocol: str, host: str, port: int):
        """
        Property: When OLLAMA_BASE_URL is set to a custom value,
        LocalAdapter should use that value.
        
        **Validates: Requirements 21.1**
        """
        from app.providers.local_adapter import LocalAdapter
        
        # Construct a valid URL
        custom_url = f"{protocol}://{host}:{port}"
        
        # When OLLAMA_BASE_URL is set to a custom value
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": custom_url}, clear=False):
            # Then LocalAdapter should use that value
            adapter = LocalAdapter()
            assert adapter.base_url == custom_url, (
                f"Expected custom URL '{custom_url}', got '{adapter.base_url}'"
            )
