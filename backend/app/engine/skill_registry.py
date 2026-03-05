"""
Skill Registry for managing compression skills.
"""
import yaml
import logging
from pathlib import Path
from typing import Dict, Optional

from app.models import ContentType


logger = logging.getLogger(__name__)


class SkillNotFoundError(Exception):
    """Raised when a skill file is not found."""
    pass


class SkillRegistry:
    """Manages and loads compression skills from markdown files."""
    
    def __init__(self, registry_path: str = "skills-registry.yaml", skills_dir: str = "skills"):
        """
        Initialize Skill Registry from YAML configuration.
        
        Args:
            registry_path: Path to the YAML registry configuration file
            skills_dir: Directory containing skill markdown files
        """
        self.registry_path = Path(registry_path)
        self.skills_dir = Path(skills_dir)
        self.registry: Dict[str, str] = {}
        self._load_registry()
    
    def _load_registry(self) -> None:
        """Load skill registry from YAML configuration file."""
        try:
            with open(self.registry_path, 'r') as f:
                self.registry = yaml.safe_load(f)
            
            if not isinstance(self.registry, dict):
                raise ValueError(f"Registry file must contain a dictionary mapping")
            
            # Validate that all referenced skill files exist
            for content_type, skill_path in self.registry.items():
                skill_file = Path(skill_path)
                if not skill_file.exists():
                    logger.warning(
                        f"Skill file not found for content type '{content_type}': {skill_path}"
                    )
            
            logger.info(f"Loaded skill registry with {len(self.registry)} skills")
            
        except FileNotFoundError:
            logger.error(f"Registry configuration not found at {self.registry_path}")
            raise FileNotFoundError(
                f"Skill registry configuration not found at {self.registry_path}"
            )
        except yaml.YAMLError as e:
            logger.error(f"Invalid YAML in registry configuration: {e}")
            raise ValueError(f"Invalid YAML in skill registry: {e}")
    
    def get_skill(self, content_type: ContentType) -> str:
        """
        Retrieve compression skill instructions for a content type.
        
        Args:
            content_type: Detected content type
            
        Returns:
            Markdown content of compression skill
            
        Raises:
            SkillNotFoundError: When skill file is missing or not configured
        """
        # Convert ContentType enum to string key
        content_type_key = content_type.value
        
        # Check if content type is in registry
        if content_type_key not in self.registry:
            raise SkillNotFoundError(
                f"No skill configured for content type: {content_type_key}"
            )
        
        skill_path = Path(self.registry[content_type_key])
        
        # Check if skill file exists
        if not skill_path.exists():
            raise SkillNotFoundError(
                f"Skill file not found: {skill_path}"
            )
        
        # Read and return skill content
        try:
            with open(skill_path, 'r', encoding='utf-8') as f:
                skill_content = f.read()
            
            logger.debug(f"Loaded skill for content type: {content_type_key}")
            return skill_content
            
        except Exception as e:
            logger.error(f"Error reading skill file {skill_path}: {e}")
            raise SkillNotFoundError(
                f"Error reading skill file {skill_path}: {e}"
            )
    
    async def reload(self) -> None:
        """Hot-reload skills without restart."""
        logger.info("Reloading skill registry")
        self._load_registry()
        logger.info("Skill registry reloaded successfully")
