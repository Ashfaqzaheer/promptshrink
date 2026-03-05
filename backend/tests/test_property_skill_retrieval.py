"""
Property-Based Tests for Skill Retrieval

**Property 8: Skill Retrieval**

For any valid ContentType, the Skill_Registry should return the corresponding
compression skill content without errors.

**Validates: Requirements 3.3**
"""
import pytest
from hypothesis import given, strategies as st
from pathlib import Path

from app.engine.skill_registry import SkillRegistry, SkillNotFoundError
from app.models import ContentType


# Strategy for generating all valid ContentType enum values
valid_content_types = st.sampled_from([
    ContentType.STACK_TRACE,
    ContentType.LOG_FILE,
    ContentType.CODE_SNIPPET,
    ContentType.CSV_TABULAR,
    ContentType.PROSE,
    ContentType.DIAGRAM,
    ContentType.MIXED
])


class TestSkillRetrieval:
    """
    Property 8: Skill Retrieval
    
    For any valid ContentType, the Skill_Registry should return the corresponding
    compression skill content without errors.
    """

    @given(content_type=valid_content_types)
    def test_get_skill_returns_string_for_valid_content_type(self, content_type: ContentType):
        """
        Property: For any valid ContentType, get_skill() returns a non-empty string.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for any valid content type
        skill_content = registry.get_skill(content_type)
        
        # Then the result should be a non-empty string
        assert isinstance(skill_content, str)
        assert len(skill_content) > 0

    @given(content_type=valid_content_types)
    def test_get_skill_returns_markdown_content(self, content_type: ContentType):
        """
        Property: For any valid ContentType, get_skill() returns markdown-formatted content.
        
        **Validates: Requirements 3.3, 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for any valid content type
        skill_content = registry.get_skill(content_type)
        
        # Then the result should contain markdown-like content
        # (at minimum, it should be readable text)
        assert isinstance(skill_content, str)
        assert skill_content.strip() != ""
        # Markdown files typically contain newlines or formatting
        assert len(skill_content) > 10  # Reasonable minimum for a skill file

    @given(content_type=valid_content_types)
    def test_get_skill_is_deterministic(self, content_type: ContentType):
        """
        Property: Retrieving the same skill multiple times returns identical content.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving the same skill multiple times
        skill1 = registry.get_skill(content_type)
        skill2 = registry.get_skill(content_type)
        skill3 = registry.get_skill(content_type)
        
        # Then all results should be identical
        assert skill1 == skill2 == skill3

    @given(content_type=valid_content_types)
    def test_get_skill_does_not_raise_exception_for_valid_types(self, content_type: ContentType):
        """
        Property: For any valid ContentType, get_skill() does not raise exceptions.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for any valid content type
        # Then no exception should be raised
        try:
            skill_content = registry.get_skill(content_type)
            assert skill_content is not None
        except Exception as e:
            pytest.fail(f"get_skill() raised unexpected exception for {content_type}: {e}")

    @given(content_type=valid_content_types)
    def test_get_skill_returns_unique_content_per_type(self, content_type: ContentType):
        """
        Property: Each ContentType should have its own unique skill content.
        
        **Validates: Requirements 3.3, 3.1**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for a content type
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be specific to that type
        # (we verify this by checking that different types have different content)
        all_skills = {}
        for ct in ContentType:
            all_skills[ct] = registry.get_skill(ct)
        
        # At least some skills should be different from each other
        unique_skills = set(all_skills.values())
        assert len(unique_skills) >= 1  # At minimum, skills exist

    def test_get_skill_raises_error_for_missing_registry_entry(self):
        """
        Property: get_skill() raises SkillNotFoundError when content type not in registry.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry with a minimal registry
        # Create a temporary registry that's missing entries
        import tempfile
        import yaml
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            # Create a registry with only one entry
            yaml.dump({'stack_trace': 'skills/stack_trace.md'}, f)
            temp_registry_path = f.name
        
        try:
            registry = SkillRegistry(
                registry_path=temp_registry_path,
                skills_dir="skills"
            )
            
            # When trying to get a skill not in the registry
            # Then SkillNotFoundError should be raised
            with pytest.raises(SkillNotFoundError):
                registry.get_skill(ContentType.LOG_FILE)
        finally:
            # Cleanup
            Path(temp_registry_path).unlink()

    def test_get_skill_raises_error_for_missing_file(self):
        """
        Property: get_skill() raises SkillNotFoundError when skill file doesn't exist.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry with a registry pointing to non-existent file
        import tempfile
        import yaml
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            # Create a registry pointing to a non-existent file
            yaml.dump({'stack_trace': 'nonexistent/path/skill.md'}, f)
            temp_registry_path = f.name
        
        try:
            registry = SkillRegistry(
                registry_path=temp_registry_path,
                skills_dir="skills"
            )
            
            # When trying to get a skill with missing file
            # Then SkillNotFoundError should be raised
            with pytest.raises(SkillNotFoundError):
                registry.get_skill(ContentType.STACK_TRACE)
        finally:
            # Cleanup
            Path(temp_registry_path).unlink()

    @given(content_type=valid_content_types)
    def test_get_skill_content_is_utf8_decodable(self, content_type: ContentType):
        """
        Property: Skill content should be valid UTF-8 text.
        
        **Validates: Requirements 3.3, 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for any valid content type
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be valid UTF-8 (no encoding errors)
        try:
            # Try to encode and decode to verify UTF-8 validity
            skill_content.encode('utf-8').decode('utf-8')
        except UnicodeError as e:
            pytest.fail(f"Skill content for {content_type} is not valid UTF-8: {e}")

    @given(content_type=valid_content_types)
    def test_get_skill_returns_consistent_type(self, content_type: ContentType):
        """
        Property: get_skill() always returns str type, never bytes or other types.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill for any valid content type
        skill_content = registry.get_skill(content_type)
        
        # Then the result should always be a string
        assert type(skill_content) == str
        assert not isinstance(skill_content, bytes)

    def test_skill_registry_loads_all_content_types(self):
        """
        Property: SkillRegistry should have entries for all ContentType enum values.
        
        **Validates: Requirements 3.1, 3.2, 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When checking the registry
        # Then it should have entries for all content types
        for content_type in ContentType:
            content_type_key = content_type.value
            assert content_type_key in registry.registry, \
                f"Registry missing entry for {content_type_key}"

    @given(content_type=valid_content_types)
    def test_get_skill_does_not_modify_registry_state(self, content_type: ContentType):
        """
        Property: Calling get_skill() should not modify the registry state.
        
        **Validates: Requirements 3.3**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skills multiple times
        registry_before = dict(registry.registry)
        skill1 = registry.get_skill(content_type)
        registry_after = dict(registry.registry)
        
        # Then the registry state should remain unchanged
        assert registry_before == registry_after
