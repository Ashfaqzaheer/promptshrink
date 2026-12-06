# PromptShrink Design Document

## Overview

PromptShrink is a semantic compression engine for LLM prompts that reduces token count and API costs while preserving semantic meaning. The system is architected as a stateless, privacy-first web application with a clear separation between frontend and backend services.

### Core Design Principles

- **Stateless Architecture**: No persistence of user data or API keys
- **Privacy-First**: All processing happens in-memory with no logging of sensitive content
- **Extensibility**: Skill-based compression system allows adding new content types without code changes
- **Type Safety**: Full type coverage using Python type hints and TypeScript strict mode
- **Async-First**: Non-blocking I/O for high concurrency and performance
- **Provider Agnostic**: Abstraction layer supports multiple LLM providers seamlessly

### System Architecture

The application follows a microservices architecture with two primary services:

1. **Backend Service (FastAPI)**: Handles compression logic, provider integration, and API endpoints
2. **Frontend Service (Next.js)**: Provides the user interface with Monaco Editor integration

```mermaid
graph TB
    User[User Browser]
    FE[Frontend Service<br/>Next.js + TypeScript]
    BE[Backend Service<br/>FastAPI + Python]
    
    User -->|HTTPS| FE
    FE -->|REST API| BE
    
    subgraph Backend Components
        BE --> CE[Compression Engine]
        CE --> CD[Content Detector]
        CE --> SR[Skill Registry]
        CE --> TE[Token Engine]
        CE --> VE[Validation Engine]
        CE --> PA[Provider Adapter]
        
        PA --> OAI[OpenAI Adapter]
        PA --> ANT[Anthropic Adapter]
        PA --> LOC[Local/Ollama Adapter]
    end
    
    subgraph Configuration
        SR --> YAML[skills-registry.yaml]
        SR --> SKILLS[skills/*.md]
        TE --> PRICING[config/pricing.json]
    end
    
    subgraph External Services
        OAI --> OAIAPI[OpenAI API]
        ANT --> ANTAPI[Anthropic API]
        LOC --> OLLAMA[Ollama Server]
    end
```

## Architecture

### High-Level Component Interaction

The system processes compression requests through the following flow:

1. User submits text via Frontend UI
2. Frontend sends POST request to `/compress` endpoint
3. Backend's Compression Engine orchestrates the compression workflow:
   - Content Detector identifies content type
   - Skill Registry loads appropriate compression skill
   - Provider Adapter sends compression request to LLM
   - Token Engine calculates metrics
   - Validation Engine verifies semantic preservation
   - Retry logic adjusts compression level if needed
4. Backend returns results to Frontend
5. Frontend displays diff view and metrics

### Technology Stack

**Backend:**
- **Framework**: FastAPI 0.104+ (async support, automatic OpenAPI docs)
- **Language**: Python 3.11+ (type hints, async/await)
- **Validation**: Pydantic v2 (request/response models)
- **HTTP Client**: httpx (async LLM provider calls)
- **Token Counting**: tiktoken (OpenAI's tokenizer)
- **Configuration**: PyYAML (skill registry), python-dotenv (environment)
- **Logging**: structlog (structured JSON logging)

**Frontend:**
- **Framework**: Next.js 14+ (App Router, React Server Components)
- **Language**: TypeScript 5+ (strict mode)
- **Editor**: Monaco Editor (diff view, syntax highlighting)
- **Styling**: TailwindCSS 3+ (responsive design)
- **HTTP Client**: fetch API (native, no dependencies)
- **State Management**: React hooks (useState, useEffect)

**Infrastructure:**
- **Containerization**: Docker + Docker Compose
- **Reverse Proxy**: None (direct service communication)
- **Environment**: .env files for configuration

## Components and Interfaces

### 1. Compression Engine

**Responsibility**: Orchestrates the entire compression workflow from request to response.

**Interface**:
```python
class CompressionEngine:
    async def compress(
        self,
        request: CompressionRequest
    ) -> CompressionResponse:
        """
        Main compression workflow orchestrator.
        
        Args:
            request: Validated compression request
            
        Returns:
            CompressionResponse with compressed text and metrics
            
        Raises:
            ProviderError: When LLM provider fails
            ValidationError: When input validation fails
        """
        pass
```

**Dependencies**:
- ContentDetector: For content type identification
- SkillRegistry: For loading compression instructions
- ProviderAdapter: For LLM API calls
- TokenEngine: For token counting and cost calculation
- ValidationEngine: For semantic verification

**Implementation Details**:
- Uses async/await for all I/O operations
- Implements retry logic for low validation scores
- Clears sensitive data from memory after processing
- Maximum 2 retry attempts with decreasing compression levels
- 30-second timeout for entire compression workflow

### 2. Content Detector

**Responsibility**: Analyzes input text and determines content type using pattern matching.

**Interface**:
```python
class ContentDetector:
    def detect(self, text: str) -> ContentType:
        """
        Detect content type from input text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            ContentType enum value
        """
        pass
```

**Detection Logic**:
- **stack_trace**: Matches patterns like "Traceback", "at line", stack frame formats
- **log_file**: Matches timestamp patterns, log levels (INFO, ERROR, DEBUG)
- **code_snippet**: Matches function definitions, class declarations, import statements
- **csv_tabular**: Matches comma/tab delimiters, consistent column counts
- **prose**: Natural language with sentence structure
- **diagram**: ASCII art patterns, box drawing characters
- **mixed**: Multiple patterns detected above threshold

**Performance**: Must complete within 100ms using compiled regex patterns.

### 3. Skill Registry

**Responsibility**: Loads and manages compression skills from markdown files.

**Interface**:
```python
class SkillRegistry:
    def __init__(self, registry_path: str, skills_dir: str):
        """Initialize registry from YAML config."""
        pass
    
    def get_skill(self, content_type: ContentType) -> str:
        """
        Retrieve compression skill instructions.
        
        Args:
            content_type: Detected content type
            
        Returns:
            Markdown content of compression skill
            
        Raises:
            SkillNotFoundError: When skill file is missing
        """
        pass
    
    async def reload(self) -> None:
        """Hot-reload skills without restart."""
        pass
```

**File Structure**:
```
skills/
├── stack_trace.md
├── log_file.md
├── code_snippet.md
├── csv_tabular.md
├── prose.md
├── diagram.md
└── mixed.md

skills-registry.yaml
```

**Registry Format** (skills-registry.yaml):
```yaml
stack_trace: skills/stack_trace.md
log_file: skills/log_file.md
code_snippet: skills/code_snippet.md
csv_tabular: skills/csv_tabular.md
prose: skills/prose.md
diagram: skills/diagram.md
mixed: skills/mixed.md
```

**Skill File Format**:
Each skill is a markdown file containing compression instructions that will be injected into the LLM prompt.

### 4. Token Engine

**Responsibility**: Counts tokens and calculates costs using tiktoken and pricing configuration.

**Interface**:
```python
class TokenEngine:
    def __init__(self, pricing_config_path: str):
        """Load pricing from JSON config."""
        pass
    
    def count_tokens(self, text: str, model: str) -> int:
        """
        Count tokens using tiktoken.
        
        Args:
            text: Text to tokenize
            model: Model name for tokenizer selection
            
        Returns:
            Token count
        """
        pass
    
    def calculate_cost(
        self,
        tokens: int,
        model: str,
        provider: str,
        is_input: bool = True
    ) -> float:
        """
        Calculate cost based on token count.
        
        Args:
            tokens: Number of tokens
            model: Model name
            provider: Provider name
            is_input: Whether tokens are input (vs output)
            
        Returns:
            Cost in USD
        """
        pass
    
    async def reload_pricing(self) -> None:
        """Hot-reload pricing without restart."""
        pass
```

**Pricing Configuration** (config/pricing.json):
```json
{
  "openai": {
    "gpt-4": {
      "input_cost_per_1k_tokens": 0.03,
      "output_cost_per_1k_tokens": 0.06
    },
    "gpt-4-turbo": {
      "input_cost_per_1k_tokens": 0.01,
      "output_cost_per_1k_tokens": 0.03
    },
    "gpt-3.5-turbo": {
      "input_cost_per_1k_tokens": 0.0015,
      "output_cost_per_1k_tokens": 0.002
    }
  },
  "anthropic": {
    "claude-3-opus": {
      "input_cost_per_1k_tokens": 0.015,
      "output_cost_per_1k_tokens": 0.075
    },
    "claude-3-sonnet": {
      "input_cost_per_1k_tokens": 0.003,
      "output_cost_per_1k_tokens": 0.015
    },
    "claude-3-haiku": {
      "input_cost_per_1k_tokens": 0.00025,
      "output_cost_per_1k_tokens": 0.00125
    }
  },
  "local": {
    "default": {
      "input_cost_per_1k_tokens": 0.0,
      "output_cost_per_1k_tokens": 0.0
    }
  }
}
```

### 5. Validation Engine

**Responsibility**: Verifies semantic preservation by comparing original and compressed text.

**Interface**:
```python
class ValidationEngine:
    async def validate(
        self,
        original_text: str,
        compressed_text: str,
        provider_adapter: ProviderAdapter,
        model: str,
        api_key: str
    ) -> float:
        """
        Validate semantic preservation.
        
        Args:
            original_text: Original input text
            compressed_text: Compressed output text
            provider_adapter: Provider to use for validation
            model: Model name
            api_key: API key for provider
            
        Returns:
            Validation score between 0.0 and 1.0
        """
        pass
```

**Validation Prompt Template**:
```
Compare the following two texts and rate their semantic equivalence on a scale of 0.0 to 1.0.

Original:
{original_text}

Compressed:
{compressed_text}

Return only a single float value between 0.0 and 1.0, where:
- 1.0 = Perfect semantic preservation
- 0.85+ = Acceptable preservation
- Below 0.85 = Significant meaning loss

Score:
```

**Performance**: Must complete within 10 seconds with timeout handling.

### 6. Provider Adapter

**Responsibility**: Abstracts LLM provider APIs with a common interface.

**Interface**:
```python
from abc import ABC, abstractmethod

class ProviderAdapter(ABC):
    @abstractmethod
    async def compress(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> str:
        """
        Send compression request to LLM provider.
        
        Args:
            prompt: Full compression prompt with skill instructions
            model: Model identifier
            api_key: Provider API key
            
        Returns:
            Compressed text from LLM
            
        Raises:
            ProviderError: On API failures
        """
        pass
    
    @abstractmethod
    async def validate(
        self,
        prompt: str,
        model: str,
        api_key: str
    ) -> float:
        """
        Send validation request to LLM provider.
        
        Args:
            prompt: Validation prompt with texts to compare
            model: Model identifier
            api_key: Provider API key
            
        Returns:
            Validation score (0.0 to 1.0)
            
        Raises:
            ProviderError: On API failures
        """
        pass
```

**Implementations**:

1. **OpenAIAdapter**:
   - Uses OpenAI Chat Completions API
   - Endpoint: `https://api.openai.com/v1/chat/completions`
   - Authentication: Bearer token in Authorization header
   - Rate limiting: Exponential backoff with 3 retries

2. **AnthropicAdapter**:
   - Uses Anthropic Messages API
   - Endpoint: `https://api.anthropic.com/v1/messages`
   - Authentication: x-api-key header
   - Rate limiting: Exponential backoff with 3 retries

3. **LocalAdapter**:
   - Uses Ollama-compatible API
   - Endpoint: Configurable via OLLAMA_BASE_URL env var
   - Default: `http://localhost:11434/api/generate`
   - No authentication required

**Error Handling**:
All adapters normalize errors to `ProviderError` with standardized messages:
- Invalid API key → "Invalid API key for provider"
- Model not found → "Model not supported for provider"
- Service unavailable → "Provider service unavailable"
- Timeout → "Request timeout"

### 7. Frontend UI

**Responsibility**: Provides web interface for compression with real-time feedback.

**Component Structure**:
```
app/
├── page.tsx                 # Main compression interface
├── layout.tsx               # Root layout with metadata
├── components/
│   ├── CompressionForm.tsx  # Input form with controls
│   ├── DiffViewer.tsx       # Monaco Editor diff view
│   ├── MetricsPanel.tsx     # Token/cost savings display
│   ├── ProviderSelector.tsx # Provider and model selection
│   └── StatusIndicator.tsx  # Loading and error states
├── hooks/
│   ├── useCompression.ts    # Compression API logic
│   ├── useTokenCount.ts     # Live token counting
│   └── useDebounce.ts       # Debounced input handling
└── types/
    └── api.ts               # TypeScript interfaces for API
```

**Key Features**:
- Live token counting with 500ms debounce
- Monaco Editor with syntax highlighting based on content type
- Side-by-side diff view (vertical stack on mobile)
- Secure API key input (type="password", not stored)
- Real-time cost estimation
- Content type badge display
- Validation score visualization
- Copy-to-clipboard functionality

## Data Models

### Request Models

**CompressionRequest** (Pydantic):
```python
from pydantic import BaseModel, Field
from enum import Enum

class Provider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"

class CompressionLevel(str, Enum):
    LIGHT = "light"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"

class ContentType(str, Enum):
    STACK_TRACE = "stack_trace"
    LOG_FILE = "log_file"
    CODE_SNIPPET = "code_snippet"
    CSV_TABULAR = "csv_tabular"
    PROSE = "prose"
    DIAGRAM = "diagram"
    MIXED = "mixed"

class CompressionRequest(BaseModel):
    input_text: str = Field(..., min_length=1, description="Text to compress")
    provider: Provider = Field(..., description="LLM provider")
    model: str = Field(..., min_length=1, description="Model identifier")
    api_key: str = Field(..., min_length=1, description="Provider API key")
    compression_level: CompressionLevel = Field(
        default=CompressionLevel.BALANCED,
        description="Compression intensity"
    )
```

### Response Models

**CompressionResponse** (Pydantic):
```python
class CompressionResponse(BaseModel):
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
```

**ErrorResponse** (Pydantic):
```python
class ErrorResponse(BaseModel):
    error_message: str = Field(..., description="Human-readable error message")
    status_code: int = Field(..., description="HTTP status code")
```

**HealthResponse** (Pydantic):
```python
class HealthResponse(BaseModel):
    status: str = Field(default="healthy", description="Service health status")
```

### TypeScript Interfaces

**Frontend API Types** (types/api.ts):
```typescript
export type Provider = 'openai' | 'anthropic' | 'local';
export type CompressionLevel = 'light' | 'balanced' | 'aggressive';
export type ContentType = 
  | 'stack_trace'
  | 'log_file'
  | 'code_snippet'
  | 'csv_tabular'
  | 'prose'
  | 'diagram'
  | 'mixed';

export interface CompressionRequest {
  input_text: string;
  provider: Provider;
  model: string;
  api_key: string;
  compression_level: CompressionLevel;
}

export interface CompressionResponse {
  compressed_text: string;
  original_tokens: number;
  compressed_tokens: number;
  tokens_saved: number;
  original_cost: number;
  compressed_cost: number;
  cost_saved: number;
  savings_percentage: number;
  content_type: ContentType;
  validation_score: number;
  warning: boolean;
}

export interface ErrorResponse {
  error_message: string;
  status_code: number;
}
```

## File Structure and Module Organization

### Backend Structure

```
backend/
├── Dockerfile
├── requirements.txt
├── .env.example
├── main.py                      # FastAPI application entry point
├── config/
│   └── pricing.json             # Model pricing configuration
├── skills/
│   ├── stack_trace.md
│   ├── log_file.md
│   ├── code_snippet.md
│   ├── csv_tabular.md
│   ├── prose.md
│   ├── diagram.md
│   └── mixed.md
├── skills-registry.yaml         # Content type to skill mapping
├── app/
│   ├── __init__.py
│   ├── models.py                # Pydantic models
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── compression.py       # CompressionEngine
│   │   ├── content_detector.py  # ContentDetector
│   │   ├── skill_registry.py    # SkillRegistry
│   │   ├── token_engine.py      # TokenEngine
│   │   └── validation.py        # ValidationEngine
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # ProviderAdapter ABC
│   │   ├── openai_adapter.py    # OpenAIAdapter
│   │   ├── anthropic_adapter.py # AnthropicAdapter
│   │   └── local_adapter.py     # LocalAdapter
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py            # API endpoints
│   │   └── dependencies.py      # FastAPI dependencies
│   └── utils/
│       ├── __init__.py
│       ├── logging.py           # Structured logging setup
│       └── errors.py            # Custom exceptions
└── tests/
    ├── __init__.py
    ├── test_compression.py
    ├── test_content_detector.py
    ├── test_token_engine.py
    └── test_providers.py
```

### Frontend Structure

```
frontend/
├── Dockerfile
├── package.json
├── tsconfig.json
├── tailwind.config.ts
├── next.config.js
├── .env.example
├── public/
│   └── favicon.ico
└── app/
    ├── page.tsx
    ├── layout.tsx
    ├── globals.css
    ├── components/
    │   ├── CompressionForm.tsx
    │   ├── DiffViewer.tsx
    │   ├── MetricsPanel.tsx
    │   ├── ProviderSelector.tsx
    │   └── StatusIndicator.tsx
    ├── hooks/
    │   ├── useCompression.ts
    │   ├── useTokenCount.ts
    │   └── useDebounce.ts
    └── types/
        └── api.ts
```

### Root Structure

```
promptshrink/
├── docker-compose.yml
├── .env.example
├── README.md
├── backend/
└── frontend/
```

## Integration Patterns

### API Communication Flow

**Compression Request Flow**:
```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant ContentDetector
    participant SkillRegistry
    participant Provider
    participant TokenEngine
    participant ValidationEngine

    User->>Frontend: Enter text & click compress
    Frontend->>Backend: POST /compress
    Backend->>ContentDetector: detect(input_text)
    ContentDetector-->>Backend: ContentType
    Backend->>SkillRegistry: get_skill(content_type)
    SkillRegistry-->>Backend: skill_instructions
    Backend->>Provider: compress(prompt + skill)
    Provider-->>Backend: compressed_text
    Backend->>TokenEngine: count_tokens(original)
    Backend->>TokenEngine: count_tokens(compressed)
    Backend->>TokenEngine: calculate_costs()
    Backend->>ValidationEngine: validate(original, compressed)
    ValidationEngine->>Provider: validate_prompt
    Provider-->>ValidationEngine: score
    ValidationEngine-->>Backend: validation_score
    
    alt validation_score < 0.85
        Backend->>Backend: Retry with lower level
    end
    
    Backend-->>Frontend: CompressionResponse
    Frontend-->>User: Display diff & metrics
```

### Provider Adapter Pattern

The Provider Adapter uses the Strategy pattern to enable runtime provider selection:

```python
class ProviderFactory:
    @staticmethod
    def create(provider: Provider) -> ProviderAdapter:
        if provider == Provider.OPENAI:
            return OpenAIAdapter()
        elif provider == Provider.ANTHROPIC:
            return AnthropicAdapter()
        elif provider == Provider.LOCAL:
            return LocalAdapter()
        else:
            raise ValueError(f"Unknown provider: {provider}")
```

### Error Propagation

Errors flow through the system with proper context:

1. **Provider Errors**: Caught at adapter level, normalized to `ProviderError`
2. **Validation Errors**: Caught at engine level, returned as 400 responses
3. **Internal Errors**: Caught at API level, logged and returned as 500 responses

```python
# In routes.py
@app.post("/compress", response_model=CompressionResponse)
async def compress_endpoint(request: CompressionRequest):
    try:
        engine = CompressionEngine(...)
        result = await engine.compress(request)
        return result
    except ProviderError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Unexpected error", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
```

### Configuration Hot-Reload

Both pricing and skills support hot-reload via file watching:

```python
import asyncio
from watchfiles import awatch

async def watch_pricing():
    async for changes in awatch('config/pricing.json'):
        await token_engine.reload_pricing()
        logger.info("Pricing configuration reloaded")

async def watch_skills():
    async for changes in awatch('skills/'):
        await skill_registry.reload()
        logger.info("Skills reloaded")
```

### CORS Configuration

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Frontend dev
        os.getenv("FRONTEND_URL", "http://localhost:3000")
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)
```

### Docker Compose Integration

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "${BACKEND_PORT:-8000}:8000"
    environment:
      - BACKEND_PORT=8000
      - OLLAMA_BASE_URL=${OLLAMA_BASE_URL:-http://host.docker.internal:11434}
    volumes:
      - ./backend/config:/app/config
      - ./backend/skills:/app/skills
      - ./backend/skills-registry.yaml:/app/skills-registry.yaml
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build: ./frontend
    ports:
      - "${FRONTEND_PORT:-3000}:3000"
    environment:
      - NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL:-http://localhost:8000}
    depends_on:
      - backend
```

**.env.example**:
```bash
# Backend Configuration
BACKEND_PORT=8000
OLLAMA_BASE_URL=http://localhost:11434

# Frontend Configuration
FRONTEND_PORT=3000
NEXT_PUBLIC_API_URL=http://localhost:8000
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Request Parameter Validation

*For any* compression request, if it contains all required fields (input_text, provider, model, api_key, compression_level), then it should be accepted; if any required field is missing, it should be rejected with an appropriate error message.

**Validates: Requirements 1.2, 25.1, 25.2, 25.3, 25.4**

### Property 2: Response Completeness

*For any* successful compression request, the response must contain all required fields: compressed_text, original_tokens, compressed_tokens, tokens_saved, original_cost, compressed_cost, cost_saved, savings_percentage, content_type, and validation_score.

**Validates: Requirements 1.3, 15.2**

### Property 3: Data Privacy - No Persistence

*For any* compression request, after processing completes, no files or database entries should contain the input_text or api_key values.

**Validates: Requirements 1.4, 9.1, 9.2**

### Property 4: Performance - Compression Timeout

*For any* input text up to 100,000 tokens, the compression operation should complete and return results within 30 seconds.

**Validates: Requirements 1.5**

### Property 5: Content Type Detection

*For any* input text, the Content_Detector should return exactly one of the valid ContentType enum values (stack_trace, log_file, code_snippet, csv_tabular, prose, diagram, or mixed).

**Validates: Requirements 2.1**

### Property 6: Mixed Content Classification

*For any* input text containing patterns from multiple content types above the detection threshold, the Content_Detector should classify it as "mixed".

**Validates: Requirements 2.4**

### Property 7: Content Detection Performance

*For any* input text, the Content_Detector should return the detected ContentType within 100 milliseconds.

**Validates: Requirements 2.5**

### Property 8: Skill Retrieval

*For any* valid ContentType, the Skill_Registry should return the corresponding compression skill content without errors.

**Validates: Requirements 3.3**

### Property 9: Skill Format Validation

*For any* loaded compression skill, the content should be valid markdown format.

**Validates: Requirements 3.4**

### Property 10: Skill Injection

*For any* compression request, the compression prompt sent to the LLM should contain the skill instructions corresponding to the detected content type.

**Validates: Requirements 3.5**

### Property 11: Token Counting

*For any* text input, the Token_Engine should return a non-negative integer token count.

**Validates: Requirements 4.2**

### Property 12: Cost Calculation Formula

*For any* token count and model with known pricing, the calculated cost should equal (tokens / 1000) * model_rate.

**Validates: Requirements 4.4**

### Property 13: Token Savings Arithmetic

*For any* compression result, tokens_saved should equal original_tokens minus compressed_tokens.

**Validates: Requirements 4.5**

### Property 14: Cost Savings Arithmetic

*For any* compression result, cost_saved should equal original_cost minus compressed_cost.

**Validates: Requirements 4.6**

### Property 15: Savings Percentage Formula

*For any* compression result with non-zero original_tokens, savings_percentage should equal (tokens_saved / original_tokens) * 100.

**Validates: Requirements 4.7**

### Property 16: Validation Score Range

*For any* validation operation, the returned Validation_Score should be between 0.0 and 1.0 inclusive.

**Validates: Requirements 5.3**

### Property 17: Retry on Low Validation Score

*For any* compression result with validation_score below 0.85 and compression_level not at "light", the system should retry compression with the next lower compression level.

**Validates: Requirements 5.4, 18.1**

### Property 18: Warning Flag on Failed Validation

*For any* compression result where validation_score remains below 0.85 after all retries, the response should have the warning flag set to true.

**Validates: Requirements 5.5**

### Property 19: Validation Performance

*For any* validation operation, it should complete within 10 seconds.

**Validates: Requirements 5.6**

### Property 20: Provider Routing

*For any* valid provider value (openai, anthropic, local), the Provider_Adapter should route the request to the corresponding provider implementation.

**Validates: Requirements 6.3**

### Property 21: API Key Usage

*For any* compression or validation request, the user-provided API key should be used in the authentication header sent to the LLM provider.

**Validates: Requirements 6.4**

### Property 22: Error Normalization

*For any* provider-specific error, the Provider_Adapter should return a normalized error in the common format with status_code and error_message fields.

**Validates: Requirements 6.5, 11.6, 15.4**

### Property 23: Compression Level in Prompt

*For any* compression request, the prompt sent to the LLM should include the specified compression_level value.

**Validates: Requirements 7.5**

### Property 24: Live Token Counter Update

*For any* text input change in the Frontend UI, the token counter should update within 500 milliseconds.

**Validates: Requirements 8.4, 16.5**

### Property 25: Cost Estimation Update

*For any* change in token count or selected model in the Frontend UI, the estimated cost should recalculate based on the current values.

**Validates: Requirements 8.5, 17.5**

### Property 26: SPA Behavior

*For any* compression operation initiated from the Frontend UI, the page should not reload.

**Validates: Requirements 8.10**

### Property 27: Stateless Request Processing

*For any* sequence of compression requests, each request should be processed independently without state from previous requests affecting the result.

**Validates: Requirements 9.4**

### Property 28: No Sensitive Data in Logs

*For any* log entry generated by the Compression_Engine, it should not contain input_text or api_key values.

**Validates: Requirements 9.3, 29.4**

### Property 29: Invalid API Key Error

*For any* compression request with an invalid API key, the system should return an error with message "Invalid API key for provider".

**Validates: Requirements 11.1**

### Property 30: Unsupported Model Error

*For any* compression request with an unsupported model for the specified provider, the system should return an error with message "Model not supported for provider".

**Validates: Requirements 11.2**

### Property 31: Token Limit Error

*For any* compression request where input_text exceeds the provider's token limit, the system should return an error with message "Input exceeds maximum token limit".

**Validates: Requirements 11.4**

### Property 32: Error Response Format

*For any* error condition, the response should be a JSON object containing both status_code and error_message fields.

**Validates: Requirements 11.6, 15.4**

### Property 33: Success Status Code

*For any* successful compression operation, the HTTP response status code should be 200.

**Validates: Requirements 15.1**

### Property 34: Error Status Codes

*For any* error, the HTTP status code should be 400 for client errors (invalid input), 500 for server errors (internal failures), or 502 for provider errors (LLM API failures).

**Validates: Requirements 15.3**

### Property 35: JSON Content-Type Header

*For any* response from the Compression_Engine, the Content-Type header should be set to "application/json".

**Validates: Requirements 15.5**

### Property 36: Model List Updates

*For any* provider selection change in the Frontend UI, the available model list should update to show only models supported by that provider.

**Validates: Requirements 17.1**

### Property 37: Syntax Highlighting

*For any* detected ContentType in the Frontend UI, the Monaco Editor should apply appropriate syntax highlighting for that content type.

**Validates: Requirements 19.4**

### Property 38: Health Check Response

*For any* health check request when the system is operational, the response should have HTTP status 200 and a JSON body with status field set to "healthy".

**Validates: Requirements 20.2, 20.3**

### Property 39: Health Check Performance

*For any* health check request, the response should be returned within 100 milliseconds.

**Validates: Requirements 20.4**

### Property 40: Environment Variable Defaults

*For any* missing optional environment variable, the application should use a sensible default value and continue operating.

**Validates: Requirements 21.5**

### Property 41: CORS Headers

*For any* response from the Compression_Engine, appropriate CORS headers should be included.

**Validates: Requirements 22.5**

### Property 42: Unknown Model Pricing Error

*For any* request specifying a model not found in the pricing configuration, the Token_Engine should return an error with message "Pricing not available for model".

**Validates: Requirements 23.4**

### Property 43: Concurrent Request Handling

*For any* set of up to 10 concurrent compression requests, the system should process them without blocking, and each should complete successfully.

**Validates: Requirements 24.3, 24.5**

### Property 44: Empty Input Validation

*For any* compression request with empty input_text, the system should return an error with message "Input text is required".

**Validates: Requirements 25.1**

### Property 45: Invalid Provider Validation

*For any* compression request with a provider value not in {openai, anthropic, local}, the system should return an error with message "Invalid provider".

**Validates: Requirements 25.2**

### Property 46: Invalid Compression Level Validation

*For any* compression request with a compression_level value not in {light, balanced, aggressive}, the system should return an error with message "Invalid compression level".

**Validates: Requirements 25.3**

### Property 47: Empty API Key Validation

*For any* compression request with empty api_key, the system should return an error with message "API key is required".

**Validates: Requirements 25.4**

### Property 48: Skill File Validation

*For any* Skill_Registry load operation, the registry should validate that all referenced skill files exist and log warnings for any missing files.

**Validates: Requirements 26.3, 26.4**

### Property 49: Structured Logging Format

*For any* log entry generated by the Compression_Engine, it should be valid JSON with required fields (timestamp, endpoint/operation, status).

**Validates: Requirements 29.1, 29.2, 29.3, 29.5**

### Property 50: Provider Error Exception Type

*For any* provider-specific failure in a Provider_Adapter implementation, a ProviderError exception should be raised.

**Validates: Requirements 30.4**

### Property 51: Rate Limit Retry Logic

*For any* rate limit error from an LLM provider, the Provider_Adapter should retry with exponential backoff up to 3 times before failing.

**Validates: Requirements 30.5**

### Property 52: Maximum Retry Limit

*For any* compression operation, the total number of retry attempts (for validation score improvement) should not exceed 2.

**Validates: Requirements 18.5**


## Error Handling

### Error Categories

The system handles errors in three main categories:

1. **Client Errors (4xx)**: Invalid input, missing parameters, malformed requests
2. **Server Errors (5xx)**: Internal failures, unexpected exceptions
3. **Provider Errors (502)**: LLM API failures, rate limits, service unavailability

### Error Flow

```mermaid
graph TD
    Request[Incoming Request]
    Validation[Pydantic Validation]
    Processing[Compression Processing]
    Provider[Provider API Call]
    
    Request --> Validation
    Validation -->|Valid| Processing
    Validation -->|Invalid| ClientError[400 Client Error]
    
    Processing --> Provider
    Processing -->|Internal Error| ServerError[500 Server Error]
    
    Provider -->|Success| Success[200 Success]
    Provider -->|Provider Error| ProviderError[502 Provider Error]
    Provider -->|Timeout| TimeoutError[504 Timeout]
```

### Exception Hierarchy

```python
class PromptShrinkError(Exception):
    """Base exception for all PromptShrink errors."""
    pass

class ValidationError(PromptShrinkError):
    """Raised when input validation fails."""
    pass

class ProviderError(PromptShrinkError):
    """Raised when LLM provider API fails."""
    def __init__(self, message: str, provider: str, status_code: int):
        self.message = message
        self.provider = provider
        self.status_code = status_code
        super().__init__(message)

class SkillNotFoundError(PromptShrinkError):
    """Raised when compression skill is not found."""
    pass

class PricingNotFoundError(PromptShrinkError):
    """Raised when model pricing is not available."""
    pass

class TimeoutError(PromptShrinkError):
    """Raised when operation exceeds time limit."""
    pass
```

### Error Messages

All error messages follow a consistent, user-friendly format:

| Error Condition | HTTP Status | Error Message |
|----------------|-------------|---------------|
| Empty input_text | 400 | "Input text is required" |
| Empty api_key | 400 | "API key is required" |
| Invalid provider | 400 | "Invalid provider" |
| Invalid compression_level | 400 | "Invalid compression level" |
| Invalid API key | 502 | "Invalid API key for provider" |
| Unsupported model | 502 | "Model not supported for provider" |
| Provider unavailable | 502 | "Provider service unavailable" |
| Token limit exceeded | 400 | "Input exceeds maximum token limit" |
| Network timeout | 504 | "Request timeout" |
| Pricing not found | 500 | "Pricing not available for model" |
| Skill not found | 500 | "Compression skill not found for content type" |

### Retry Strategy

**Validation Score Retry**:
- Trigger: validation_score < 0.85
- Action: Retry with next lower compression level
- Sequence: aggressive → balanced → light
- Max retries: 2
- Terminal action: Return result with warning flag

**Provider Rate Limit Retry**:
- Trigger: HTTP 429 from provider
- Action: Exponential backoff
- Backoff formula: `delay = base_delay * (2 ** attempt)`
- Base delay: 1 second
- Max retries: 3
- Max delay: 8 seconds

**Network Timeout Handling**:
- Compression timeout: 30 seconds
- Validation timeout: 10 seconds
- Health check timeout: 100 milliseconds
- Provider API timeout: 25 seconds

### Logging Strategy

**Log Levels**:
- **INFO**: Successful operations, startup/shutdown
- **WARNING**: Retries, missing optional configuration, low validation scores
- **ERROR**: Failed operations, provider errors, validation failures
- **DEBUG**: Detailed operation flow (disabled in production)

**Structured Log Format**:
```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "level": "INFO",
  "event": "compression_completed",
  "request_id": "uuid-here",
  "content_type": "code_snippet",
  "compression_level": "balanced",
  "original_tokens": 1500,
  "compressed_tokens": 750,
  "validation_score": 0.92,
  "duration_ms": 3450
}
```

**Privacy-Safe Logging**:
- Never log: input_text, compressed_text, api_key
- Always log: content_type, token counts, validation scores, error messages
- Conditionally log: model names, provider names, request IDs

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

- **Unit Tests**: Verify specific examples, edge cases, and integration points
- **Property Tests**: Verify universal properties across randomized inputs

Both approaches are complementary and necessary. Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across a wide input space.

### Property-Based Testing

**Framework**: Use `hypothesis` for Python backend testing.

**Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each property test must reference its design document property
- Tag format: `# Feature: promptshrink, Property {number}: {property_text}`

**Example Property Test**:
```python
from hypothesis import given, strategies as st
import pytest

# Feature: promptshrink, Property 13: Token Savings Arithmetic
@given(
    original_tokens=st.integers(min_value=100, max_value=10000),
    compressed_tokens=st.integers(min_value=50, max_value=5000)
)
def test_token_savings_arithmetic(original_tokens, compressed_tokens):
    """For any compression result, tokens_saved should equal 
    original_tokens minus compressed_tokens."""
    
    # Ensure compressed is less than original
    if compressed_tokens >= original_tokens:
        compressed_tokens = original_tokens - 1
    
    tokens_saved = original_tokens - compressed_tokens
    
    # Property: tokens_saved = original - compressed
    assert tokens_saved == original_tokens - compressed_tokens
    assert tokens_saved > 0
```

### Unit Testing

**Framework**: Use `pytest` for Python backend, `Jest` for TypeScript frontend.

**Focus Areas**:
- Specific examples demonstrating correct behavior
- Edge cases (empty input, very large input, special characters)
- Error conditions (invalid API keys, unsupported models)
- Integration points between components
- Mock external dependencies (LLM provider APIs)

**Example Unit Test**:
```python
import pytest
from app.engine.compression import CompressionEngine
from app.models import CompressionRequest, Provider, CompressionLevel

@pytest.mark.asyncio
async def test_empty_input_returns_error():
    """Test that empty input_text returns appropriate error."""
    request = CompressionRequest(
        input_text="",
        provider=Provider.OPENAI,
        model="gpt-4",
        api_key="test-key",
        compression_level=CompressionLevel.BALANCED
    )
    
    with pytest.raises(ValidationError) as exc_info:
        await engine.compress(request)
    
    assert "Input text is required" in str(exc_info.value)
```

### Test Coverage Goals

**Backend Coverage**:
- Overall: 85%+ line coverage
- Core engine: 95%+ line coverage
- Provider adapters: 90%+ line coverage
- API routes: 85%+ line coverage

**Frontend Coverage**:
- Components: 80%+ line coverage
- Hooks: 85%+ line coverage
- API integration: 75%+ line coverage

### Test Organization

**Backend Tests** (`backend/tests/`):
```
tests/
├── unit/
│   ├── test_content_detector.py
│   ├── test_token_engine.py
│   ├── test_skill_registry.py
│   ├── test_validation_engine.py
│   └── test_compression_engine.py
├── property/
│   ├── test_token_properties.py
│   ├── test_validation_properties.py
│   ├── test_error_properties.py
│   └── test_api_properties.py
├── integration/
│   ├── test_api_endpoints.py
│   ├── test_provider_adapters.py
│   └── test_end_to_end.py
└── conftest.py  # Shared fixtures
```

**Frontend Tests** (`frontend/__tests__/`):
```
__tests__/
├── components/
│   ├── CompressionForm.test.tsx
│   ├── DiffViewer.test.tsx
│   └── MetricsPanel.test.tsx
├── hooks/
│   ├── useCompression.test.ts
│   └── useTokenCount.test.ts
└── integration/
    └── compression-flow.test.tsx
```

### Mocking Strategy

**LLM Provider APIs**:
- Use `httpx_mock` for mocking HTTP requests in tests
- Create fixture responses for common scenarios
- Test both success and failure paths

**Example Mock**:
```python
@pytest.fixture
def mock_openai_response(httpx_mock):
    httpx_mock.add_response(
        url="https://api.openai.com/v1/chat/completions",
        json={
            "choices": [{
                "message": {
                    "content": "Compressed text here"
                }
            }]
        }
    )
```

### Integration Testing

**Docker Compose Testing**:
- Test that services start correctly
- Test inter-service communication
- Test health check endpoints
- Test CORS configuration

**End-to-End Testing**:
- Test complete compression workflow
- Test retry logic with mocked low validation scores
- Test error propagation from provider to frontend
- Test configuration hot-reload

### Performance Testing

**Load Testing**:
- Use `locust` for load testing
- Test concurrent request handling (10+ simultaneous requests)
- Verify timeout constraints are met
- Monitor memory usage during sustained load

**Benchmark Tests**:
- Content detection: < 100ms
- Health check: < 100ms
- Token counting: < 50ms per 1000 tokens
- Full compression: < 30s for 100k tokens

### Continuous Integration

**CI Pipeline** (GitHub Actions):
1. Lint (flake8, mypy, eslint)
2. Type checking (mypy, tsc)
3. Unit tests
4. Property tests
5. Integration tests
6. Coverage report
7. Docker build verification

**Pre-commit Hooks**:
- Format code (black, prettier)
- Run linters
- Run fast unit tests
- Type checking

### Test Data Strategy

**Fixtures**:
- Sample texts for each content type
- Valid and invalid API requests
- Mock provider responses
- Pricing configuration samples

**Generators** (for property tests):
- Random text with controlled characteristics
- Random token counts within realistic ranges
- Random validation scores
- Random content type combinations

### Property Test Examples by Category

**Arithmetic Properties**:
- Token savings calculation (Property 13)
- Cost savings calculation (Property 14)
- Savings percentage formula (Property 15)

**Validation Properties**:
- Validation score range (Property 16)
- Retry logic (Property 17)
- Warning flag setting (Property 18)

**Error Handling Properties**:
- Error response format (Property 32)
- Status code correctness (Property 34)
- Error message consistency (Properties 29-31, 44-47)

**Performance Properties**:
- Compression timeout (Property 4)
- Content detection speed (Property 7)
- Validation speed (Property 19)
- Health check speed (Property 39)

**Security Properties**:
- No data persistence (Property 3)
- No sensitive data in logs (Property 28)
- Stateless processing (Property 27)

### Testing Best Practices

1. **Isolation**: Each test should be independent and not rely on other tests
2. **Clarity**: Test names should clearly describe what is being tested
3. **Speed**: Unit tests should run in milliseconds, full suite in under 2 minutes
4. **Determinism**: Tests should produce consistent results (handle randomness properly)
5. **Maintainability**: Use fixtures and helpers to reduce duplication
6. **Documentation**: Complex tests should include comments explaining the scenario

### Manual Testing Checklist

Before release, manually verify:
- [ ] Docker Compose starts both services
- [ ] Frontend loads in browser
- [ ] Can compress text with OpenAI (with real API key)
- [ ] Can compress text with Anthropic (with real API key)
- [ ] Can compress text with Local/Ollama (if available)
- [ ] Diff view displays correctly
- [ ] Metrics are accurate
- [ ] Error messages are user-friendly
- [ ] Responsive design works on mobile
- [ ] Hot-reload works for pricing and skills
- [ ] Health check endpoint responds
- [ ] API documentation (OpenAPI) is accessible

## Implementation Guidance

### Development Phases

**Phase 1: Core Backend (Week 1)**
1. Set up FastAPI project structure
2. Implement Pydantic models
3. Implement Content Detector
4. Implement Token Engine with tiktoken
5. Create pricing configuration
6. Write unit tests for core components

**Phase 2: Provider Integration (Week 1-2)**
1. Implement Provider Adapter base class
2. Implement OpenAI Adapter
3. Implement Anthropic Adapter
4. Implement Local/Ollama Adapter
5. Add retry logic and error handling
6. Write provider integration tests

**Phase 3: Compression Engine (Week 2)**
1. Implement Skill Registry
2. Create compression skill files
3. Implement Validation Engine
4. Implement Compression Engine orchestration
5. Add retry logic for low validation scores
6. Write property tests for compression workflow

**Phase 4: API Layer (Week 2)**
1. Implement /compress endpoint
2. Implement /health endpoint
3. Add CORS configuration
4. Add structured logging
5. Write API integration tests

**Phase 5: Frontend (Week 3)**
1. Set up Next.js project
2. Implement CompressionForm component
3. Implement Monaco Editor integration
4. Implement DiffViewer component
5. Implement MetricsPanel component
6. Add live token counting
7. Write component tests

**Phase 6: Integration & Polish (Week 3-4)**
1. Create Docker files
2. Create docker-compose.yml
3. Test end-to-end workflow
4. Implement configuration hot-reload
5. Write README documentation
6. Perform manual testing
7. Fix bugs and polish UI

### Key Implementation Notes

**Async Patterns**:
- Use `async def` for all I/O operations
- Use `httpx.AsyncClient` for provider API calls
- Use `asyncio.gather()` for parallel operations (token counting + validation)
- Properly handle async context managers

**Type Safety**:
- Enable mypy strict mode
- Use Pydantic for all data validation
- Define TypeScript interfaces for all API contracts
- Use discriminated unions for provider-specific logic

**Security**:
- Never log sensitive data
- Clear variables containing API keys after use
- Use environment variables for configuration
- Validate all inputs before processing
- Set appropriate CORS policies

**Performance**:
- Use connection pooling for HTTP clients
- Cache tiktoken encoders
- Debounce frontend token counting
- Use React.memo for expensive components
- Lazy load Monaco Editor

**Extensibility**:
- New content types: Add skill file + registry entry
- New providers: Implement ProviderAdapter interface
- New models: Update pricing.json
- New compression strategies: Modify skill files

### Deployment Considerations

**Environment Variables**:
```bash
# Backend
BACKEND_PORT=8000
OLLAMA_BASE_URL=http://localhost:11434
LOG_LEVEL=INFO

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Docker Resources**:
- Backend: 512MB RAM minimum, 1GB recommended
- Frontend: 256MB RAM minimum, 512MB recommended
- No GPU required

**Monitoring**:
- Health check endpoint for uptime monitoring
- Structured logs for error tracking
- Consider adding metrics endpoint for Prometheus

**Scaling**:
- Backend is stateless and can be horizontally scaled
- Frontend can be served via CDN
- Consider rate limiting for production deployment
- Consider caching for pricing/skills configuration

This design provides a solid foundation for implementing PromptShrink with clear separation of concerns, comprehensive error handling, and a robust testing strategy.
