"""
Unit tests for Skill Registry.

Tests cover:
- Loading from YAML configuration
- Missing skill file handling
- Hot-reload functionality
"""
import pytest
import tempfile
import yaml
from pathlib import Path
from unittest.mock import patch, mock_open

from app.engine.skill_registry import SkillRegistry, SkillNotFoundError
from app.models import ContentType


class TestSkillRegistryLoading:
    """Test loading from YAML configuration."""
    
    def test_load_valid_registry(self, tmp_path):
        """Test loading a valid YAML registry configuration."""
        # Create temporary skills directory
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        
        # Create skill files
        (skills_dir / "stack_trace.md").write_text("# Stack Trace Skill")
        (skills_dir / "prose.md").write_text("# Prose Skill")
        
        # Create registry YAML
        registry_file = tmp_path / "registry.yaml"
        registry_data = {
            "stack_trace": str(skills_dir / "stack_trace.md"),
            "prose": str(skills_dir / "prose.md")
        }
        registry_file.write_text(yaml.dump(registry_data))
        
        # Initialize registry
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Verify registry loaded correctly
        assert len(registry.registry) == 2
        assert "stack_trace" in registry.registry
        assert "prose" in registry.registry
    
    def test_load_registry_with_missing_files_logs_warning(self, tmp_path, caplog):
        """Test that missing skill files are logged as warnings but don't prevent loading."""
        # Create registry YAML with non-existent file
        registry_file = tmp_path / "registry.yaml"
        registry_data = {
            "stack_trace": "nonexistent/stack_trace.md",
            "prose": "nonexistent/prose.md"
        }
        registry_file.write_text(yaml.dump(registry_data))
        
        # Initialize registry (should succeed but log warnings)
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(tmp_path)
        )
        
        # Verify registry loaded
        assert len(registry.registry) == 2
        
        # Verify warnings were logged
        assert "Skill file not found" in caplog.text
        assert "stack_trace" in caplog.text
    
    def test_load_nonexistent_registry_file(self, tmp_path):
        """Test that loading a non-existent registry file raises FileNotFoundError."""
        nonexistent_path = tmp_path / "nonexistent.yaml"
        
        with pytest.raises(FileNotFoundError) as exc_info:
            SkillRegistry(
                registry_path=str(nonexistent_path),
                skills_dir=str(tmp_path)
            )
        
        assert "Skill registry configuration not found" in str(exc_info.value)
    
    def test_load_invalid_yaml(self, tmp_path):
        """Test that invalid YAML raises ValueError."""
        # Create invalid YAML file
        registry_file = tmp_path / "registry.yaml"
        registry_file.write_text("invalid: yaml: content: [")
        
        with pytest.raises(ValueError) as exc_info:
            SkillRegistry(
                registry_path=str(registry_file),
                skills_dir=str(tmp_path)
            )
        
        assert "Invalid YAML in skill registry" in str(exc_info.value)
    
    def test_load_non_dict_yaml(self, tmp_path):
        """Test that YAML containing non-dict raises ValueError."""
        # Create YAML with list instead of dict
        registry_file = tmp_path / "registry.yaml"
        registry_file.write_text("- item1\n- item2")
        
        with pytest.raises(ValueError) as exc_info:
            SkillRegistry(
                registry_path=str(registry_file),
                skills_dir=str(tmp_path)
            )
        
        assert "Registry file must contain a dictionary mapping" in str(exc_info.value)


class TestSkillRetrieval:
    """Test skill retrieval and missing file handling."""
    
    def test_get_existing_skill(self, tmp_path):
        """Test retrieving an existing skill."""
        # Create skills directory and file
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_content = "# Stack Trace Compression\n\nRemove duplicate frames."
        (skills_dir / "stack_trace.md").write_text(skill_content)
        
        # Create registry
        registry_file = tmp_path / "registry.yaml"
        registry_data = {"stack_trace": str(skills_dir / "stack_trace.md")}
        registry_file.write_text(yaml.dump(registry_data))
        
        # Initialize and retrieve skill
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        result = registry.get_skill(ContentType.STACK_TRACE)
        assert result == skill_content
    
    def test_get_skill_not_in_registry(self, tmp_path):
        """Test retrieving a skill not configured in registry."""
        # Create empty registry
        registry_file = tmp_path / "registry.yaml"
        registry_file.write_text(yaml.dump({}))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(tmp_path)
        )
        
        with pytest.raises(SkillNotFoundError) as exc_info:
            registry.get_skill(ContentType.STACK_TRACE)
        
        assert "No skill configured for content type: stack_trace" in str(exc_info.value)
    
    def test_get_skill_file_missing(self, tmp_path):
        """Test retrieving a skill when the file doesn't exist."""
        # Create registry pointing to non-existent file
        registry_file = tmp_path / "registry.yaml"
        nonexistent_path = tmp_path / "nonexistent.md"
        registry_data = {"stack_trace": str(nonexistent_path)}
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(tmp_path)
        )
        
        with pytest.raises(SkillNotFoundError) as exc_info:
            registry.get_skill(ContentType.STACK_TRACE)
        
        assert "Skill file not found" in str(exc_info.value)
    
    def test_get_skill_file_read_error(self, tmp_path):
        """Test handling of file read errors."""
        # Create skills directory and file
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_file = skills_dir / "stack_trace.md"
        skill_file.write_text("# Stack Trace Skill")
        
        # Create registry
        registry_file = tmp_path / "registry.yaml"
        registry_data = {"stack_trace": str(skill_file)}
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Mock file open to raise an exception
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            with pytest.raises(SkillNotFoundError) as exc_info:
                registry.get_skill(ContentType.STACK_TRACE)
            
            assert "Error reading skill file" in str(exc_info.value)
    
    def test_get_all_content_types(self, tmp_path):
        """Test retrieving skills for all content types."""
        # Create skills directory
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        
        # Create all skill files
        content_types = [
            "stack_trace", "log_file", "code_snippet",
            "csv_tabular", "prose", "diagram", "mixed"
        ]
        registry_data = {}
        
        for ct in content_types:
            skill_file = skills_dir / f"{ct}.md"
            skill_file.write_text(f"# {ct.replace('_', ' ').title()} Skill")
            registry_data[ct] = str(skill_file)
        
        # Create registry
        registry_file = tmp_path / "registry.yaml"
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Test retrieving each content type
        content_type_enums = [
            ContentType.STACK_TRACE, ContentType.LOG_FILE, ContentType.CODE_SNIPPET,
            ContentType.CSV_TABULAR, ContentType.PROSE, ContentType.DIAGRAM,
            ContentType.MIXED
        ]
        
        for ct_enum in content_type_enums:
            skill = registry.get_skill(ct_enum)
            assert skill is not None
            assert len(skill) > 0


class TestHotReload:
    """Test hot-reload functionality."""
    
    def test_reload_updates_registry(self, tmp_path):
        """Test that reload updates the registry with new configuration."""
        # Create initial registry
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        (skills_dir / "stack_trace.md").write_text("# Original Skill")
        
        registry_file = tmp_path / "registry.yaml"
        registry_data = {"stack_trace": str(skills_dir / "stack_trace.md")}
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Verify initial state
        assert len(registry.registry) == 1
        assert "stack_trace" in registry.registry
        
        # Update registry file with new content type
        (skills_dir / "prose.md").write_text("# Prose Skill")
        registry_data["prose"] = str(skills_dir / "prose.md")
        registry_file.write_text(yaml.dump(registry_data))
        
        # Reload (call _load_registry directly for synchronous testing)
        registry._load_registry()
        
        # Verify updated state
        assert len(registry.registry) == 2
        assert "stack_trace" in registry.registry
        assert "prose" in registry.registry
    
    def test_reload_updates_skill_content(self, tmp_path):
        """Test that reload picks up changes to skill file content."""
        # Create initial skill
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_file = skills_dir / "stack_trace.md"
        skill_file.write_text("# Original Content")
        
        registry_file = tmp_path / "registry.yaml"
        registry_data = {"stack_trace": str(skill_file)}
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Get initial skill content
        original_skill = registry.get_skill(ContentType.STACK_TRACE)
        assert original_skill == "# Original Content"
        
        # Update skill file
        skill_file.write_text("# Updated Content")
        
        # Reload (call _load_registry directly for synchronous testing)
        registry._load_registry()
        
        # Get updated skill content
        updated_skill = registry.get_skill(ContentType.STACK_TRACE)
        assert updated_skill == "# Updated Content"
    
    def test_reload_handles_removed_skills(self, tmp_path, caplog):
        """Test that reload handles removed skills gracefully."""
        # Create initial registry with two skills
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        (skills_dir / "stack_trace.md").write_text("# Stack Trace")
        (skills_dir / "prose.md").write_text("# Prose")
        
        registry_file = tmp_path / "registry.yaml"
        registry_data = {
            "stack_trace": str(skills_dir / "stack_trace.md"),
            "prose": str(skills_dir / "prose.md")
        }
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        assert len(registry.registry) == 2
        
        # Remove prose skill file and update registry
        (skills_dir / "prose.md").unlink()
        registry_data = {"stack_trace": str(skills_dir / "stack_trace.md")}
        registry_file.write_text(yaml.dump(registry_data))
        
        # Reload (call _load_registry directly for synchronous testing)
        registry._load_registry()
        
        # Verify registry updated
        assert len(registry.registry) == 1
        assert "stack_trace" in registry.registry
        assert "prose" not in registry.registry
    
    def test_reload_with_invalid_yaml_preserves_old_state(self, tmp_path):
        """Test that reload with invalid YAML raises error and preserves old state."""
        # Create initial valid registry
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        (skills_dir / "stack_trace.md").write_text("# Stack Trace")
        
        registry_file = tmp_path / "registry.yaml"
        registry_data = {"stack_trace": str(skills_dir / "stack_trace.md")}
        registry_file.write_text(yaml.dump(registry_data))
        
        registry = SkillRegistry(
            registry_path=str(registry_file),
            skills_dir=str(skills_dir)
        )
        
        # Verify initial state
        assert len(registry.registry) == 1
        
        # Corrupt the YAML file
        registry_file.write_text("invalid: yaml: [")
        
        # Attempt reload (should raise error)
        with pytest.raises(ValueError):
            registry._load_registry()
        
        # Verify old state is preserved (registry object still has old data)
        # Note: In current implementation, reload calls _load_registry which
        # will raise before updating self.registry, so old state is preserved
        assert len(registry.registry) == 1
        assert "stack_trace" in registry.registry
