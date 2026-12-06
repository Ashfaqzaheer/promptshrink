/**
 * TypeScript API Type Definitions for PromptShrink
 * 
 * These types match the backend Pydantic models exactly.
 */

/**
 * Supported LLM providers
 */
export type Provider = 'openai' | 'anthropic' | 'gemini' | 'groq' | 'local';

/**
 * Compression intensity levels
 */
export type CompressionLevel = 'light' | 'balanced' | 'aggressive';

/**
 * Detected content types
 */
export type ContentType = 
  | 'stack_trace'
  | 'log_file'
  | 'code_snippet'
  | 'csv_tabular'
  | 'prose'
  | 'diagram'
  | 'mixed';

/**
 * Request model for compression endpoint
 */
export interface CompressionRequest {
  /** Text to compress */
  input_text: string;
  /** LLM provider */
  provider: Provider;
  /** Model identifier */
  model: string;
  /** Provider API key */
  api_key: string;
  /** Compression intensity (defaults to 'balanced') */
  compression_level: CompressionLevel;
}

/**
 * Response model for successful compression
 */
export interface CompressionResponse {
  /** Compressed output */
  compressed_text: string;
  /** Original token count */
  original_tokens: number;
  /** Compressed token count */
  compressed_tokens: number;
  /** Tokens reduced */
  tokens_saved: number;
  /** Original cost in USD */
  original_cost: number;
  /** Compressed cost in USD */
  compressed_cost: number;
  /** Cost reduction in USD */
  cost_saved: number;
  /** Percentage saved */
  savings_percentage: number;
  /** Detected content type */
  content_type: ContentType;
  /** Semantic preservation score (0.0 to 1.0) */
  validation_score: number;
  /** True if validation score < 0.85 */
  warning: boolean;
}

/**
 * Response model for errors
 */
export interface ErrorResponse {
  /** Human-readable error message */
  error_message: string;
  /** HTTP status code */
  status_code: number;
}

/**
 * Response model for health check endpoint
 */
export interface HealthResponse {
  /** Service health status */
  status: string;
}


/**
 * Request model for connection validation endpoint
 */
export interface ConnectionValidationRequest {
  /** LLM provider to test */
  provider: Provider;
  /** Model identifier */
  model: string;
  /** Provider API key */
  api_key: string;
}

/**
 * Response model for connection validation
 */
export interface ConnectionValidationResponse {
  /** Connection status */
  status: 'connected' | 'failed';
  /** Additional information */
  message: string;
}
