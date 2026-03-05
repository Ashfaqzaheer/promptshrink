"""
Pydantic Data Models for PromptShrink API
"""
from enum import Enum
from pydantic import BaseModel, Field


class Provider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    GROQ = "groq"
    LOCAL = "local"


class CompressionLevel(str, Enum):
    """Compression intensity levels."""
    LIGHT = "light"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class ContentType(str, Enum):
    """Detected content types."""
    STACK_TRACE = "stack_trace"
    LOG_FILE = "log_file"
    CODE_SNIPPET = "code_snippet"
    CSV_TABULAR = "csv_tabular"
    PROSE = "prose"
    DIAGRAM = "diagram"
    MIXED = "mixed"


class CompressionRequest(BaseModel):
    """Request model for compression endpoint."""
    input_text: str = Field(..., min_length=1, description="Text to compress")
    provider: Provider = Field(..., description="LLM provider")
    model: str = Field(..., min_length=1, description="Model identifier")
    api_key: str = Field(default="", description="Provider API key (not required for local provider)")
    compression_level: CompressionLevel = Field(
        default=CompressionLevel.BALANCED,
        description="Compression intensity"
    )


class CompressionResponse(BaseModel):
    """Response model for successful compression."""
    compressed_text: str = Field(..., description="Compressed output")
    original_tokens: int = Field(..., ge=0, description="Original token count")
    compressed_tokens: int = Field(..., ge=0, description="Compressed token count")
    tokens_saved: int = Field(..., description="Tokens reduced")
    original_cost: float = Field(..., ge=0.0, description="Original cost in USD")
    compressed_cost: float = Field(..., ge=0.0, description="Compressed cost in USD")
    cost_saved: float = Field(..., description="Cost reduction in USD")
    savings_percentage: float = Field(..., ge=0.0, le=100.0, description="Percentage saved")
    content_type: ContentType = Field(..., description="Detected content type")
    validation_score: float = Field(..., ge=0.0, le=1.0, description="Semantic preservation score")
    warning: bool = Field(default=False, description="True if validation score < 0.85")


class ErrorResponse(BaseModel):
    """Response model for errors."""
    error_message: str = Field(..., description="Human-readable error message")
    status_code: int = Field(..., description="HTTP status code")


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    status: str = Field(default="healthy", description="Service health status")


class ConnectionValidationRequest(BaseModel):
    """Request model for connection validation endpoint."""
    provider: Provider = Field(..., description="LLM provider to test")
    model: str = Field(..., min_length=1, description="Model identifier")
    api_key: str = Field(default="", description="Provider API key (not required for local provider)")


class ConnectionValidationResponse(BaseModel):
    """Response model for connection validation."""
    status: str = Field(..., description="Connection status (connected/failed)")
    message: str = Field(default="", description="Additional information")
