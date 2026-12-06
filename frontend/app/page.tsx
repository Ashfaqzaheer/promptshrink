'use client';

import { useState, useCallback, lazy, Suspense } from 'react';
import { CompressionForm } from './components/CompressionForm';
import { MetricsPanel } from './components/MetricsPanel';
import { StatusIndicator } from './components/StatusIndicator';
import { useCompression } from './hooks/useCompression';
import { useBackendStatus } from './hooks/useBackendStatus';
import type { CompressionResponse } from './types/api';

// Lazy load DiffViewer for better initial bundle size
const DiffViewer = lazy(() => import('./components/DiffViewer'));

export default function Home() {
  const [compressionResult, setCompressionResult] = useState<CompressionResponse | null>(null);
  const [originalInputText, setOriginalInputText] = useState<string>('');
  const { loading, error } = useCompression();
  const { connected } = useBackendStatus();

  const handleCompressionComplete = useCallback((result: CompressionResponse, inputText: string) => {
    setCompressionResult(result);
    setOriginalInputText(inputText);
  }, []);

  return (
    <main className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">PromptShrink</h1>
              <p className="mt-1 text-sm text-gray-600">
                Semantic compression engine for LLM prompts
              </p>
            </div>
            <div className="hidden sm:block">
              <div className="flex items-center gap-2 text-xs text-gray-500">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                <span>Reduce tokens, preserve meaning</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Status Indicator */}
        <div className="mb-6">
          <StatusIndicator loading={loading} error={error} connected={connected} />
        </div>

        {/* Two-Column Layout: Form + Results */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Column: Compression Form */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-6">
              Compression Settings
            </h2>
            <CompressionForm onCompressionComplete={handleCompressionComplete} />
          </div>

          {/* Right Column: Metrics Panel */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            {compressionResult ? (
              <MetricsPanel data={compressionResult} />
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-center py-12">
                <svg 
                  className="w-16 h-16 text-gray-300 mb-4" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" 
                  />
                </svg>
                <h3 className="text-lg font-medium text-gray-700 mb-2">
                  No Results Yet
                </h3>
                <p className="text-sm text-gray-500 max-w-sm">
                  Enter your text and click compress to see token savings, cost reduction, and validation metrics.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Full-Width Diff Viewer (appears after compression) */}
        {compressionResult && originalInputText && (
          <div className="mt-8 bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <Suspense fallback={
              <div className="flex items-center justify-center min-h-[400px]">
                <div className="text-center">
                  <svg className="animate-spin h-8 w-8 text-blue-600 mx-auto mb-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <p className="text-sm text-gray-600">Loading diff viewer...</p>
                </div>
              </div>
            }>
              <DiffViewer
                originalText={originalInputText}
                compressedText={compressionResult.compressed_text}
                contentType={compressionResult.content_type}
              />
            </Suspense>
          </div>
        )}
      </div>

      {/* Footer */}
      <footer className="mt-16 border-t border-gray-200 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <p className="text-sm text-gray-500">
              PromptShrink - Privacy-first compression with no data persistence
            </p>
            <div className="flex items-center gap-4 text-xs text-gray-400">
              <span>Supports OpenAI, Anthropic, and Local models</span>
            </div>
          </div>
        </div>
      </footer>
    </main>
  );
}
