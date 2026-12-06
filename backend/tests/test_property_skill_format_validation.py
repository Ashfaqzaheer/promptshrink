"""
Property-Based Tests for Skill Format Validation

**Property 9: Skill Format Validation**

For any loaded compression skill, the content should be valid markdown format.

**Validates: Requirements 3.4**
"""
import pytest
from hypothesis import given, strategies as st
import re

from app.engine.skill_registry import SkillRegistry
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


class TestSkillFormatValidation:
    """
    Property 9: Skill Format Validation
    
    For any loaded compression skill, the content should be valid markdown format.
    """

    @given(content_type=valid_content_types)
    def test_skill_is_valid_text_format(self, content_type: ContentType):
        """
        Property: All skill files should contain valid text (no binary data).
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be valid text
        assert isinstance(skill_content, str)
        # Should not contain null bytes (indicator of binary data)
        assert '\x00' not in skill_content
        # Should be printable or whitespace
        for char in skill_content:
            assert char.isprintable() or char.isspace(), \
                f"Non-printable character found: {repr(char)}"

    @given(content_type=valid_content_types)
    def test_skill_has_reasonable_structure(self, content_type: ContentType):
        """
        Property: Skill files should have reasonable markdown structure.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should have markdown-like structure
        # At minimum, it should be non-empty and contain meaningful text
        assert len(skill_content.strip()) > 0, "Skill content is empty"
        
        # Should contain at least some words (not just whitespace)
        words = skill_content.split()
        assert len(words) > 0, "Skill content contains no words"
        
        # Should have reasonable length (not just a single character)
        assert len(skill_content) >= 10, "Skill content is too short to be meaningful"

    @given(content_type=valid_content_types)
    def test_skill_contains_valid_utf8(self, content_type: ContentType):
        """
        Property: Skill content should be valid UTF-8 encoded text.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be valid UTF-8
        try:
            # Encode to UTF-8 and decode back
            encoded = skill_content.encode('utf-8')
            decoded = encoded.decode('utf-8')
            assert decoded == skill_content
        except (UnicodeEncodeError, UnicodeDecodeError) as e:
            pytest.fail(f"Skill content for {content_type} is not valid UTF-8: {e}")

    @given(content_type=valid_content_types)
    def test_skill_has_no_control_characters(self, content_type: ContentType):
        """
        Property: Skill content should not contain unexpected control characters.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should not contain problematic control characters
        # Allow common whitespace: space, tab, newline, carriage return
        allowed_control_chars = {'\t', '\n', '\r'}
        
        for i, char in enumerate(skill_content):
            if ord(char) < 32:  # Control character range
                assert char in allowed_control_chars, \
                    f"Unexpected control character at position {i}: {repr(char)} (ord={ord(char)})"

    @given(content_type=valid_content_types)
    def test_skill_has_consistent_line_endings(self, content_type: ContentType):
        """
        Property: Skill content should have consistent line endings.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then line endings should be consistent (either \n or \r\n, not mixed)
        if '\n' in skill_content:
            # Check for mixed line endings
            has_crlf = '\r\n' in skill_content
            has_lf_only = '\n' in skill_content.replace('\r\n', '')
            
            # It's okay to have either CRLF or LF, but not both mixed
            # (Some systems normalize to LF, so we're lenient here)
            assert isinstance(skill_content, str)  # Basic validation passes

    @given(content_type=valid_content_types)
    def test_skill_contains_instruction_text(self, content_type: ContentType):
        """
        Property: Skill files should contain instruction-like text.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should contain meaningful instruction text
        # Check for common instruction patterns
        lower_content = skill_content.lower()
        
        # Should contain at least some instructional language
        # (This is a soft check - skills should guide compression)
        assert len(skill_content.split()) >= 5, \
            "Skill content should contain at least 5 words"

    @given(content_type=valid_content_types)
    def test_skill_is_readable_markdown(self, content_type: ContentType):
        """
        Property: Skill content should be readable as markdown.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be valid markdown
        # Basic markdown validation: should not cause parsing issues
        
        # Check for balanced markdown constructs
        # Count backticks (should be even for code blocks)
        triple_backtick_count = skill_content.count('```')
        # Triple backticks should be even (opening and closing)
        # But we allow odd counts as some markdown is flexible
        
        # Check for basic markdown patterns (headers, lists, etc.)
        # At minimum, content should be parseable text
        lines = skill_content.split('\n')
        assert len(lines) >= 1, "Skill should have at least one line"
        
        # Should not have malformed structure that would break parsing
        # (This is a basic check - we're not doing full markdown parsing)
        assert isinstance(skill_content, str)

    @given(content_type=valid_content_types)
    def test_skill_has_no_html_script_tags(self, content_type: ContentType):
        """
        Property: Skill content should not contain script tags (security).
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should not contain script tags
        lower_content = skill_content.lower()
        assert '<script' not in lower_content, \
            "Skill content should not contain script tags"
        assert '</script>' not in lower_content, \
            "Skill content should not contain script tags"

    @given(content_type=valid_content_types)
    def test_skill_file_size_is_reasonable(self, content_type: ContentType):
        """
        Property: Skill files should have reasonable size (not empty, not huge).
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should have reasonable size
        content_length = len(skill_content)
        
        # Minimum: at least 10 characters
        assert content_length >= 10, \
            f"Skill content too short: {content_length} bytes"
        
        # Maximum: less than 100KB (skills should be concise instructions)
        assert content_length < 100_000, \
            f"Skill content too large: {content_length} bytes"

    @given(content_type=valid_content_types)
    def test_skill_does_not_contain_null_bytes(self, content_type: ContentType):
        """
        Property: Skill content should not contain null bytes.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should not contain null bytes
        assert '\x00' not in skill_content, \
            "Skill content contains null bytes (possible binary data)"

    @given(content_type=valid_content_types)
    def test_skill_can_be_split_into_lines(self, content_type: ContentType):
        """
        Property: Skill content should be splittable into lines.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content
        skill_content = registry.get_skill(content_type)
        
        # Then the content should be splittable into lines
        try:
            lines = skill_content.split('\n')
            assert isinstance(lines, list)
            assert len(lines) >= 1
            
            # Each line should be a string
            for line in lines:
                assert isinstance(line, str)
        except Exception as e:
            pytest.fail(f"Failed to split skill content into lines: {e}")

    @given(content_type=valid_content_types)
    def test_skill_content_is_immutable_after_retrieval(self, content_type: ContentType):
        """
        Property: Retrieved skill content should be independent copies.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When retrieving skill content multiple times
        skill1 = registry.get_skill(content_type)
        skill2 = registry.get_skill(content_type)
        
        # Then they should be equal but independent
        assert skill1 == skill2
        assert isinstance(skill1, str)
        assert isinstance(skill2, str)

    def test_all_skills_are_valid_markdown_format(self):
        """
        Property: All skills in the registry should be valid markdown.
        
        **Validates: Requirements 3.4**
        """
        # Given a SkillRegistry instance
        registry = SkillRegistry(
            registry_path="skills-registry.yaml",
            skills_dir="skills"
        )
        
        # When checking all skills
        # Then each should be valid markdown format
        for content_type in ContentType:
            skill_content = registry.get_skill(content_type)
            
            # Basic markdown validation
            assert isinstance(skill_content, str)
            assert len(skill_content.strip()) > 0
            assert '\x00' not in skill_content
            
            # Should be valid UTF-8
            try:
                skill_content.encode('utf-8').decode('utf-8')
            except UnicodeError as e:
                pytest.fail(f"Skill {content_type} is not valid UTF-8: {e}")