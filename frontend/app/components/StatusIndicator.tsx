'use client';

import { useState, useEffect, memo } from 'react';

interface StatusIndicatorProps {
  /** Whether compression is in progress */
  loading: boolean;
  /** Error message to display, or null if no error */
  error: string | null;
  /** Backend connection status */
  connected: boolean;
}

/**
 * StatusIndicator Component
 * 
 * Provides visual feedback about application state:
 * - Loading spinner during compression
 * - Error notifications with dismiss functionality
 * - Backend connection status indicator
 * 
 * Optimized with React.memo to prevent unnecessary re-renders
 */
export const StatusIndicator = memo(function StatusIndicator({ loading, error, connected }: StatusIndicatorProps) {
  const [showError, setShowError] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Update error display when error prop changes
  useEffect(() => {
    if (error) {
      setErrorMessage(error);
      setShowError(true);
    }
  }, [error]);

  const handleDismissError = () => {
    setShowError(false);
    // Clear error message after animation completes
    setTimeout(() => setErrorMessage(null), 300);
  };

  return (
    <div className="space-y-4">
      {/* Loading Indicator */}
      {loading && (
        <div className="flex items-center justify-center p-4 bg-blue-50 border border-blue-200 rounded-md transition-all duration-300">
          <svg 
            className="animate-spin h-5 w-5 text-blue-600 mr-3" 
            xmlns="http://www.w3.org/2000/svg" 
            fill="none" 
            viewBox="0 0 24 24"
          >
            <circle 
              className="opacity-25" 
              cx="12" 
              cy="12" 
              r="10" 
              stroke="currentColor" 
              strokeWidth="4"
            />
            <path 
              className="opacity-75" 
              fill="currentColor" 
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
          <span className="text-sm font-medium text-blue-800">
            Compressing your prompt...
          </span>
        </div>
      )}

      {/* Error Notification */}
      {showError && errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-md transition-all duration-300">
          <div className="flex items-start justify-between">
            <div className="flex items-start">
              <svg 
                className="w-5 h-5 text-red-600 mt-0.5 mr-3 flex-shrink-0" 
                fill="currentColor" 
                viewBox="0 0 20 20"
              >
                <path 
                  fillRule="evenodd" 
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" 
                  clipRule="evenodd" 
                />
              </svg>
              <div>
                <h3 className="text-sm font-medium text-red-800">
                  Error
                </h3>
                <p className="mt-1 text-sm text-red-700">
                  {errorMessage}
                </p>
              </div>
            </div>
            <button
              onClick={handleDismissError}
              className="ml-4 flex-shrink-0 inline-flex text-red-400 hover:text-red-600 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 rounded transition-colors"
              aria-label="Dismiss error"
            >
              <svg className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                <path 
                  fillRule="evenodd" 
                  d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" 
                  clipRule="evenodd" 
                />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* Connection Status */}
      <div className="flex items-center justify-between p-3 bg-gray-50 border border-gray-200 rounded-md">
        <div className="flex items-center">
          <span className="text-xs font-medium text-gray-600 mr-2">
            Backend Status:
          </span>
          <div className="flex items-center">
            <span 
              className={`inline-block w-2 h-2 rounded-full mr-2 transition-colors duration-300 ${
                connected ? 'bg-green-500' : 'bg-red-500'
              }`}
              aria-label={connected ? 'Connected' : 'Disconnected'}
            />
            <span className={`text-xs font-medium ${
              connected ? 'text-green-700' : 'text-red-700'
            }`}>
              {connected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
        </div>
        {!connected && (
          <span className="text-xs text-gray-500">
            Check backend service
          </span>
        )}
      </div>
    </div>
  );
});
