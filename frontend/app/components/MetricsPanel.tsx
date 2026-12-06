'use client';

import { memo } from 'react';
import type { CompressionResponse } from '../types/api';

interface MetricsPanelProps {
  /** Compression response data containing all metrics */
  data: CompressionResponse;
}

/**
 * MetricsPanel Component
 * 
 * Displays compression metrics and validation results:
 * - Token metrics (original, compressed, saved)
 * - Cost metrics (original, compressed, saved)
 * - Savings percentage
 * - Validation score with visual indicator
 * - Warning message if validation score < 0.85
 * 
 * Optimized with React.memo to prevent unnecessary re-renders
 */
export const MetricsPanel = memo(function MetricsPanel({ data }: MetricsPanelProps) {
  // Determine validation score color based on score value
  const getValidationColor = (score: number): string => {
    if (score >= 0.95) return 'text-green-700 bg-green-100 border-green-300';
    if (score >= 0.85) return 'text-yellow-700 bg-yellow-100 border-yellow-300';
    return 'text-red-700 bg-red-100 border-red-300';
  };

  const validationColorClass = getValidationColor(data.validation_score);

  return (
    <div className="space-y-6">
      {/* Header */}
      <h2 className="text-xl font-semibold text-gray-800">
        Compression Metrics
      </h2>

      {/* Warning Message */}
      {data.warning && (
        <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-md">
          <div className="flex items-start">
            <svg className="w-5 h-5 text-yellow-600 mt-0.5 mr-3" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
            </svg>
            <div>
              <h3 className="text-sm font-medium text-yellow-800">
                Low Validation Score
              </h3>
              <p className="mt-1 text-sm text-yellow-700">
                The validation score is below 0.85, indicating potential semantic meaning loss. 
                Review the compressed output carefully before use.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Token Metrics */}
      <div className="bg-white border border-gray-200 rounded-lg p-4">
        <h3 className="text-sm font-medium text-gray-700 mb-3">Token Metrics</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <p className="text-xs text-gray-500 mb-1">Original Tokens</p>
            <p className="text-2xl font-semibold text-gray-900">
              {data.original_tokens.toLocaleString()}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">Compressed Tokens</p>
            <p className="text-2xl font-semibold text-gray-900">
              {data.compressed_tokens.toLocaleString()}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">Tokens Saved</p>
            <p className="text-2xl font-semibold text-green-600">
              {data.tokens_saved.toLocaleString()}
            </p>
          </div>
        </div>
      </div>

      {/* Cost Metrics */}
      <div className="bg-white border border-gray-200 rounded-lg p-4">
        <h3 className="text-sm font-medium text-gray-700 mb-3">Cost Metrics</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <p className="text-xs text-gray-500 mb-1">Original Cost</p>
            <p className="text-2xl font-semibold text-gray-900">
              ${data.original_cost.toFixed(4)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">Compressed Cost</p>
            <p className="text-2xl font-semibold text-gray-900">
              ${data.compressed_cost.toFixed(4)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">Cost Saved</p>
            <p className="text-2xl font-semibold text-green-600">
              ${data.cost_saved.toFixed(4)}
            </p>
          </div>
        </div>
      </div>

      {/* Savings Percentage */}
      <div className="bg-gradient-to-r from-green-50 to-blue-50 border border-green-200 rounded-lg p-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-gray-700 mb-1">Total Savings</p>
            <p className="text-4xl font-bold text-green-600">
              {data.savings_percentage.toFixed(1)}%
            </p>
          </div>
          <svg className="w-16 h-16 text-green-500 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
          </svg>
        </div>
      </div>

      {/* Validation Score */}
      <div className={`border rounded-lg p-4 ${validationColorClass}`}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium mb-1">Validation Score</p>
            <p className="text-3xl font-bold">
              {data.validation_score.toFixed(2)}
            </p>
            <p className="text-xs mt-1">
              {data.validation_score >= 0.95 && 'Excellent semantic preservation'}
              {data.validation_score >= 0.85 && data.validation_score < 0.95 && 'Good semantic preservation'}
              {data.validation_score < 0.85 && 'Semantic meaning may be compromised'}
            </p>
          </div>
          <div className="flex flex-col items-center">
            {data.validation_score >= 0.95 && (
              <svg className="w-12 h-12" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
            )}
            {data.validation_score >= 0.85 && data.validation_score < 0.95 && (
              <svg className="w-12 h-12" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            )}
            {data.validation_score < 0.85 && (
              <svg className="w-12 h-12" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
            )}
          </div>
        </div>
      </div>
    </div>
  );
});
