'use client';

import { useState, useEffect } from 'react';
import { ProviderSelector } from './ProviderSelector';
import { useCompression } from '../hooks/useCompression';
import { useTokenCount } from '../hooks/useTokenCount';
import type { Provider, CompressionLevel, CompressionResponse } from '../types/api';

interface CompressionFormProps {
  onCompressionComplete: (result: CompressionResponse, inputText: string) => void;
}

export function CompressionForm({ onCompressionComplete }: CompressionFormProps) {
  const [inputText, setInputText] = useState('');
  const [provider, setProvider] = useState<Provider>('openai');
  const [model, setModel] = useState('gpt-4');
  const [apiKey, setApiKey] = useState('');
  const [compressionLevel, setCompressionLevel] = useState<CompressionLevel>('balanced');

  const { compress, loading, error, data } = useCompression();
  const { tokenCount, estimatedCost } = useTokenCount(inputText, provider, model);

  // Call onCompressionComplete when data is available
  useEffect(() => {
    if (data && !loading) {
      onCompressionComplete(data, inputText);
    }
  }, [data, loading, inputText, onCompressionComplete]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!inputText.trim()) {
      alert('Please enter text to compress');
      return;
    }

    if (!apiKey.trim() && provider !== 'local') {
      alert('Please enter your API key');
      return;
    }

    await compress({
      input_text: inputText,
      provider,
      model,
      api_key: apiKey,
      compression_level: compressionLevel,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Input Text Area */}
      <div>
        <label htmlFor="input-text" className="block text-sm font-medium text-gray-700 mb-1">
          Input Text
        </label>
        <textarea
          id="input-text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Enter your prompt or text to compress..."
          rows={12}
          className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 font-mono text-sm"
        />
        <div className="mt-2 flex items-center justify-between text-sm">
          <div className="flex items-center gap-4">
            <span className="text-gray-600">
              Tokens: <span className="font-semibold text-gray-900">{tokenCount.toLocaleString()}</span>
            </span>
            <span className="text-gray-600">
              Est. Cost: <span className="font-semibold text-gray-900">${estimatedCost.toFixed(4)}</span>
            </span>
          </div>
          {data && (
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
              {data.content_type.replace('_', ' ')}
            </span>
          )}
        </div>
      </div>

      {/* Provider and Model Selection */}
      <ProviderSelector
        provider={provider}
        model={model}
        compressionLevel={compressionLevel}
        onProviderChange={setProvider}
        onModelChange={setModel}
        onCompressionLevelChange={setCompressionLevel}
      />

      {/* API Key Input */}
      {provider !== 'local' && (
        <div>
          <label htmlFor="api-key" className="block text-sm font-medium text-gray-700 mb-1">
            API Key
          </label>
          <input
            type="password"
            id="api-key"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={`Enter your ${
              provider === 'openai' ? 'OpenAI' : 
              provider === 'anthropic' ? 'Anthropic' :
              provider === 'gemini' ? 'Google' :
              provider === 'groq' ? 'Groq' : ''
            } API key`}
            className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          />
          <p className="mt-1 text-xs text-gray-500">
            Your API key is never stored and only used for this request
          </p>
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Submit Button */}
      <button
        type="submit"
        disabled={loading || !inputText.trim() || (provider !== 'local' && !apiKey.trim())}
        className="w-full px-4 py-2 bg-blue-600 text-white font-medium rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
      >
        {loading ? (
          <span className="flex items-center justify-center">
            <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Compressing...
          </span>
        ) : (
          'Compress'
        )}
      </button>
    </form>
  );
}
