# Requirements Document

## Introduction

PromptShrink is a semantic compression engine for LLM prompts that reduces token count and API costs while preserving semantic meaning. The system operates as a stateless web application where users provide their own API keys for compression operations. The application runs locally via Docker Compose and supports multiple LLM providers (OpenAI, Anthropic, Local/Ollama).

## Glossary

- **Compression_Engine**: The core system component that orchestrates prompt compression
- **Content_Detector**: The subsystem that identifies the type of input content
- **Skill_Registry**: The component that manages and loads compression skills
- **Compression_Skill**: A markdown file containing compression instructions for a specific content type
- **Token_Engine**: The subsystem that counts tokens and calculates costs
- **Validation_Engine**: The subsystem that verifies semantic preservation after compression
- **Provider_Adapter**: An abstraction layer for different LLM providers
- **Frontend_UI**: The web-based user interface
- **Compression_Level**: An enumeration of compression intensities (light, balanced, aggressive)
- **Content_Type**: An enumeration of detected content categories (stack_trace, log_file, code_snippet, csv_tabular, prose, diagram, mixed)
- **Validation_Score**: A numeric value between 0 and 1 indicating semantic preservation quality
- **API_Key**: User-provided authentication credential for LLM provider access

## Requirements

### Requirement 1: Prompt Compression API

**User Story:** As a developer, I want to compress my LLM prompts via an API endpoint, so that I can reduce token usage and costs programmatically.

#### Acceptance Criteria

1. THE Compression_Engine SHALL expose a POST endpoint at /compress
2. WHEN a compression request is received, THE Compression_Engine SHALL accept input_text, provider, model, api_key, and compression_level parameters
3. WHEN a compression request is received, THE Compression_Engine SHALL return compressed_text, original_tokens, compressed_tokens, tokens_saved, original_cost, compressed_cost, cost_saved, content_type, and validation_score
4. THE Compression_Engine SHALL process requests without storing input_text or api_key
5. WHEN compression completes, THE Compression_Engine SHALL return results within 30 seconds for inputs up to 100,000 tokens

### Requirement 2: Content Type Detection

**User Story:** As a user, I want the system to automatically detect my content type, so that appropriate compression strategies are applied.

#### Acceptance Criteria

1. WHEN input_text is received, THE Content_Detector SHALL analyze the text and determine its Content_Type
2. THE Content_Detector SHALL support detection of stack_trace, log_file, code_snippet, csv_tabular, prose, diagram, and mixed content types
3. THE Content_Detector SHALL use rule-based pattern matching with regular expressions and heuristics
4. WHEN multiple content patterns are detected, THE Content_Detector SHALL classify the content as mixed
5. THE Content_Detector SHALL return the detected Content_Type within 100 milliseconds

### Requirement 3: Skill-Based Compression

**User Story:** As a system administrator, I want compression strategies to be modular and extensible, so that new content types can be supported without code changes.

#### Acceptance Criteria

1. THE Skill_Registry SHALL load compression skills from the skills directory at startup
2. THE Skill_Registry SHALL parse the skills-registry.yaml configuration file
3. WHEN a Content_Type is identified, THE Skill_Registry SHALL retrieve the corresponding Compression_Skill
4. THE Compression_Skill SHALL be formatted as a markdown file containing compression instructions
5. WHEN a Compression_Skill is loaded, THE Compression_Engine SHALL inject the skill instructions into the LLM compression prompt
6. THE Skill_Registry SHALL support skills for stack_trace, log_file, code_snippet, csv_tabular, prose, diagram, and mixed content types

### Requirement 4: Token Counting and Cost Calculation

**User Story:** As a user, I want to see accurate token counts and cost savings, so that I can measure the value of compression.

#### Acceptance Criteria

1. THE Token_Engine SHALL use the tiktoken library for token counting
2. WHEN text is provided, THE Token_Engine SHALL count tokens for both original and compressed text
3. THE Token_Engine SHALL load pricing data from config/pricing.json
4. WHEN tokens are counted, THE Token_Engine SHALL calculate cost using the formula: (tokens / 1000) * model_rate
5. THE Token_Engine SHALL compute tokens_saved as original_tokens minus compressed_tokens
6. THE Token_Engine SHALL compute cost_saved as original_cost minus compressed_cost
7. THE Token_Engine SHALL compute savings_percentage as (tokens_saved / original_tokens) * 100

### Requirement 5: Semantic Validation

**User Story:** As a user, I want to verify that compression preserves meaning, so that I can trust the compressed output.

#### Acceptance Criteria

1. WHEN compression completes, THE Validation_Engine SHALL compare the original and compressed text for semantic equivalence
2. THE Validation_Engine SHALL send a comparison prompt to the LLM provider
3. THE Validation_Engine SHALL return a Validation_Score between 0 and 1
4. IF the Validation_Score is below 0.85, THEN THE Compression_Engine SHALL retry compression with a lower compression level
5. IF the Validation_Score remains below 0.85 after retry, THEN THE Compression_Engine SHALL return the result with a warning flag
6. THE Validation_Engine SHALL complete validation within 10 seconds

### Requirement 6: Multi-Provider Support

**User Story:** As a user, I want to use different LLM providers, so that I can choose based on cost, performance, or availability.

#### Acceptance Criteria

1. THE Provider_Adapter SHALL define a common interface with compress() and validate() methods
2. THE Compression_Engine SHALL support OpenAI, Anthropic, and Local (Ollama-compatible) providers
3. WHEN a provider is specified, THE Provider_Adapter SHALL route requests to the appropriate implementation
4. THE Provider_Adapter SHALL use the user-provided API_Key for authentication
5. THE Provider_Adapter SHALL handle provider-specific error responses and normalize them to a common format
6. THE Compression_Engine SHALL not contain provider-specific logic outside the Provider_Adapter

### Requirement 7: Compression Level Control

**User Story:** As a user, I want to control compression intensity, so that I can balance token savings against semantic preservation.

#### Acceptance Criteria

1. THE Compression_Engine SHALL support three Compression_Level values: light, balanced, and aggressive
2. WHEN compression_level is light, THE Compression_Engine SHALL prioritize semantic preservation over token reduction
3. WHEN compression_level is balanced, THE Compression_Engine SHALL balance semantic preservation and token reduction equally
4. WHEN compression_level is aggressive, THE Compression_Engine SHALL prioritize maximum token reduction
5. THE Compression_Engine SHALL include the Compression_Level in the compression prompt sent to the LLM

### Requirement 8: Frontend User Interface

**User Story:** As a user, I want an intuitive web interface, so that I can compress prompts without writing code.

#### Acceptance Criteria

1. THE Frontend_UI SHALL provide a text editor for input_text entry
2. THE Frontend_UI SHALL provide selectors for provider, model, and compression_level
3. THE Frontend_UI SHALL provide a secure input field for API_Key entry
4. THE Frontend_UI SHALL display a live token count as the user types
5. THE Frontend_UI SHALL display estimated cost based on current token count and selected model
6. THE Frontend_UI SHALL display the detected Content_Type as a badge
7. WHEN compression completes, THE Frontend_UI SHALL display compressed output in a side-by-side diff view using Monaco Editor
8. WHEN compression completes, THE Frontend_UI SHALL display the Validation_Score
9. WHEN compression completes, THE Frontend_UI SHALL display savings metrics including tokens_saved, cost_saved, and savings_percentage
10. THE Frontend_UI SHALL make API calls without requiring page reload

### Requirement 9: Security and Privacy

**User Story:** As a security-conscious user, I want my data to remain private, so that sensitive prompts are not exposed.

#### Acceptance Criteria

1. THE Compression_Engine SHALL process requests without persisting input_text to disk or database
2. THE Compression_Engine SHALL process requests without persisting API_Key to disk or database
3. THE Compression_Engine SHALL not log input_text content
4. THE Compression_Engine SHALL operate in a stateless manner where each request is independent
5. THE Frontend_UI SHALL transmit API_Key over HTTPS only when deployed in production
6. THE Compression_Engine SHALL clear sensitive data from memory after request completion

### Requirement 10: Docker Deployment

**User Story:** As a user, I want to run the application locally with a single command, so that I can start using it immediately.

#### Acceptance Criteria

1. THE Compression_Engine SHALL provide a Dockerfile for the backend service
2. THE Frontend_UI SHALL provide a Dockerfile for the frontend service
3. THE application SHALL provide a docker-compose.yml file that orchestrates both services
4. WHEN the user runs docker-compose up --build, THE application SHALL start both backend and frontend services
5. WHEN the application starts, THE Frontend_UI SHALL be accessible via a web browser
6. THE application SHALL provide a .env.example file with required environment variable templates

### Requirement 11: Error Handling

**User Story:** As a user, I want clear error messages, so that I can understand and resolve issues quickly.

#### Acceptance Criteria

1. WHEN an invalid API_Key is provided, THE Compression_Engine SHALL return an error with message "Invalid API key for provider"
2. WHEN an unsupported model is specified, THE Compression_Engine SHALL return an error with message "Model not supported for provider"
3. WHEN the LLM provider is unavailable, THE Compression_Engine SHALL return an error with message "Provider service unavailable"
4. WHEN input_text exceeds provider token limits, THE Compression_Engine SHALL return an error with message "Input exceeds maximum token limit"
5. WHEN a network timeout occurs, THE Compression_Engine SHALL return an error with message "Request timeout"
6. THE Compression_Engine SHALL return all errors in a structured JSON format with status_code and error_message fields

### Requirement 12: Configuration Management

**User Story:** As a system administrator, I want pricing and model configurations to be externalized, so that they can be updated without code changes.

#### Acceptance Criteria

1. THE Token_Engine SHALL load pricing data from config/pricing.json at startup
2. THE config/pricing.json file SHALL contain pricing information for all supported models
3. WHEN config/pricing.json is updated, THE Token_Engine SHALL reload pricing data without requiring application restart
4. THE skills-registry.yaml file SHALL map Content_Type values to Compression_Skill file paths
5. WHEN skills-registry.yaml is updated, THE Skill_Registry SHALL reload the registry without requiring application restart

### Requirement 13: Type Safety and Code Quality

**User Story:** As a developer, I want the codebase to be maintainable and type-safe, so that bugs are caught early and code is easy to understand.

#### Acceptance Criteria

1. THE Compression_Engine SHALL use Python type hints for all function signatures and class attributes
2. THE Compression_Engine SHALL use Pydantic models for request and response validation
3. THE Frontend_UI SHALL use TypeScript with strict mode enabled
4. THE Compression_Engine SHALL follow SOLID principles for class design
5. THE Compression_Engine SHALL use async/await patterns for I/O operations

### Requirement 14: Compression Skills Content

**User Story:** As a user, I want effective compression for different content types, so that I achieve maximum token savings appropriate to my content.

#### Acceptance Criteria

1. THE Compression_Skill for stack_trace SHALL include instructions to remove duplicate frames, consolidate paths, and preserve error messages
2. THE Compression_Skill for log_file SHALL include instructions to remove timestamps, deduplicate entries, and preserve error patterns
3. THE Compression_Skill for code_snippet SHALL include instructions to remove comments, simplify variable names, and preserve logic
4. THE Compression_Skill for csv_tabular SHALL include instructions to abbreviate headers and use compact notation
5. THE Compression_Skill for prose SHALL include instructions to remove redundancy and use concise phrasing
6. THE Compression_Skill for diagram SHALL include instructions to use compact notation and abbreviations
7. THE Compression_Skill for mixed SHALL include instructions to apply appropriate strategies per content section

### Requirement 15: API Response Format

**User Story:** As an API consumer, I want consistent response formats, so that I can reliably parse results.

#### Acceptance Criteria

1. WHEN compression succeeds, THE Compression_Engine SHALL return HTTP status code 200
2. WHEN compression succeeds, THE Compression_Engine SHALL return a JSON response with all required fields
3. WHEN an error occurs, THE Compression_Engine SHALL return an appropriate HTTP status code (400 for client errors, 500 for server errors, 502 for provider errors)
4. WHEN an error occurs, THE Compression_Engine SHALL return a JSON response with error_message and status_code fields
5. THE Compression_Engine SHALL set Content-Type header to application/json for all responses

### Requirement 16: Frontend State Management

**User Story:** As a user, I want the UI to provide immediate feedback, so that I understand what the system is doing.

#### Acceptance Criteria

1. WHEN the user clicks compress, THE Frontend_UI SHALL display a loading indicator
2. WHILE compression is in progress, THE Frontend_UI SHALL disable the compress button
3. WHEN compression completes, THE Frontend_UI SHALL remove the loading indicator and display results
4. WHEN an error occurs, THE Frontend_UI SHALL display the error message in a visible notification
5. THE Frontend_UI SHALL update the live token counter within 500 milliseconds of text input changes

### Requirement 17: Model and Provider Configuration

**User Story:** As a user, I want to select from available models per provider, so that I can optimize for my specific use case.

#### Acceptance Criteria

1. THE Frontend_UI SHALL display available models based on the selected provider
2. WHEN OpenAI is selected, THE Frontend_UI SHALL offer models including gpt-4, gpt-4-turbo, and gpt-3.5-turbo
3. WHEN Anthropic is selected, THE Frontend_UI SHALL offer models including claude-3-opus, claude-3-sonnet, and claude-3-haiku
4. WHEN Local is selected, THE Frontend_UI SHALL provide a text input for custom model name
5. THE Frontend_UI SHALL display estimated cost per 1000 tokens for the selected model

### Requirement 18: Compression Retry Logic

**User Story:** As a user, I want the system to automatically improve compression quality, so that I get the best possible results.

#### Acceptance Criteria

1. WHEN the Validation_Score is below 0.85, THE Compression_Engine SHALL retry compression with the next lower Compression_Level
2. IF compression_level is aggressive and Validation_Score is below 0.85, THEN THE Compression_Engine SHALL retry with balanced
3. IF compression_level is balanced and Validation_Score is below 0.85, THEN THE Compression_Engine SHALL retry with light
4. IF compression_level is light and Validation_Score is below 0.85, THEN THE Compression_Engine SHALL return the result with a warning flag
5. THE Compression_Engine SHALL limit retries to a maximum of 2 attempts

### Requirement 19: Monaco Editor Integration

**User Story:** As a user, I want to see differences between original and compressed text, so that I can verify the compression quality.

#### Acceptance Criteria

1. THE Frontend_UI SHALL use Monaco Editor for text input and output display
2. WHEN compression completes, THE Frontend_UI SHALL display a side-by-side diff view
3. THE Frontend_UI SHALL highlight additions in green and deletions in red in the diff view
4. THE Frontend_UI SHALL support syntax highlighting based on detected Content_Type
5. THE Frontend_UI SHALL allow users to copy compressed text to clipboard

### Requirement 20: Health Check and Monitoring

**User Story:** As a DevOps engineer, I want to monitor application health, so that I can ensure the service is running correctly.

#### Acceptance Criteria

1. THE Compression_Engine SHALL expose a GET endpoint at /health
2. WHEN the /health endpoint is called, THE Compression_Engine SHALL return HTTP status code 200 if operational
3. WHEN the /health endpoint is called, THE Compression_Engine SHALL return a JSON response with status field set to "healthy"
4. THE Compression_Engine SHALL respond to health checks within 100 milliseconds
5. THE Frontend_UI SHALL display connection status to the backend

### Requirement 21: Environment Configuration

**User Story:** As a user, I want to configure the application via environment variables, so that I can customize deployment settings.

#### Acceptance Criteria

1. THE Compression_Engine SHALL read configuration from environment variables
2. THE Compression_Engine SHALL support BACKEND_PORT environment variable for port configuration
3. THE Frontend_UI SHALL support NEXT_PUBLIC_API_URL environment variable for backend URL configuration
4. THE application SHALL provide a .env.example file documenting all available environment variables
5. WHEN required environment variables are missing, THE application SHALL use sensible defaults

### Requirement 22: CORS Configuration

**User Story:** As a frontend developer, I want the backend to accept requests from the frontend, so that the application functions correctly.

#### Acceptance Criteria

1. THE Compression_Engine SHALL configure CORS to accept requests from the Frontend_UI origin
2. THE Compression_Engine SHALL allow POST and GET methods in CORS configuration
3. THE Compression_Engine SHALL allow Content-Type and Authorization headers in CORS configuration
4. WHEN running locally, THE Compression_Engine SHALL accept requests from localhost origins
5. THE Compression_Engine SHALL include appropriate CORS headers in all responses

### Requirement 23: Pricing Configuration Format

**User Story:** As a system administrator, I want pricing data to be easily maintainable, so that I can update costs as providers change pricing.

#### Acceptance Criteria

1. THE config/pricing.json file SHALL contain a JSON object mapping provider names to model pricing
2. THE config/pricing.json file SHALL include input_cost_per_1k_tokens and output_cost_per_1k_tokens for each model
3. THE Token_Engine SHALL parse the pricing configuration at startup
4. WHEN a model is not found in pricing configuration, THE Token_Engine SHALL return an error with message "Pricing not available for model"
5. THE config/pricing.json file SHALL include pricing for all models listed in Requirement 17

### Requirement 24: Async Request Processing

**User Story:** As a user, I want the system to handle multiple requests efficiently, so that performance remains consistent under load.

#### Acceptance Criteria

1. THE Compression_Engine SHALL use async/await patterns for all I/O operations
2. THE Compression_Engine SHALL use httpx async client for LLM provider API calls
3. THE Compression_Engine SHALL process multiple concurrent requests without blocking
4. THE Compression_Engine SHALL use FastAPI's async request handlers
5. THE Compression_Engine SHALL handle at least 10 concurrent compression requests

### Requirement 25: Input Validation

**User Story:** As a user, I want clear feedback on invalid inputs, so that I can correct mistakes quickly.

#### Acceptance Criteria

1. WHEN input_text is empty, THE Compression_Engine SHALL return an error with message "Input text is required"
2. WHEN provider is not one of openai, anthropic, or local, THE Compression_Engine SHALL return an error with message "Invalid provider"
3. WHEN compression_level is not one of light, balanced, or aggressive, THE Compression_Engine SHALL return an error with message "Invalid compression level"
4. WHEN api_key is empty, THE Compression_Engine SHALL return an error with message "API key is required"
5. THE Compression_Engine SHALL validate all inputs using Pydantic models before processing

### Requirement 26: Skill Registry Format

**User Story:** As a developer, I want the skill registry to be human-readable, so that I can easily add or modify skills.

#### Acceptance Criteria

1. THE skills-registry.yaml file SHALL map Content_Type values to skill file paths
2. THE skills-registry.yaml file SHALL use YAML format with content_type as keys and file_path as values
3. WHEN the Skill_Registry loads, THE Skill_Registry SHALL validate that all referenced skill files exist
4. WHEN a skill file is missing, THE Skill_Registry SHALL log a warning and continue with available skills
5. THE Skill_Registry SHALL support adding new skills by adding entries to skills-registry.yaml

### Requirement 27: Frontend Responsive Design

**User Story:** As a user, I want the interface to work on different screen sizes, so that I can use it on various devices.

#### Acceptance Criteria

1. THE Frontend_UI SHALL use responsive layout that adapts to screen width
2. WHEN screen width is below 768 pixels, THE Frontend_UI SHALL stack the diff view vertically
3. WHEN screen width is above 768 pixels, THE Frontend_UI SHALL display the diff view side-by-side
4. THE Frontend_UI SHALL use TailwindCSS for responsive styling
5. THE Frontend_UI SHALL remain functional on screen widths from 320 pixels to 2560 pixels

### Requirement 28: README Documentation

**User Story:** As a new user, I want clear setup instructions, so that I can start using PromptShrink quickly.

#### Acceptance Criteria

1. THE application SHALL provide a README.md file in the root directory
2. THE README.md file SHALL include a project description and feature overview
3. THE README.md file SHALL include step-by-step setup instructions using docker-compose
4. THE README.md file SHALL document all API endpoints with request and response examples
5. THE README.md file SHALL include instructions for adding new compression skills
6. THE README.md file SHALL list all supported providers and models

### Requirement 29: Structured Logging

**User Story:** As a developer, I want structured logs for debugging, so that I can troubleshoot issues efficiently.

#### Acceptance Criteria

1. THE Compression_Engine SHALL log all API requests with timestamp, endpoint, and status_code
2. THE Compression_Engine SHALL log compression operations with Content_Type, Compression_Level, and token metrics
3. THE Compression_Engine SHALL log errors with error_message and stack trace
4. THE Compression_Engine SHALL not log input_text or API_Key values
5. THE Compression_Engine SHALL use structured JSON logging format

### Requirement 30: Provider Adapter Interface

**User Story:** As a developer, I want a clear provider interface, so that adding new providers is straightforward.

#### Acceptance Criteria

1. THE Provider_Adapter SHALL define an abstract base class with compress() and validate() methods
2. THE compress() method SHALL accept prompt, model, and api_key parameters and return compressed text
3. THE validate() method SHALL accept original_text, compressed_text, model, and api_key parameters and return a Validation_Score
4. THE Provider_Adapter implementations SHALL raise a ProviderError exception for provider-specific failures
5. THE Provider_Adapter implementations SHALL handle rate limiting with exponential backoff up to 3 retries
