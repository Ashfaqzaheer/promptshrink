"""
Tests for Configuration Hot-Reload Functionality

Tests that pricing and skills can be reloaded without restarting the application.
"""
import asyncio
import json
import pytest
import tempfile
import shutil
from pathlib import Path

from app.engine.token_engine import TokenEngine
from app.engine.skill_registry import SkillRegistry
from app.models import ContentType


class TestPricingHotReload:
    """Tests for pricing configuration hot-reload."""

    @pytest.mark.asyncio
    async def test_reload_pricing_updates_data(self):
        """
        Test that reload_pricing() updates pricing data.
        
        Validates:
        - Pricing data can be reloaded
        - Updated pricing is reflected in calculations
        """
        # Create a temporary pricing config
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
            # Initialize token engine with temp config
            engine = TokenEngine(pricing_config_path=temp_path)
            
            # Calculate initial cost
            initial_cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert initial_cost == 0.03, f"Expected initial cost 0.03, got {initial_cost}"
            
            # Update the pricing config file
            updated_pricing = {
                "openai": {
                    "gpt-4": {
                        "input_cost_per_1k_tokens": 0.05,  # Changed from 0.03
                        "output_cost_per_1k_tokens": 0.06
                    }
                }
            }
            with open(temp_path, 'w') as f:
                json.dump(updated_pricing, f)
            
            # Reload pricing
            await engine.reload_pricing()
            
            # Calculate cost with updated pricing
            updated_cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert updated_cost == 0.05, f"Expected updated cost 0.05, got {updated_cost}"
            
        finally:
            # Clean up temp file
            Path(temp_path).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_reload_pricing_handles_invalid_json(self):
        """
        Test that reload_pricing() handles invalid JSON gracefully.
        
        Validates:
        - Invalid JSON raises appropriate error
        - Original pricing data is preserved on error
        """
        # Create a temporary pricing config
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
            
            # Verify initial state works
            initial_cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert initial_cost == 0.03
            
            # Write invalid JSON to config file
            with open(temp_path, 'w') as f:
                f.write("{ invalid json }")
            
            # Attempt to reload should raise error
            with pytest.raises(ValueError, match="Invalid JSON"):
                await engine.reload_pricing()
            
            # Original pricing should still work (data preserved)
            cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert cost == 0.03, "Original pricing should be preserved after failed reload"
            
        finally:
            Path(temp_path).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_reload_pricing_adds_new_models(self):
        """
        Test that reload_pricing() can add new models.
        
        Validates:
        - New models can be added via hot-reload
        - New models are immediately available
        """
        # Create a temporary pricing config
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
            
            # Verify new model doesn't exist yet
            with pytest.raises(ValueError, match="Pricing not available for model"):
                engine.calculate_cost(1000, "gpt-4-turbo", "openai", is_input=True)
            
            # Add new model to config
            updated_pricing = {
                "openai": {
                    "gpt-4": {
                        "input_cost_per_1k_tokens": 0.03,
                        "output_cost_per_1k_tokens": 0.06
                    },
                    "gpt-4-turbo": {
                        "input_cost_per_1k_tokens": 0.01,
                        "output_cost_per_1k_tokens": 0.03
                    }
                }
            }
            with open(temp_path, 'w') as f:
                json.dump(updated_pricing, f)
            
            # Reload pricing
            await engine.reload_pricing()
            
            # New model should now be available
            cost = engine.calculate_cost(1000, "gpt-4-turbo", "openai", is_input=True)
            assert cost == 0.01, f"Expected cost 0.01 for new model, got {cost}"
            
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestSkillsHotReload:
    """Tests for skills hot-reload."""

    @pytest.mark.asyncio
    async def test_reload_skills_updates_registry(self):
        """
        Test that reload() updates skill registry.
        
        Validates:
        - Skills can be reloaded
        - Updated skills are reflected in get_skill()
        """
        # Create temporary skills directory and registry
        temp_dir = tempfile.mkdtemp()
        skills_dir = Path(temp_dir) / "skills"
        skills_dir.mkdir()
        registry_path = Path(temp_dir) / "skills-registry.yaml"
        
        try:
            # Create initial skill file
            skill_file = skills_dir / "prose.md"
            skill_file.write_text("# Initial Prose Skill\nCompress prose text.")
            
            # Create initial registry with absolute path
            prose_path = str(skill_file.relative_to(temp_dir))
            registry_path.write_text(f"prose: {prose_path}\n")
            
            # Change to temp directory for registry initialization
            import os
            original_cwd = os.getcwd()
            os.chdir(temp_dir)
            
            try:
                # Initialize skill registry
                registry = SkillRegistry(
                    registry_path=str(registry_path.name),
                    skills_dir=str(skills_dir.name)
                )
                
                # Get initial skill content
                initial_skill = registry.get_skill(ContentType.PROSE)
                assert "Initial Prose Skill" in initial_skill
                
                # Update skill file
                skill_file.write_text("# Updated Prose Skill\nCompress prose text better.")
                
                # Reload skills
                await registry.reload()
                
                # Get updated skill content
                updated_skill = registry.get_skill(ContentType.PROSE)
                assert "Updated Prose Skill" in updated_skill
                assert "Initial Prose Skill" not in updated_skill
            finally:
                os.chdir(original_cwd)
            
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_reload_skills_adds_new_content_types(self):
        """
        Test that reload() can add new content types.
        
        Validates:
        - New content types can be added via hot-reload
        - New content types are immediately available
        """
        # Create temporary skills directory and registry
        temp_dir = tempfile.mkdtemp()
        skills_dir = Path(temp_dir) / "skills"
        skills_dir.mkdir()
        registry_path = Path(temp_dir) / "skills-registry.yaml"
        
        try:
            # Create prose skill file
            prose_file = skills_dir / "prose.md"
            prose_file.write_text("# Prose Skill\nCompress prose.")
            
            # Create initial registry with only prose
            prose_path = str(prose_file.relative_to(temp_dir))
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
                
                # Verify code_snippet doesn't exist yet
                from app.engine.skill_registry import SkillNotFoundError
                with pytest.raises(SkillNotFoundError):
                    registry.get_skill(ContentType.CODE_SNIPPET)
                
                # Create new skill file
                code_file = skills_dir / "code_snippet.md"
                code_file.write_text("# Code Snippet Skill\nCompress code.")
                
                # Add new content type to registry
                code_path = str(code_file.relative_to(temp_dir))
                registry_path.write_text(
                    f"prose: {prose_path}\n"
                    f"code_snippet: {code_path}\n"
                )
                
                # Reload skills
                await registry.reload()
                
                # New content type should now be available
                code_skill = registry.get_skill(ContentType.CODE_SNIPPET)
                assert "Code Snippet Skill" in code_skill
            finally:
                os.chdir(original_cwd)
            
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_reload_skills_handles_missing_files(self):
        """
        Test that reload() handles missing skill files gracefully.
        
        Validates:
        - Missing skill files are logged as warnings
        - Registry still loads successfully
        - Available skills remain accessible
        """
        # Create temporary skills directory and registry
        temp_dir = tempfile.mkdtemp()
        skills_dir = Path(temp_dir) / "skills"
        skills_dir.mkdir()
        registry_path = Path(temp_dir) / "skills-registry.yaml"
        
        try:
            # Create only prose skill file
            prose_file = skills_dir / "prose.md"
            prose_file.write_text("# Prose Skill\nCompress prose.")
            
            # Create registry with one existing and one missing skill
            prose_path = str(prose_file.relative_to(temp_dir))
            registry_path.write_text(
                f"prose: {prose_path}\n"
                f"missing: skills/missing.md\n"
            )
            
            # Change to temp directory
            import os
            original_cwd = os.getcwd()
            os.chdir(temp_dir)
            
            try:
                # Initialize skill registry (should log warning but not fail)
                registry = SkillRegistry(
                    registry_path=str(registry_path.name),
                    skills_dir=str(skills_dir.name)
                )
                
                # Existing skill should be accessible
                prose_skill = registry.get_skill(ContentType.PROSE)
                assert "Prose Skill" in prose_skill
                
                # Reload should also handle missing files
                await registry.reload()
                
                # Existing skill should still be accessible
                prose_skill = registry.get_skill(ContentType.PROSE)
                assert "Prose Skill" in prose_skill
            finally:
                os.chdir(original_cwd)
            
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_reload_skills_handles_invalid_yaml(self):
        """
        Test that reload() handles invalid YAML gracefully.
        
        Validates:
        - Invalid YAML raises appropriate error
        - Original registry data is preserved on error
        """
        # Create temporary skills directory and registry
        temp_dir = tempfile.mkdtemp()
        skills_dir = Path(temp_dir) / "skills"
        skills_dir.mkdir()
        registry_path = Path(temp_dir) / "skills-registry.yaml"
        
        try:
            # Create skill file
            prose_file = skills_dir / "prose.md"
            prose_file.write_text("# Prose Skill\nCompress prose.")
            
            # Create initial valid registry
            prose_path = str(prose_file.relative_to(temp_dir))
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
                
                # Verify initial state works
                initial_skill = registry.get_skill(ContentType.PROSE)
                assert "Prose Skill" in initial_skill
                
                # Write invalid YAML to registry
                registry_path.write_text("invalid: yaml: content: [")
                
                # Attempt to reload should raise error
                with pytest.raises(ValueError, match="Invalid YAML"):
                    await registry.reload()
                
                # Original registry should still work (data preserved)
                skill = registry.get_skill(ContentType.PROSE)
                assert "Prose Skill" in skill, "Original registry should be preserved after failed reload"
            finally:
                os.chdir(original_cwd)
            
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)


class TestHotReloadIntegration:
    """Integration tests for hot-reload functionality."""

    @pytest.mark.asyncio
    async def test_concurrent_reloads(self):
        """
        Test that multiple concurrent reloads don't cause issues.
        
        Validates:
        - Multiple reload operations can run concurrently
        - No race conditions or data corruption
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
            assert cost == 0.03, "Engine should still work after concurrent reloads"
            
        finally:
            Path(temp_path).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_reload_during_active_use(self):
        """
        Test that reload doesn't interfere with active operations.
        
        Validates:
        - Reload can happen while engine is being used
        - Active operations complete successfully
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
            
            # Simulate active use with concurrent reload
            async def use_engine():
                for _ in range(5):
                    cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
                    assert cost > 0, "Cost calculation should succeed"
                    await asyncio.sleep(0.01)
            
            async def reload_engine():
                await asyncio.sleep(0.02)
                await engine.reload_pricing()
            
            # Run both concurrently
            await asyncio.gather(use_engine(), reload_engine())
            
            # Verify engine still works
            cost = engine.calculate_cost(1000, "gpt-4", "openai", is_input=True)
            assert cost == 0.03
            
        finally:
            Path(temp_path).unlink(missing_ok=True)
