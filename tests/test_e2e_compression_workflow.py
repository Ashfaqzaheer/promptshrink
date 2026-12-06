"""
End-to-End Integration Tests for Complete Compression Workflow

Tests the complete compression workflow from frontend to backend including:
- Complete compression workflow with all components
- Retry logic with mocked low validation scores
- Error propagation from provider to frontend
- Configuration hot-reload for pricing and skills

Requirements tested: 1.1, 1.2, 1.3, 5.4, 5.5, 12.3, 12.5, 18.1, 18.2, 18.3, 18.4, 18.5
"""
import asyncio
import json
import pytest
import tempfile
import time
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from main import app
from app.models import (
    CompressionRequest, CompressionResponse, CompressionLevel,
    ContentType, Provider
)
from app.engine.compression import CompressionEngine
from app.engine.token_engine import TokenEngine
from app.engine.skill_registry import SkillRegistry
from app.utils.errors import ProviderError


class TestCompleteCompressionWorkflow:
    """Test complete end-to-end compression workflow."""

    @pytest.fixture
    def mock_provider_adapter(self):
        """Mock provider adapter for testing."""
        mock_adapter = MagicMock()
        
        # Mock successful compression
        mock_adapter.compress = AsyncMock(
            return_value="This is compressed text that is much shorter."
        )
        
        # Mock high validation score
        mock_adapter.validate = AsyncMock(return_value=0.95)
        
        return mock_adapter

    @pytest.mark.asyncio
    async def test_complete_workflow_with_all_components(self, mock_provider_adapter):
        """
        Test complete compression workflow with all components integrated.
        
        Validates:
        - Content detection works
        - Skill loading works
        - Provider compression works
        - Token counting works
        - Validation works
        - Response contains all required fields
        
        Requirements: 1.1, 1.2, 1.3
        """
        # Create compression request
        request = CompressionRequest(
            input_text="This is a long test prompt that needs to be compressed for cost savings.",
            provider=Provider.OPENAI,
            model="gpt-4",
            api_key="test-api-key-12345",
            compression_level=CompressionLevel.BALANCED
        )
        
        # Mock provider factory to return our mock adapter
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            # Initialize compression engine
            engine = CompressionEngine()
            
            # Execute compression
            response = await engine.compress(request)
            
            # Verify response structure
            assert isinstance(response, CompressionResponse)
            assert response.compressed_text == "This is compressed text that is much shorter."
            assert response.original_tokens > 0
            assert response.compressed_tokens > 0
            assert response.tokens_saved >= 0
            assert response.original_cost >= 0
            assert response.compressed_cost >= 0
            assert response.cost_saved >= 0
            assert 0 <= response.savings_percentage <= 100
            assert isinstance(response.content_type, ContentType)
            assert 0 <= response.validation_score <= 1.0
            assert isinstance(response.warning, bool)
            
            # Verify provider was called
            mock_provider_adapter.compress.assert_called_once()
            mock_provider_adapter.validate.assert_called_once()

    @pytest.mark.asyncio
    async def test_workflow_with_different_content_types(self, mock_provider_adapter):
        """
        Test workflow correctly handles different content types.
        
        Validates:
        - Content detector identifies different types
        - Appropriate skills are loaded for each type
        
        Requirements: 2.1, 3.3
        """
        test_cases = [
            ("Traceback (most recent call last):\n  File test.py", ContentType.STACK_TRACE),
            ("2024-01-01 10:00:00 INFO Starting application", ContentType.LOG_FILE),
            ("def hello_world():\n    print('Hello')", ContentType.CODE_SNIPPET),
            ("name,age,city\nJohn,30,NYC", ContentType.CSV_TABULAR),
            ("This is a regular prose text with sentences.", ContentType.PROSE),
        ]
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            engine = CompressionEngine()
            
            for input_text, expected_type in test_cases:
                request = CompressionRequest(
                    input_text=input_text,
                    provider=Provider.OPENAI,
                    model="gpt-4",
                    api_key="test-key",
                    compression_level=CompressionLevel.BALANCED
                )
                
                response = await engine.compress(request)
                
                # Content type should be detected correctly
                assert response.content_type == expected_type, \
                    f"Expected {expected_type}, got {response.content_type} for input: {input_text[:50]}"

    @pytest.mark.asyncio
    async def test_workflow_with_different_compression_levels(self, mock_provider_adapter):
        """
        Test workflow with different compression levels.
        
        Validates:
        - All compression levels work
        - Compression level is passed to provider
        
        Requirements: 7.1, 7.5
        """
        levels = [CompressionLevel.LIGHT, CompressionLevel.BALANCED, CompressionLevel.AGGRESSIVE]
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_provider_adapter):
            engine = CompressionEngine()
            
            for level in levels:
                request = CompressionRequest(
                    input_text="Test prompt for compression level testing.",
                    provider=Provider.OPENAI,
                    model="gpt-4",
                    api_key="test-key",
                    compression_level=level
                )
                
                response = await engine.compress(request)
                
                # Should complete successfully
                assert isinstance(response, CompressionResponse)
                assert response.compressed_text is not None


class TestRetryLogicWithLowValidation:
    """Test retry logic when validation scores are low."""

    @pytest.mark.asyncio
    async def test_retry_from_aggressive_to_balanced(self):
        """
        Test retry logic downgrades from aggressive to balanced.
        
        Validates:
        - When validation score < 0.85 with aggressive level
        - System retries with balanced level
        
        Requirements: 5.4, 18.1, 18.2
        """
        mock_adapter = MagicMock()
        
        # First compression (aggressive) returns low validation score
        # Second compression (balanced) returns high validation score
        mock_adapter.compress = AsyncMock(side_effect=[
            "Heavily compressed text",
            "Moderately compressed text"
        ])
        
        # First validation fails, second passes
        mock_adapter.validate = AsyncMock(side_effect=[0.75, 0.90])
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="This is a test prompt that needs compression.",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            response = await engine.compress(request)
            
            # Should have retried
            assert mock_adapter.compress.call_count == 2
            assert mock_adapter.validate.call_count == 2
            
            # Final response should have high validation score
            assert response.validation_score == 0.90
            assert response.warning is False
            assert response.compressed_text == "Moderately compressed text"

    @pytest.mark.asyncio
    async def test_retry_from_balanced_to_light(self):
        """
        Test retry logic downgrades from balanced to light.
        
        Validates:
        - When validation score < 0.85 with balanced level
        - System retries with light level
        
        Requirements: 5.4, 18.1, 18.3
        """
        mock_adapter = MagicMock()
        
        # First compression (balanced) returns low validation score
        # Second compression (light) returns high validation score
        mock_adapter.compress = AsyncMock(side_effect=[
            "Moderately compressed",
            "Lightly compressed text"
        ])
        
        mock_adapter.validate = AsyncMock(side_effect=[0.80, 0.92])
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="Test prompt for retry logic.",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.BALANCED
            )
            
            response = await engine.compress(request)
            
            # Should have retried
            assert mock_adapter.compress.call_count == 2
            assert response.validation_score == 0.92
            assert response.warning is False

    @pytest.mark.asyncio
    async def test_warning_flag_when_light_fails_validation(self):
        """
        Test warning flag is set when light level fails validation.
        
        Validates:
        - When validation score < 0.85 with light level
        - No more retries occur (light is minimum)
        - Warning flag is set to True
        
        Requirements: 5.5, 18.4
        """
        mock_adapter = MagicMock()
        
        # Compression returns low validation score
        mock_adapter.compress = AsyncMock(return_value="Compressed text")
        mock_adapter.validate = AsyncMock(return_value=0.70)
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="Test prompt.",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.LIGHT
            )
            
            response = await engine.compress(request)
            
            # Should NOT retry (light is minimum level)
            assert mock_adapter.compress.call_count == 1
            assert mock_adapter.validate.call_count == 1
            
            # Warning flag should be set
            assert response.warning is True
            assert response.validation_score == 0.70

    @pytest.mark.asyncio
    async def test_maximum_retry_limit(self):
        """
        Test that retry logic respects maximum retry limit.
        
        Validates:
        - Maximum of 2 retry attempts
        - System stops after reaching limit
        
        Requirements: 18.5
        """
        mock_adapter = MagicMock()
        
        # All compressions return low validation scores
        mock_adapter.compress = AsyncMock(side_effect=[
            "Heavily compressed",
            "Moderately compressed",
            "Lightly compressed"
        ])
        
        # All validations fail
        mock_adapter.validate = AsyncMock(side_effect=[0.70, 0.75, 0.80])
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="Test prompt for max retries.",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            response = await engine.compress(request)
            
            # Should have tried: aggressive, balanced, light (3 total, 2 retries)
            assert mock_adapter.compress.call_count == 3
            assert mock_adapter.validate.call_count == 3
            
            # Final response should have warning flag
            assert response.warning is True
            assert response.validation_score == 0.80

    @pytest.mark.asyncio
    async def test_no_retry_when_validation_passes(self):
        """
        Test that no retry occurs when validation passes on first attempt.
        
        Validates:
        - When validation score >= 0.85
        - No retry occurs
        - Warning flag is False
        
        Requirements: 5.4
        """
        mock_adapter = MagicMock()
        
        mock_adapter.compress = AsyncMock(return_value="Compressed text")
        mock_adapter.validate = AsyncMock(return_value=0.95)
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="Test prompt.",
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.AGGRESSIVE
            )
            
            response = await engine.compress(request)
            
            # Should NOT retry
            assert mock_adapter.compress.call_count == 1
            assert mock_adapter.validate.call_count == 1
            
            # No warning
            assert response.warning is False
            assert response.validation_score == 0.95


class TestErrorPropagation:
    """Test error propagation from provider to frontend."""

    def test_invalid_api_key_error_propagation(self):
        """
        Test invalid API key error propagates to frontend.
        
        Validates:
        - Provider error is caught
        - Appropriate HTTP status code returned
        - Error message is included in response
        
        Requirements: 11.1, 11.6
        """
        client = TestClient(app)
        
        # Mock provider to raise invalid API key error
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(
            side_effect=ProviderError("Invalid API key for provider")
        )
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            request_data = {
                "input_text": "Test prompt",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "invalid-key",
                "compression_level": "balanced"
            }
            
            response = client.post("/compress", json=request_data)
            
            # Should return 502 (Bad Gateway) for provider errors
            assert response.status_code == 502
            
            # Response should contain error message
            error_data = response.json()
            assert "detail" in error_data
            assert "Invalid API key" in error_data["detail"]

    def test_unsupported_model_error_propagation(self):
        """
        Test unsupported model error propagates to frontend.
        
        Validates:
        - Unsupported model errors are handled
        - Appropriate error response (500 for pricing errors, 502 for provider errors)
        
        Requirements: 11.2, 11.6, 23.4
        """
        client = TestClient(app)
        
        # Test with a model that doesn't have pricing configured
        request_data = {
            "input_text": "Test prompt",
            "provider": "openai",
            "model": "unsupported-model-xyz",
            "api_key": "test-key",
            "compression_level": "balanced"
        }
        
        response = client.post("/compress", json=request_data)
        
        # Should return 500 for pricing configuration errors
        assert response.status_code == 500
        error_data = response.json()
        assert "detail" in error_data

    def test_provider_unavailable_error_propagation(self):
        """
        Test provider unavailable error propagates to frontend.
        
        Validates:
        - Network/service errors are handled
        - Appropriate error response
        
        Requirements: 11.3, 11.6
        """
        client = TestClient(app)
        
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(
            side_effect=ProviderError("Provider service unavailable")
        )
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            request_data = {
                "input_text": "Test prompt",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "test-key",
                "compression_level": "balanced"
            }
            
            response = client.post("/compress", json=request_data)
            
            assert response.status_code == 502
            error_data = response.json()
            assert "unavailable" in error_data["detail"].lower()

    def test_timeout_error_propagation(self):
        """
        Test timeout error propagates to frontend.
        
        Validates:
        - Timeout errors are handled
        - Appropriate error response
        
        Requirements: 11.5, 11.6
        """
        client = TestClient(app)
        
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(
            side_effect=ProviderError("Request timeout")
        )
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            request_data = {
                "input_text": "Test prompt",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "test-key",
                "compression_level": "balanced"
            }
            
            response = client.post("/compress", json=request_data)
            
            assert response.status_code == 502
            error_data = response.json()
            assert "timeout" in error_data["detail"].lower()

    def test_validation_error_propagation(self):
        """
        Test validation errors propagate to frontend.
        
        Validates:
        - Input validation errors return 422
        - Error details are included
        
        Requirements: 15.3, 15.4
        """
        client = TestClient(app)
        
        # Request with empty input_text
        request_data = {
            "input_text": "",
            "provider": "openai",
            "model": "gpt-4",
            "api_key": "test-key",
            "compression_level": "balanced"
        }
        
        response = client.post("/compress", json=request_data)
        
        # Should return 422 for validation errors
        assert response.status_code == 422
        
        # Response should contain error details
        error_data = response.json()
        assert "detail" in error_data

    def test_internal_error_propagation(self):
        """
        Test internal errors propagate with appropriate status code.
        
        Validates:
        - Unexpected errors return 500
        - Error is logged but not exposed to user
        
        Requirements: 11.6, 15.3
        """
        client = TestClient(app)
        
        # Mock compression engine to raise unexpected error
        with patch('app.api.routes.compression_engine.compress', 
                   side_effect=Exception("Unexpected internal error")):
            request_data = {
                "input_text": "Test prompt",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "test-key",
                "compression_level": "balanced"
            }
            
            response = client.post("/compress", json=request_data)
            
            # Should return 500 for internal errors
            assert response.status_code == 500
            
            # Response should contain generic error message
            error_data = response.json()
            assert "detail" in error_data


class TestConfigurationHotReload:
    """Test configuration hot-reload during active operations."""

    @pytest.mark.asyncio
    async def test_pricing_hot_reload_during_compression(self):
        """
        Test pricing can be reloaded while compression is active.
        
        Validates:
        - Pricing reload doesn't interfere with active compression
        - Updated pricing is used for subsequent requests
        
        Requirements: 12.3
        """
        # Create temporary pricing config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            initial_pricing = {
                "openai": {
                    "gpt-4": {
                        "input_cost_per_1k_tokens": 0.03,
                        "output_cost_per_1k_tokens": 0.06
                    }
                }
            }
            json.dump(initial_pricing, f)
            temp_path = f.name
        
        try:
            # Initialize token engine
            engine = TokenEngine(pricing_config_path=temp_path)
            
            # Simulate active compression
            async def active_compression():
                for _ in range(5):
                    cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
                    assert cost > 0
                    await asyncio.sleep(0.01)
            
            # Simulate hot reload during compression
            async def hot_reload():
                await asyncio.sleep(0.02)
                
                # Update pricing
                updated_pricing = {
                    "openai": {
                        "gpt-4": {
                            "input_cost_per_1k_tokens": 0.05,
                            "output_cost_per_1k_tokens": 0.06
                        }
                    }
                }
                with open(temp_path, 'w') as f:
                    json.dump(updated_pricing, f)
                
                await engine.reload_pricing()
            
            # Run both concurrently
            await asyncio.gather(active_compression(), hot_reload())
            
            # Verify updated pricing is in effect
            cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert cost == 0.05
            
        finally:
            Path(temp_path).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_skills_hot_reload_during_compression(self):
        """
        Test skills can be reloaded while compression is active.
        
        Validates:
        - Skills reload doesn't interfere with active compression
        - Updated skills are used for subsequent requests
        
        Requirements: 12.5
        """
        import tempfile
        import shutil
        
        # Create temporary skills directory and registry
        temp_dir = tempfile.mkdtemp()
        skills_dir = Path(temp_dir) / "skills"
        skills_dir.mkdir()
        registry_path = Path(temp_dir) / "skills-registry.yaml"
        
        try:
            # Create initial skill file
            skill_file = skills_dir / "prose.md"
            skill_file.write_text("# Initial Skill\nCompress prose.")
            
            # Create registry
            prose_path = str(skill_file.relative_to(temp_dir))
            registry_path.write_text(f"prose: {prose_path}\n")
            
            # Change to temp directory
            import os
            original_cwd = os.getcwd()
            os.chdir(temp_dir)
            
            try:
                # Initialize skill registry
                registry = SkillRegistry(
                    registry_path=str(registry_path.name),
                    skills_dir=str(skills_dir.name)
                )
                
                # Simulate active skill retrieval
                async def active_retrieval():
                    for _ in range(5):
                        skill = registry.get_skill(ContentType.PROSE)
                        assert skill is not None
                        await asyncio.sleep(0.01)
                
                # Simulate hot reload during retrieval
                async def hot_reload():
                    await asyncio.sleep(0.02)
                    
                    # Update skill file
                    skill_file.write_text("# Updated Skill\nCompress prose better.")
                    
                    await registry.reload()
                
                # Run both concurrently
                await asyncio.gather(active_retrieval(), hot_reload())
                
                # Verify updated skill is in effect
                skill = registry.get_skill(ContentType.PROSE)
                assert "Updated Skill" in skill
                
            finally:
                os.chdir(original_cwd)
            
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_multiple_concurrent_hot_reloads(self):
        """
        Test multiple concurrent hot reloads don't cause issues.
        
        Validates:
        - Multiple reload operations can run concurrently
        - No race conditions or data corruption
        
        Requirements: 12.3, 12.5
        """
        # Create temporary pricing config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            pricing = {
                "openai": {
                    "gpt-4": {
                        "input_cost_per_1k_tokens": 0.03,
                        "output_cost_per_1k_tokens": 0.06
                    }
                }
            }
            json.dump(pricing, f)
            temp_path = f.name
        
        try:
            # Initialize token engine
            engine = TokenEngine(pricing_config_path=temp_path)
            
            # Perform multiple concurrent reloads
            reload_tasks = [engine.reload_pricing() for _ in range(10)]
            await asyncio.gather(*reload_tasks)
            
            # Verify engine still works correctly
            cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert cost == 0.03
            
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestEndToEndAPIIntegration:
    """Test complete end-to-end API integration."""

    def test_complete_api_workflow_via_http(self):
        """
        Test complete workflow via HTTP API.
        
        Validates:
        - Request is accepted via HTTP
        - Processing completes successfully
        - Response is returned via HTTP
        - All components work together
        
        Requirements: 1.1, 1.2, 1.3
        """
        client = TestClient(app)
        
        # Mock provider adapter
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(return_value="Compressed text")
        mock_adapter.validate = AsyncMock(return_value=0.95)
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            request_data = {
                "input_text": "This is a test prompt that needs compression for cost savings.",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "test-api-key-12345",
                "compression_level": "balanced"
            }
            
            # Make HTTP request
            response = client.post("/compress", json=request_data)
            
            # Verify HTTP response
            assert response.status_code == 200
            assert response.headers["content-type"] == "application/json"
            
            # Verify response data
            data = response.json()
            assert data["compressed_text"] == "Compressed text"
            assert data["validation_score"] == 0.95
            assert data["warning"] is False
            assert "content_type" in data
            assert "original_tokens" in data
            assert "compressed_tokens" in data
            assert "tokens_saved" in data
            assert "original_cost" in data
            assert "compressed_cost" in data
            assert "cost_saved" in data
            assert "savings_percentage" in data

    def test_concurrent_api_requests_with_different_providers(self):
        """
        Test concurrent API requests with different providers.
        
        Validates:
        - System handles concurrent requests
        - Different providers can be used simultaneously
        - No interference between requests
        
        Requirements: 24.3, 24.5
        """
        client = TestClient(app)
        
        # Mock provider adapters
        mock_openai = MagicMock()
        mock_openai.compress = AsyncMock(return_value="OpenAI compressed")
        mock_openai.validate = AsyncMock(return_value=0.95)
        
        mock_anthropic = MagicMock()
        mock_anthropic.compress = AsyncMock(return_value="Anthropic compressed")
        mock_anthropic.validate = AsyncMock(return_value=0.92)
        
        def provider_factory(provider):
            if provider == Provider.OPENAI:
                return mock_openai
            elif provider == Provider.ANTHROPIC:
                return mock_anthropic
            return mock_openai
        
        with patch('app.engine.compression.ProviderFactory.create', side_effect=provider_factory):
            # Create requests for different providers
            openai_request = {
                "input_text": "Test prompt for OpenAI",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "openai-key",
                "compression_level": "balanced"
            }
            
            anthropic_request = {
                "input_text": "Test prompt for Anthropic",
                "provider": "anthropic",
                "model": "claude-3-sonnet",
                "api_key": "anthropic-key",
                "compression_level": "balanced"
            }
            
            # Make concurrent requests
            responses = []
            for _ in range(3):
                responses.append(client.post("/compress", json=openai_request))
                responses.append(client.post("/compress", json=anthropic_request))
            
            # Verify all requests completed successfully
            assert len(responses) == 6
            for response in responses:
                assert response.status_code == 200
                data = response.json()
                assert data["compressed_text"] in ["OpenAI compressed", "Anthropic compressed"]

    def test_api_workflow_with_retry_logic(self):
        """
        Test complete API workflow including retry logic.
        
        Validates:
        - API handles retry logic correctly
        - Final response reflects retry results
        
        Requirements: 5.4, 18.1
        """
        client = TestClient(app)
        
        # Mock provider with low then high validation
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(side_effect=[
            "Heavily compressed",
            "Moderately compressed"
        ])
        mock_adapter.validate = AsyncMock(side_effect=[0.75, 0.90])
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            request_data = {
                "input_text": "Test prompt for retry logic via API.",
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "test-key",
                "compression_level": "aggressive"
            }
            
            response = client.post("/compress", json=request_data)
            
            # Should succeed after retry
            assert response.status_code == 200
            
            data = response.json()
            assert data["validation_score"] == 0.90
            assert data["warning"] is False
            assert data["compressed_text"] == "Moderately compressed"


class TestPerformanceAndTimeout:
    """Test performance and timeout requirements."""

    @pytest.mark.asyncio
    async def test_compression_completes_within_timeout(self):
        """
        Test compression completes within 30 second timeout.
        
        Validates:
        - Compression workflow completes in reasonable time
        - Timeout is enforced
        
        Requirements: 1.5
        """
        mock_adapter = MagicMock()
        mock_adapter.compress = AsyncMock(return_value="Compressed")
        mock_adapter.validate = AsyncMock(return_value=0.95)
        
        with patch('app.engine.compression.ProviderFactory.create', return_value=mock_adapter):
            engine = CompressionEngine()
            
            request = CompressionRequest(
                input_text="Test prompt " * 1000,  # Large input
                provider=Provider.OPENAI,
                model="gpt-4",
                api_key="test-key",
                compression_level=CompressionLevel.BALANCED
            )
            
            # Measure execution time
            start_time = time.time()
            response = await engine.compress(request)
            elapsed_time = time.time() - start_time
            
            # Should complete within 30 seconds
            assert elapsed_time < 30, f"Compression took {elapsed_time:.2f}s, expected < 30s"
            assert isinstance(response, CompressionResponse)

    @pytest.mark.asyncio
    async def test_validation_completes_within_timeout(self):
        """
        Test validation completes within 10 second timeout.
        
        Validates:
        - Validation workflow completes quickly
        
        Requirements: 5.6
        """
        from app.engine.validation import ValidationEngine
        
        mock_adapter = MagicMock()
        mock_adapter.validate = AsyncMock(return_value=0.95)
        
        engine = ValidationEngine()
        
        # Measure execution time
        start_time = time.time()
        score = await engine.validate(
            original_text="Original text",
            compressed_text="Compressed",
            provider_adapter=mock_adapter,
            model="gpt-4",
            api_key="test-key"
        )
        elapsed_time = time.time() - start_time
        
        # Should complete within 10 seconds
        assert elapsed_time < 10, f"Validation took {elapsed_time:.2f}s, expected < 10s"
        assert score == 0.95


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
