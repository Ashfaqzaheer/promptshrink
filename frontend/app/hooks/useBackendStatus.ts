'use client';

import { useState, useEffect } from 'react';

interface UseBackendStatusResult {
  connected: boolean;
  checkStatus: () => Promise<void>;
}

/**
 * Hook to monitor backend connection status
 * 
 * Periodically checks the /health endpoint to determine if the backend is reachable.
 * Checks on mount and every 30 seconds thereafter.
 */
export function useBackendStatus(): UseBackendStatusResult {
  const [connected, setConnected] = useState(true); // Optimistically assume connected

  const checkStatus = async () => {
    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
      const response = await fetch(`${apiUrl}/health`, {
        method: 'GET',
        // Add timeout to prevent hanging
        signal: AbortSignal.timeout(5000),
      });

      if (response.ok) {
        const data = await response.json();
        setConnected(data.status === 'healthy');
      } else {
        setConnected(false);
      }
    } catch (error) {
      // Network error or timeout
      setConnected(false);
    }
  };

  useEffect(() => {
    // Check immediately on mount
    checkStatus();

    // Set up periodic health checks every 30 seconds
    const interval = setInterval(checkStatus, 30000);

    // Cleanup interval on unmount
    return () => clearInterval(interval);
  }, []);

  return { connected, checkStatus };
}
