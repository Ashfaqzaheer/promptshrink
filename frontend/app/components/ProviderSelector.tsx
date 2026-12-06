'use client';

import { memo } from 'react';
import type { Provider, CompressionLevel } from '../types/api';

interface ProviderSelectorProps {
  provider: Provider;
  model: string;
  compressionLevel: CompressionLevel;
  onProviderChange: (provider: Provider) => void;
  onModelChange: (model: string) => void;
  onCompressionLevelChange: (level: CompressionLevel) => void;
}

const PROVIDER_MODELS = {
  openai: ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo'],
  anthropic: ['claude-3-opus', 'claude-3-sonnet', 'claude-3-haiku'],
  gemini: ['gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-pro'],
  groq: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'openai/gpt-oss-120b', 'openai/gpt-oss-20b'],
  local: [], // Local uses text input
} as const;

const MODEL_PRICING = {
  'gpt-4': 0.03,
  'gpt-4-turbo': 0.01,
  'gpt-3.5-turbo': 0.0015,
  'claude-3-opus': 0.015,
  'claude-3-sonnet': 0.003,
  'claude-3-haiku': 0.00025,
  'gemini-1.5-pro': 0.00125,
  'gemini-1.5-flash': 0.0001,
  'gemini-pro': 0.0005,
  'llama-3.3-70b-versatile': 0.00059,
  'llama-3.1-8b-instant': 0.00005,
  'openai/gpt-oss-120b': 0.00015,
  'openai/gpt-oss-20b': 0.000075,
} as const;

export const ProviderSelector = memo(function ProviderSelector({
  provider,
  model,
  compressionLevel,
  onProviderChange,
  onModelChange,
  onCompressionLevelChange,
}: ProviderSelectorProps) {
  const availableModels = PROVIDER_MODELS[provider];
  const isLocalProvider = provider === 'local';
  const modelPrice = MODEL_PRICING[model as keyof typeof MODEL_PRICING];

  const handleProviderChange = (newProvider: Provider) => {
    onProviderChange(newProvider);
    // Auto-select first model for the new provider
    if (newProvider !== 'local') {
      const firstModel = PROVIDER_MODELS[newProvider][0];
      onModelChange(firstModel);
    } else {
      onModelChange('');
    }
  };

  return (
    <div className="space-y-4">
      {/* Provider Selection */}
      <div>
        <label htmlFor="provider" className="block text-sm font-medium text-gray-700 mb-1">
          Provider
        </label>
        <select
          id="provider"
          value={provider}
          onChange={(e) => handleProviderChange(e.target.value as Provider)}
          className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        >
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="gemini">Google Gemini</option>
          <option value="groq">Groq</option>
          <option value="local">Local (Ollama)</option>
        </select>
      </div>

      {/* Model Selection */}
      <div>
        <label htmlFor="model" className="block text-sm font-medium text-gray-700 mb-1">
          Model
        </label>
        {isLocalProvider ? (
          <>
            <input
              type="text"
              id="model"
              value={model}
              onChange={(e) => onModelChange(e.target.value)}
              placeholder="Enter model name with tag (e.g., llama3.2:1b)"
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            <p className="mt-1 text-xs text-gray-500">
              Free (local inference). Include the tag (e.g., llama3.2:1b, mistral:latest)
            </p>
          </>
        ) : (
          <>
            <select
              id="model"
              value={model}
              onChange={(e) => onModelChange(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              {availableModels.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            {modelPrice !== undefined && (
              <p className="mt-1 text-xs text-gray-500">
                ${modelPrice.toFixed(4)} per 1K tokens
              </p>
            )}
          </>
        )}
      </div>

      {/* Compression Level */}
      <div>
        <label htmlFor="compression-level" className="block text-sm font-medium text-gray-700 mb-1">
          Compression Level
        </label>
        <select
          id="compression-level"
          value={compressionLevel}
          onChange={(e) => onCompressionLevelChange(e.target.value as CompressionLevel)}
          className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        >
          <option value="light">Light - Prioritize semantic preservation</option>
          <option value="balanced">Balanced - Balance preservation and reduction</option>
          <option value="aggressive">Aggressive - Maximize token reduction</option>
        </select>
      </div>
    </div>
  );
});
