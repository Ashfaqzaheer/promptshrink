'use client';

import React, { useState } from 'react';
import { ContentType } from '../types/api';

interface SimpleDiffViewerProps {
  originalText: string;
  compressedText: string;
  contentType: ContentType;
}

export default function SimpleDiffViewer({ 
  originalText, 
  compressedText, 
  contentType 
}: SimpleDiffViewerProps) {
  const [copySuccess, setCopySuccess] = useState(false);

  const handleCopyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(compressedText);
      setCopySuccess(true);
      setTimeout(() => setCopySuccess(false), 2000);
    } catch (err) {
      console.error('Failed to copy text:', err);
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header with copy button */}
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-semibold text-gray-800">
          Diff View
        </h2>
        <button
          onClick={handleCopyToClipboard}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
          aria-label="Copy compressed text to clipboard"
        >
          {copySuccess ? (
            <span className="flex items-center gap-2">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              Copied!
            </span>
          ) : (
            <span className="flex items-center gap-2">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              Copy Compressed
            </span>
          )}
        </button>
      </div>

      {/* Side-by-side text comparison */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-4 min-h-[400px] md:min-h-[600px]">
        {/* Original Text */}
        <div className="flex flex-col border border-gray-300 rounded-lg overflow-hidden bg-red-50">
          <div className="bg-red-100 border-b border-red-300 px-4 py-2">
            <h3 className="text-sm font-semibold text-red-800">Original Text</h3>
          </div>
          <div className="flex-1 overflow-auto p-4">
            <pre className="text-sm font-mono whitespace-pre-wrap break-words text-gray-800">
              {originalText}
            </pre>
          </div>
        </div>

        {/* Compressed Text */}
        <div className="flex flex-col border border-gray-300 rounded-lg overflow-hidden bg-green-50">
          <div className="bg-green-100 border-b border-green-300 px-4 py-2">
            <h3 className="text-sm font-semibold text-green-800">Compressed Text</h3>
          </div>
          <div className="flex-1 overflow-auto p-4">
            <pre className="text-sm font-mono whitespace-pre-wrap break-words text-gray-800">
              {compressedText}
            </pre>
          </div>
        </div>
      </div>

      {/* Legend */}
      <div className="mt-4 flex gap-6 text-sm text-gray-600">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-red-100 border border-red-300 rounded"></div>
          <span>Original (Removed)</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-green-100 border border-green-300 rounded"></div>
          <span>Compressed (Result)</span>
        </div>
      </div>
    </div>
  );
}
