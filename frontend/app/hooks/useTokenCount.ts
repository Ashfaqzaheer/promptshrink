'use client';

import { useMemo } from 'react';
import { useDebounce } from './useDebounce';
import type { Provider } from '../types/api';

// Pricing data matching backend configuration
const PRICING = {
  openai: {
    'gpt-4': { input_cost_per_1k_tokens: 0.03 },
    'gpt-4-turbo': { input_cost_per_1k_tokens: 0.01 },
    'gpt-3.5-turbo': { input_cost_per_1k_tokens: 0.0015 },
  },
  anthropic: {
    'claude-3-opus': { input_cost_per_1k_tokens: 0.015 },
    'claude-3-sonnet': { input_cost_per_1k_tokens: 0.003 },
    'claude-3-haiku': { input_cost_per_1k_tokens: 0.00025 },
  },
  gemini: {
    'gemini-2.5-pro': { input_cost_per_1k_tokens: 0.00125 },
    'gemini-2.5-flash': { input_cost_per_1k_tokens: 0.0001 },
    'gemini-2.5-flash-lite': { input_cost_per_1k_tokens: 0.00001 },
  },
  groq: {
    'llama-3.3-70b-versatile': { input_cost_per_1k_tokens: 0.00059 },
    'llama-3.1-8b-instant': { input_cost_per_1k_tokens: 0.00005 },
    'openai/gpt-oss-120b': { input_cost_per_1k_tokens: 0.00015 },
    'openai/gpt-oss-20b': { input_cost_per_1k_tokens: 0.000075 },
  },
  local: {
    default: { input_cost_per_1k_tokens: 0.0 },
  },
} as const;

interface UseTokenCountResult {
  tokenCount: number;
  estimatedCost: number;
}

/**
 * Simple token estimation based on word count and character count.
 * This is an approximation - actual token count is calculated by the backend.
 */
function estimateTokens(text: string): number {
  if (!text) return 0;
  
  // Rough estimation: ~4 characters per token on average
  // This matches tiktoken's behavior for English text
  const charCount = text.length;
  const wordCount = text.split(/\s+/).filter(w => w.length > 0).length;
  
  // Use character-based estimation with word count as a sanity check
  const charBasedEstimate = Math.ceil(charCount / 4);
  const wordBasedEstimate = Math.ceil(wordCount * 1.3);
  
  // Return the average of both methods for better accuracy
  return Math.ceil((charBasedEstimate + wordBasedEstimate) / 2);
}

export function useTokenCount(
  text: string,
  provider: Provider,
  model: string
): UseTokenCountResult {
  // Debounce text input by 500ms
  const debouncedText = useDebounce(text, 500);

  const tokenCount = useMemo(() => {
    return estimateTokens(debouncedText);
  }, [debouncedText]);

  const estimatedCost = useMemo(() => {
    if (tokenCount === 0) return 0;

    // Get pricing for the selected provider and model
    if (provider === 'local') {
      return 0;
    }

    const providerPricing = PRICING[provider];
    if (!providerPricing) return 0;

    // Use type assertion to handle dynamic model lookup
    const modelPricing = (providerPricing as Record<string, { input_cost_per_1k_tokens: number }>)[model];
    if (!modelPricing) {
      return 0;
    }

    // Calculate cost: (tokens / 1000) * rate
    return (tokenCount / 1000) * modelPricing.input_cost_per_1k_tokens;
  }, [tokenCount, provider, model]);

  return { tokenCount, estimatedCost };
}
