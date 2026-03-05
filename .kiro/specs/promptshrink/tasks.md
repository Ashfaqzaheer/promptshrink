# Implementation Plan: PromptShrink

## Overview

This implementation plan follows a 6-phase development approach to build PromptShrink, a semantic compression engine for LLM prompts. The system consists of a Python/FastAPI backend, TypeScript/Next.js frontend, and Docker-based deployment. Each phase builds incrementally on previous work, with testing integrated throughout.

## Tasks

- [x] 1. Phase 1: Core Backend Infrastructure and Models
  - [x] 1.1 Set up FastAPI project structure and dependencies
    - Create backend directory with proper Python package structure
    - Create requirements.txt with FastAPI, Pydantic, httpx, tiktoken, PyYAML, structlog, python-dotenv
    - Create main.py with FastAPI app initialization
    - Set up .env.example with BACKEND_PORT, OLLAMA_BASE_URL, LOG_LEVEL
    - _Requirements: 10.1, 21.1, 21.2, 21.4_
  
  - [x] 1.2 Implement Pydantic data models
    - Create app/models.py with Provider, CompressionLevel, ContentType enums
    - Implement CompressionRequest model with validation
    - Implement CompressionResponse model with all required fields
    - Implement ErrorResponse and HealthResponse models
    - _Requirements: 1.2, 1.3, 13.2, 15.2, 15.4, 20.3, 25.5_
  
  - [x] 1.3 Write property test for request validation
    - **Property 1: Request Parameter Validation**
    - **Validates: Requirements 1.2, 25.1, 25.2, 25.3, 25.4**
  
  - [x] 1.4 Write property test for response completeness
    - **Property 2: Response Completeness**
    - **Validates: Requirements 1.3, 15.2**

- [x] 2. Phase 1: Content Detection and Token Engine
  - [x] 2.1 Implement Content Detector with pattern matching
    - Create app/engine/content_detector.py with ContentDetector class
    - Implement detect() method with regex patterns for all content types
    - Add detection logic for stack_trace, log_file, code_snippet, csv_tabular, prose, diagram
    - Implement mixed content classification when multiple patterns detected
    - Use compiled regex patterns for performance
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  
  - [x] 2.2 Write property test for content type detection
    - **Property 5: Content Type Detection**
    - **Validates: Requirements 2.1**
  
  - [x] 2.3 Write property test for mixed content classification
    - **Property 6: Mixed Content Classification**
    - **Validates: Requirements 2.4**
  
  - [x] 2.4 Write property test for content detection performance
    - **Property 7: Content Detection Performance**
    - **Validates: Requirements 2.5**
  
  - [x] 2.5 Implement Token Engine with tiktoken integration
    - Create app/engine/token_engine.py with TokenEngine class
    - Implement count_tokens() method using tiktoken library
    - Implement calculate_cost() method with pricing formula
    - Add methods for tokens_saved, cost_saved, savings_percentage calculations
    - Implement pricing configuration loading from config/pricing.json
    - Create config/pricing.json with all provider/model pricing data
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 12.1, 12.2, 23.1, 23.2_
  
  - [x] 2.6 Write property test for token counting
    - **Property 11: Token Counting**
    - **Validates: Requirements 4.2**
  
  - [x] 2.7 Write property test for cost calculation formula
    - **Property 12: Cost Calculation Formula**
    - **Validates: Requirements 4.4**
  
  - [x] 2.8 Write property test for token savings arithmetic
    - **Property 13: Token Savings Arithmetic**
    - **Validates: Requirements 4.5**
  
  - [x] 2.9 Write property test for cost savings arithmetic
    - **Property 14: Cost Savings Arithmetic**
    - **Validates: Requirements 4.6**
  
  - [x] 2.10 Write property test for savings percentage formula
    - **Property 15: Savings Percentage Formula**
    - **Validates: Requirements 4.7**

- [x] 3. Phase 1: Skill Registry and Compression Skills
  - [x] 3.1 Implement Skill Registry with YAML configuration
    - Create app/engine/skill_registry.py with SkillRegistry class
    - Implement __init__() to load skills-registry.yaml
    - Implement get_skill() method to retrieve skill content
    - Implement reload() method for hot-reload support
    - Add validation for skill file existence with warning logs
    - _Requirements: 3.1, 3.2, 3.3, 12.4, 12.5, 26.1, 26.2, 26.3, 26.4, 26.5_
  
  - [x] 3.2 Create compression skill files
    - Create skills directory
    - Create skills/stack_trace.md with instructions to remove duplicate frames, consolidate paths
    - Create skills/log_file.md with instructions to remove timestamps, deduplicate entries
    - Create skills/code_snippet.md with instructions to remove comments, simplify variable names
    - Create skills/csv_tabular.md with instructions to abbreviate headers
    - Create skills/prose.md with instructions to remove redundancy
    - Create skills/diagram.md with instructions to use compact notation
    - Create skills/mixed.md with instructions to apply appropriate strategies per section
    - Create skills-registry.yaml mapping content types to skill files
    - _Requirements: 3.1, 3.4, 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7_
  
  - [x] 3.3 Write property test for skill retrieval
    - **Property 8: Skill Retrieval**
    - **Validates: Requirements 3.3**
  
  - [x] 3.4 Write property test for skill format validation
    - **Property 9: Skill Format Validation**
    - **Validates: Requirements 3.4**
  
  - [x] 3.5 Write unit tests for Skill Registry
    - Test loading from YAML configuration
    - Test missing skill file handling
    - Test hot-reload functionality

- [x] 4. Checkpoint - Core backend components complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Phase 2: Provider Adapters
  - [x] 5.1 Implement Provider Adapter base class and factory
    - Create app/providers/base.py with ProviderAdapter abstract base class
    - Define compress() and validate() abstract methods
    - Create ProviderFactory with create() method for provider selection
    - Define ProviderError exception class in app/utils/errors.py
    - _Requirements: 6.1, 6.2, 6.6, 30.1, 30.4_
  
  - [x] 5.2 Implement OpenAI Provider Adapter
    - Create app/providers/openai_adapter.py with OpenAIAdapter class
    - Implement compress() method using OpenAI Chat Completions API
    - Implement validate() method for semantic validation
    - Add authentication with Bearer token in Authorization header
    - Implement rate limit retry with exponential backoff (3 retries)
    - Normalize errors to ProviderError with standardized messages
    - _Requirements: 6.2, 6.3, 6.4, 6.5, 30.2, 30.5_
  
  - [x] 5.3 Implement Anthropic Provider Adapter
    - Create app/providers/anthropic_adapter.py with AnthropicAdapter class
    - Implement compress() method using Anthropic Messages API
    - Implement validate() method for semantic validation
    - Add authentication with x-api-key header
    - Implement rate limit retry with exponential backoff (3 retries)
    - Normalize errors to ProviderError with standardized messages
    - _Requirements: 6.2, 6.3, 6.4, 6.5, 30.2, 30.5_
  
  - [x] 5.4 Implement Local/Ollama Provider Adapter
    - Create app/providers/local_adapter.py with LocalAdapter class
    - Implement compress() method using Ollama-compatible API
    - Implement validate() method for semantic validation
    - Use OLLAMA_BASE_URL environment variable for endpoint configuration
    - Handle no authentication requirement
    - Normalize errors to ProviderError with standardized messages
    - _Requirements: 6.2, 6.3, 30.2_
  
  - [x] 5.5 Write property test for provider routing
    - **Property 20: Provider Routing**
    - **Validates: Requirements 6.3**
  
  - [x] 5.6 Write property test for API key usage
    - **Property 21: API Key Usage**
    - **Validates: Requirements 6.4**
  
  - [x] 5.7 Write property test for error normalization
    - **Property 22: Error Normalization**
    - **Validates: Requirements 6.5, 11.6, 15.4**
  
  - [x] 5.8 Write property test for rate limit retry logic
    - **Property 51: Rate Limit Retry Logic**
    - **Validates: Requirements 30.5**
  
  - [x] 5.9 Write unit tests for provider adapters
    - Test successful compression and validation
    - Test invalid API key error handling
    - Test unsupported model error handling
    - Test provider unavailable error handling
    - Test timeout error handling
    - Use httpx_mock for mocking HTTP requests

- [x] 6. Phase 2: Validation Engine
  - [x] 6.1 Implement Validation Engine
    - Create app/engine/validation.py with ValidationEngine class
    - Implement validate() method that calls provider adapter
    - Create validation prompt template comparing original and compressed text
    - Parse validation score from LLM response (0.0 to 1.0)
    - Add 10-second timeout handling
    - _Requirements: 5.1, 5.2, 5.3, 5.6_
  
  - [x] 6.2 Write property test for validation score range
    - **Property 16: Validation Score Range**
    - **Validates: Requirements 5.3**
  
  - [x] 6.3 Write property test for validation performance
    - **Property 19: Validation Performance**
    - **Validates: Requirements 5.6**
  
  - [x] 6.4 Write unit tests for Validation Engine
    - Test validation with high score (>0.85)
    - Test validation with low score (<0.85)
    - Test timeout handling
    - Test score parsing from various response formats

- [x] 7. Checkpoint - Provider integration complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Phase 3: Compression Engine Orchestration
  - [x] 8.1 Implement Compression Engine core workflow
    - Create app/engine/compression.py with CompressionEngine class
    - Implement compress() method orchestrating full workflow
    - Integrate ContentDetector for content type detection
    - Integrate SkillRegistry for loading compression instructions
    - Integrate ProviderAdapter for LLM compression calls
    - Integrate TokenEngine for metrics calculation
    - Integrate ValidationEngine for semantic verification
    - Add 30-second timeout for entire compression workflow
    - _Requirements: 1.1, 1.2, 1.3, 1.5, 7.5_
  
  - [x] 8.2 Implement compression retry logic for low validation scores
    - Add retry logic when validation_score < 0.85
    - Implement compression level downgrade: aggressive → balanced → light
    - Limit retries to maximum of 2 attempts
    - Set warning flag when validation remains below 0.85 after retries
    - _Requirements: 5.4, 5.5, 18.1, 18.2, 18.3, 18.4, 18.5_
  
  - [x] 8.3 Implement privacy and security measures
    - Ensure no persistence of input_text or api_key to disk/database
    - Clear sensitive data from memory after request completion
    - Ensure stateless request processing
    - _Requirements: 1.4, 9.1, 9.2, 9.4, 9.6_
  
  - [x] 8.4 Write property test for data privacy
    - **Property 3: Data Privacy - No Persistence**
    - **Validates: Requirements 1.4, 9.1, 9.2**
  
  - [x] 8.5 Write property test for compression timeout
    - **Property 4: Performance - Compression Timeout**
    - **Validates: Requirements 1.5**
  
  - [x] 8.6 Write property test for skill injection
    - **Property 10: Skill Injection**
    - **Validates: Requirements 3.5**
  
  - [x] 8.7 Write property test for retry on low validation score
    - **Property 17: Retry on Low Validation Score**
    - **Validates: Requirements 5.4, 18.1**
  
  - [x] 8.8 Write property test for warning flag
    - **Property 18: Warning Flag on Failed Validation**
    - **Validates: Requirements 5.5**
  
  - [x] 8.9 Write property test for compression level in prompt
    - **Property 23: Compression Level in Prompt**
    - **Validates: Requirements 7.5**
  
  - [x] 8.10 Write property test for stateless processing
    - **Property 27: Stateless Request Processing**
    - **Validates: Requirements 9.4**
  
  - [x] 8.11 Write property test for maximum retry limit
    - **Property 52: Maximum Retry Limit**
    - **Validates: Requirements 18.5**
  
  - [x] 8.12 Write unit tests for Compression Engine
    - Test successful compression workflow
    - Test retry logic with mocked low validation scores
    - Test timeout handling
    - Test error propagation from components

- [x] 9. Phase 3: Structured Logging
  - [x] 9.1 Implement structured logging with privacy safeguards
    - Create app/utils/logging.py with structlog configuration
    - Configure JSON logging format with timestamp, level, event fields
    - Add logging for API requests with endpoint and status_code
    - Add logging for compression operations with content_type, compression_level, token metrics
    - Add logging for errors with error_message and stack trace
    - Ensure input_text and api_key are never logged
    - _Requirements: 9.3, 29.1, 29.2, 29.3, 29.4, 29.5_
  
  - [x] 9.2 Write property test for no sensitive data in logs
    - **Property 28: No Sensitive Data in Logs**
    - **Validates: Requirements 9.3, 29.4**
  
  - [x] 9.3 Write property test for structured logging format
    - **Property 49: Structured Logging Format**
    - **Validates: Requirements 29.1, 29.2, 29.3, 29.5**

- [x] 10. Checkpoint - Compression engine complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 11. Phase 4: API Layer and Endpoints
  - [x] 11.1 Implement /compress endpoint
    - Create app/api/routes.py with FastAPI router
    - Implement POST /compress endpoint accepting CompressionRequest
    - Return CompressionResponse on success with HTTP 200
    - Handle ValidationError with HTTP 400 and ErrorResponse
    - Handle ProviderError with HTTP 502 and ErrorResponse
    - Handle internal errors with HTTP 500 and ErrorResponse
    - Set Content-Type header to application/json
    - Add async request handling
    - _Requirements: 1.1, 1.2, 1.3, 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 15.1, 15.2, 15.3, 15.4, 15.5, 24.1, 24.4_
  
  - [x] 11.2 Implement /health endpoint
    - Implement GET /health endpoint
    - Return HTTP 200 with HealthResponse {"status": "healthy"}
    - Ensure response within 100 milliseconds
    - _Requirements: 20.1, 20.2, 20.3, 20.4_
  
  - [x] 11.3 Write property test for invalid API key error
    - **Property 29: Invalid API Key Error**
    - **Validates: Requirements 11.1**
  
  - [x] 11.4 Write property test for unsupported model error
    - **Property 30: Unsupported Model Error**
    - **Validates: Requirements 11.2**
  
  - [x] 11.5 Write property test for token limit error
    - **Property 31: Token Limit Error**
    - **Validates: Requirements 11.4**
  
  - [x] 11.6 Write property test for error response format
    - **Property 32: Error Response Format**
    - **Validates: Requirements 11.6, 15.4**
  
  - [x] 11.7 Write property test for success status code
    - **Property 33: Success Status Code**
    - **Validates: Requirements 15.1**
  
  - [x] 11.8 Write property test for error status codes
    - **Property 34: Error Status Codes**
    - **Validates: Requirements 15.3**
  
  - [x] 11.9 Write property test for JSON content-type header
    - **Property 35: JSON Content-Type Header**
    - **Validates: Requirements 15.5**
  
  - [x] 11.10 Write property test for health check response
    - **Property 38: Health Check Response**
    - **Validates: Requirements 20.2, 20.3**
  
  - [x] 11.11 Write property test for health check performance
    - **Property 39: Health Check Performance**
    - **Validates: Requirements 20.4**
  
  - [x] 11.12 Write property test for unknown model pricing error
    - **Property 42: Unknown Model Pricing Error**
    - **Validates: Requirements 23.4**
  
  - [x] 11.13 Write property test for empty input validation
    - **Property 44: Empty Input Validation**
    - **Validates: Requirements 25.1**
  
  - [x] 11.14 Write property test for invalid provider validation
    - **Property 45: Invalid Provider Validation**
    - **Validates: Requirements 25.2**
  
  - [x] 11.15 Write property test for invalid compression level validation
    - **Property 46: Invalid Compression Level Validation**
    - **Validates: Requirements 25.3**
  
  - [x] 11.16 Write property test for empty API key validation
    - **Property 47: Empty API Key Validation**
    - **Validates: Requirements 25.4**

- [x] 12. Phase 4: CORS and Middleware Configuration
  - [x] 12.1 Configure CORS middleware
    - Add CORSMiddleware to FastAPI app in main.py
    - Allow origins from FRONTEND_URL environment variable and localhost:3000
    - Allow POST and GET methods
    - Allow Content-Type and Authorization headers
    - Include CORS headers in all responses
    - _Requirements: 22.1, 22.2, 22.3, 22.4, 22.5_
  
  - [x] 12.2 Write property test for CORS headers
    - **Property 41: CORS Headers**
    - **Validates: Requirements 22.5**
  
  - [x] 12.3 Write integration tests for API endpoints
    - Test /compress endpoint with valid request
    - Test /compress endpoint with invalid inputs
    - Test /health endpoint
    - Test CORS headers in responses
    - Test concurrent request handling (10+ requests)

- [x] 13. Phase 4: Configuration Hot-Reload
  - [x] 13.1 Implement configuration hot-reload for pricing and skills
    - Add reload_pricing() method to TokenEngine
    - Add reload() method to SkillRegistry
    - Implement file watching for config/pricing.json
    - Implement file watching for skills directory
    - Add background tasks for hot-reload in main.py
    - _Requirements: 12.3, 12.5_
  
  - [x] 13.2 Write property test for concurrent request handling
    - **Property 43: Concurrent Request Handling**
    - **Validates: Requirements 24.3, 24.5**
  
  - [x] 13.3 Write property test for environment variable defaults
    - **Property 40: Environment Variable Defaults**
    - **Validates: Requirements 21.5**

- [x] 14. Checkpoint - Backend API complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 15. Phase 5: Frontend Project Setup
  - [x] 15.1 Set up Next.js project structure
    - Create frontend directory with Next.js 14+ App Router
    - Create package.json with Next.js, React, TypeScript, TailwindCSS, Monaco Editor
    - Create tsconfig.json with strict mode enabled
    - Create tailwind.config.ts for responsive styling
    - Create next.config.js
    - Create .env.example with NEXT_PUBLIC_API_URL
    - Create app/layout.tsx with root layout and metadata
    - Create app/globals.css with TailwindCSS imports
    - _Requirements: 10.2, 13.3, 21.3, 21.4, 27.4_
  
  - [x] 15.2 Create TypeScript API type definitions
    - Create app/types/api.ts with TypeScript interfaces
    - Define Provider, CompressionLevel, ContentType types
    - Define CompressionRequest interface
    - Define CompressionResponse interface
    - Define ErrorResponse interface
    - _Requirements: 13.3_

- [x] 16. Phase 5: Frontend Core Components
  - [x] 16.1 Implement compression API hook
    - Create app/hooks/useCompression.ts
    - Implement compression API call logic with fetch
    - Handle loading state
    - Handle error state
    - Handle success state with response data
    - _Requirements: 8.10_
  
  - [x] 16.2 Implement token counting hook with debounce
    - Create app/hooks/useDebounce.ts for debounced input handling
    - Create app/hooks/useTokenCount.ts
    - Implement live token counting with 500ms debounce
    - Calculate estimated cost based on token count and selected model
    - _Requirements: 8.4, 8.5, 16.5_
  
  - [x] 16.3 Implement ProviderSelector component
    - Create app/components/ProviderSelector.tsx
    - Add provider selection dropdown (OpenAI, Anthropic, Local)
    - Add model selection dropdown that updates based on provider
    - Display available models per provider (OpenAI: gpt-4, gpt-4-turbo, gpt-3.5-turbo; Anthropic: claude-3-opus, claude-3-sonnet, claude-3-haiku; Local: text input)
    - Display estimated cost per 1000 tokens for selected model
    - _Requirements: 8.2, 8.3, 17.1, 17.2, 17.3, 17.4, 17.5_
  
  - [x] 16.4 Implement CompressionForm component
    - Create app/components/CompressionForm.tsx
    - Add text editor for input_text entry
    - Add compression_level selector (light, balanced, aggressive)
    - Add secure API key input field (type="password")
    - Add compress button
    - Display loading indicator during compression
    - Disable compress button while processing
    - Display live token count
    - Display estimated cost
    - Display detected content_type as badge
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 16.1, 16.2_
  
  - [x] 16.5 Write property test for live token counter update
    - **Property 24: Live Token Counter Update**
    - **Validates: Requirements 8.4, 16.5**
  
  - [x] 16.6 Write property test for cost estimation update
    - **Property 25: Cost Estimation Update**
    - **Validates: Requirements 8.5, 17.5**
  
  - [x] 16.7 Write property test for SPA behavior
    - **Property 26: SPA Behavior**
    - **Validates: Requirements 8.10**

- [x] 17. Phase 5: Monaco Editor Integration
  - [x] 17.1 Implement DiffViewer component with Monaco Editor
    - Create app/components/DiffViewer.tsx
    - Integrate Monaco Editor for diff view
    - Display side-by-side diff view (original vs compressed)
    - Highlight additions in green and deletions in red
    - Support syntax highlighting based on detected content_type
    - Add copy-to-clipboard functionality for compressed text
    - _Requirements: 8.7, 19.1, 19.2, 19.3, 19.4, 19.5_
  
  - [x] 17.2 Write property test for syntax highlighting
    - **Property 37: Syntax Highlighting**
    - **Validates: Requirements 19.4**

- [x] 18. Phase 5: Metrics and Status Components
  - [x] 18.1 Implement MetricsPanel component
    - Create app/components/MetricsPanel.tsx
    - Display original_tokens and compressed_tokens
    - Display tokens_saved
    - Display original_cost and compressed_cost
    - Display cost_saved
    - Display savings_percentage
    - Display validation_score with visual indicator
    - Display warning message if warning flag is true
    - _Requirements: 8.8, 8.9_
  
  - [x] 18.2 Implement StatusIndicator component
    - Create app/components/StatusIndicator.tsx
    - Display loading indicator during compression
    - Display error messages in visible notification
    - Display connection status to backend
    - _Requirements: 16.3, 16.4, 20.5_
  
  - [x] 18.3 Write property test for model list updates
    - **Property 36: Model List Updates**
    - **Validates: Requirements 17.1**

- [x] 19. Phase 5: Main Page Integration
  - [x] 19.1 Implement main compression interface page
    - Create app/page.tsx with main compression interface
    - Integrate CompressionForm component
    - Integrate DiffViewer component
    - Integrate MetricsPanel component
    - Integrate StatusIndicator component
    - Wire up all components with state management
    - Implement responsive layout (side-by-side on desktop, stacked on mobile)
    - _Requirements: 8.1, 8.7, 8.8, 8.9, 8.10, 27.1, 27.2, 27.3, 27.5_
  
  - [x] 19.2 Write unit tests for frontend components
    - Test CompressionForm rendering and interactions
    - Test DiffViewer rendering
    - Test MetricsPanel display
    - Test ProviderSelector model updates
    - Test StatusIndicator states

- [x] 20. Checkpoint - Frontend complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 21. Phase 6: Docker Configuration
  - [x] 21.1 Create backend Dockerfile
    - Create backend/Dockerfile
    - Use Python 3.11+ base image
    - Install dependencies from requirements.txt
    - Copy application code
    - Expose port 8000
    - Set CMD to run FastAPI with uvicorn
    - _Requirements: 10.1_
  
  - [x] 21.2 Create frontend Dockerfile
    - Create frontend/Dockerfile
    - Use Node.js base image
    - Install dependencies from package.json
    - Build Next.js application
    - Expose port 3000
    - Set CMD to run Next.js production server
    - _Requirements: 10.2_
  
  - [x] 21.3 Create docker-compose.yml
    - Create docker-compose.yml in root directory
    - Define backend service with build context, ports, environment variables, volumes
    - Define frontend service with build context, ports, environment variables, depends_on
    - Add health check for backend service
    - Configure service networking
    - _Requirements: 10.3, 10.4_
  
  - [x] 21.4 Create environment configuration files
    - Create root .env.example with BACKEND_PORT, FRONTEND_PORT, NEXT_PUBLIC_API_URL, OLLAMA_BASE_URL
    - Document all environment variables
    - _Requirements: 10.6, 21.4_
  
  - [x] 21.5 Write integration test for Docker Compose
    - Test that services start correctly with docker-compose up
    - Test inter-service communication
    - Test health check endpoint
    - Test frontend can reach backend

- [~] 22. Phase 6: Documentation
  - [ ] 22.1 Create comprehensive README documentation
    - Create README.md in root directory
    - Add project description and feature overview
    - Add step-by-step setup instructions using docker-compose
    - Document all API endpoints with request/response examples
    - Document /compress endpoint with full example
    - Document /health endpoint
    - Add instructions for adding new compression skills
    - List all supported providers and models
    - Add troubleshooting section
    - _Requirements: 28.1, 28.2, 28.3, 28.4, 28.5, 28.6_

- [x] 23. Phase 6: End-to-End Testing and Polish
  - [x] 23.1 Write end-to-end integration tests
    - Test complete compression workflow from frontend to backend
    - Test retry logic with mocked low validation scores
    - Test error propagation from provider to frontend
    - Test configuration hot-reload for pricing and skills
  
  - [x] 23.2 Manual testing and bug fixes
    - Test Docker Compose startup
    - Test frontend loads in browser
    - Test compression with OpenAI (requires real API key)
    - Test compression with Anthropic (requires real API key)
    - Test compression with Local/Ollama (if available)
    - Verify diff view displays correctly
    - Verify metrics are accurate
    - Verify error messages are user-friendly
    - Test responsive design on mobile
    - Test hot-reload for pricing and skills
    - Verify health check endpoint responds
    - Verify API documentation (OpenAPI) is accessible
  
  - [x] 23.3 Performance optimization and final polish
    - Optimize frontend bundle size
    - Lazy load Monaco Editor
    - Use React.memo for expensive components
    - Verify all timeouts are working correctly
    - Fix any remaining bugs
    - Polish UI/UX

- [x] 24. Final checkpoint - Production ready
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at major milestones
- Property tests validate universal correctness properties across randomized inputs
- Unit tests validate specific examples, edge cases, and integration points
- The implementation follows a logical dependency order: core backend → providers → API → frontend → deployment
- All sensitive data (input_text, api_key) must never be persisted or logged
- The system is designed to be stateless, privacy-first, and extensible
