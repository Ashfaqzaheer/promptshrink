'use client';

import React, { useState, useEffect } from 'react';
import { DiffEditor, loader } from '@monaco-editor/react';
import { ContentType } from '../types/api';
import SimpleDiffViewer from './SimpleDiffViewer';

// Configure Monaco Editor to use CDN
if (typeof window !== 'undefined') {
  loader.config({
    paths: {
      vs: 'https://cdn.jsdelivr.net/npm/monaco-editor@0.45.0/min/vs'
    }
  });
}

interface DiffViewerProps {
  /** Original input text */
  originalText: string;
  /** Compressed output text */
  compressedText: string;
  /** Detected content type for syntax highlighting */
  contentType: ContentType;
}

/**
 * DiffViewer Component
 * 
 * Displays side-by-side diff view using Monaco Editor with:
 * - Syntax highlighting based on content type
 * - Green highlights for additions, red for deletions
 * - Copy-to-clipboard functionality
 * - Responsive layout (side-by-side on desktop, stacked on mobile)
 */
export default function DiffViewer({ 
  originalText, 
  compressedText, 
  contentType 
}: DiffViewerProps) {
  const [copySuccess, setCopySuccess] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [isEditorReady, setIsEditorReady] = useState(false);
  const [editorError, setEditorError] = useState(false);
  const [useSimpleViewer, setUseSimpleViewer] = useState(false);

  // Handle responsive layout
  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768);
    };
    
    checkMobile();
    window.addEventListener('resize', checkMobile);
    
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Timeout for Monaco Editor loading
  useEffect(() => {
    const timeout = setTimeout(() => {
      if (!isEditorReady && !editorError) {
        console.warn('Monaco Editor loading timeout, falling back to simple viewer');
        setUseSimpleViewer(true);
      }
    }, 10000); // 10 second timeout

    return () => clearTimeout(timeout);
  }, [isEditorReady, editorError]);

  // Map content types to Monaco Editor language identifiers
  const getLanguage = (type: ContentType): string => {
    const languageMap: Record<ContentType, string> = {
      'stack_trace': 'plaintext',
      'log_file': 'log',
      'code_snippet': 'typescript', // Default to TypeScript, could be enhanced
      'csv_tabular': 'csv',
      'prose': 'markdown',
      'diagram': 'plaintext',
      'mixed': 'plaintext',
    };
    return languageMap[type] || 'plaintext';
  };

  // Copy compressed text to clipboard
  const handleCopyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(compressedText);
      setCopySuccess(true);
      setTimeout(() => setCopySuccess(false), 2000);
    } catch (err) {
      console.error('Failed to copy text:', err);
    }
  };

  const language = getLanguage(contentType);

  // Use simple viewer if Monaco fails or on mobile for better performance
  if (useSimpleViewer || editorError) {
    return <SimpleDiffViewer 
      originalText={originalText} 
      compressedText={compressedText} 
      contentType={contentType} 
    />;
  }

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

      {/* Monaco Diff Editor */}
      <div className="flex-1 border border-gray-300 rounded-lg overflow-hidden min-h-[400px] md:min-h-[600px] relative">
        {!isEditorReady && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-50 z-10">
            <div className="text-center">
              <svg className="animate-spin h-8 w-8 text-blue-600 mx-auto mb-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <p className="text-sm text-gray-600">Loading diff viewer...</p>
            </div>
          </div>
        )}
        <DiffEditor
          original={originalText}
          modified={compressedText}
          language={language}
          theme="vs-light"
          options={{
            readOnly: true,
            renderSideBySide: !isMobile, // Side-by-side on desktop, stacked on mobile
            enableSplitViewResizing: !isMobile,
            renderOverviewRuler: true,
            scrollBeyondLastLine: false,
            minimap: { enabled: !isMobile }, // Minimap only on desktop
            fontSize: 14,
            wordWrap: 'on',
            diffWordWrap: 'on',
            // Highlight additions in green, deletions in red (Monaco default)
            renderIndicators: true,
            originalEditable: false,
          }}
          height="100%"
          onMount={() => {
            setIsEditorReady(true);
            console.log('Monaco Editor mounted successfully');
          }}
          loading={<div />}
          onError={(error) => {
            console.error('Monaco Editor error:', error);
            setEditorError(true);
            setUseSimpleViewer(true);
          }}
        />
      </div>

      {/* Legend */}
      <div className="mt-4 flex gap-6 text-sm text-gray-600">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-red-100 border border-red-300 rounded"></div>
          <span>Removed</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-green-100 border border-green-300 rounded"></div>
          <span>Added</span>
        </div>
      </div>
    </div>
  );
}
