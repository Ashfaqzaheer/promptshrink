'use client';

import { useState } from 'react';
import type { CompressionRequest, CompressionResponse, ErrorResponse } from '../types/api';

interface UseCompressionResult {
  compress: (request: CompressionRequest) => Promise<void>;
  loading: boolean;
  error: string | null;
  data: CompressionResponse | null;
  reset: () => void;
}

export function useCompression(): UseCompressionResult {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<CompressionResponse | null>(null);

  const compress = async (request: CompressionRequest) => {
    setLoading(true);
    setError(null);
    setData(null);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
      const response = await fetch(`${apiUrl}/compress`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData: ErrorResponse = await response.json();
        throw new Error(errorData.error_message || 'Compression failed');
      }

      const result: CompressionResponse = await response.json();
      setData(result);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An unexpected error occurred';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setLoading(false);
    setError(null);
    setData(null);
  };

  return { compress, loading, error, data, reset };
}
