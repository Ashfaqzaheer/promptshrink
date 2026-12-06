/**
 * StatusIndicator Component Usage Examples
 * 
 * This file demonstrates how to use the StatusIndicator component
 * in different scenarios.
 */

import { StatusIndicator } from './StatusIndicator';
import { useCompression } from '../hooks/useCompression';
import { useBackendStatus } from '../hooks/useBackendStatus';

/**
 * Example 1: Basic usage with compression hook
 */
export function Example1() {
  const { loading, error } = useCompression();
  const { connected } = useBackendStatus();

  return (
    <StatusIndicator 
      loading={loading} 
      error={error} 
      connected={connected} 
    />
  );
}

/**
 * Example 2: Manual control of states
 */
export function Example2() {
  return (
    <div className="space-y-4">
      {/* Loading state */}
      <StatusIndicator 
        loading={true} 
        error={null} 
        connected={true} 
      />

      {/* Error state */}
      <StatusIndicator 
        loading={false} 
        error="Invalid API key for provider" 
        connected={true} 
      />

      {/* Disconnected state */}
      <StatusIndicator 
        loading={false} 
        error={null} 
        connected={false} 
      />

      {/* Idle state (all good) */}
      <StatusIndicator 
        loading={false} 
        error={null} 
        connected={true} 
      />
    </div>
  );
}

/**
 * Example 3: Integration in a form component
 */
export function Example3() {
  const { compress, loading, error } = useCompression();
  const { connected } = useBackendStatus();

  const handleSubmit = async () => {
    await compress({
      input_text: 'Sample text',
      provider: 'openai',
      model: 'gpt-4',
      api_key: 'sk-...',
      compression_level: 'balanced',
    });
  };

  return (
    <div className="space-y-4">
      <StatusIndicator 
        loading={loading} 
        error={error} 
        connected={connected} 
      />
      
      <button 
        onClick={handleSubmit}
        disabled={loading || !connected}
        className="px-4 py-2 bg-blue-600 text-white rounded-md disabled:bg-gray-400"
      >
        Compress
      </button>
    </div>
  );
}
