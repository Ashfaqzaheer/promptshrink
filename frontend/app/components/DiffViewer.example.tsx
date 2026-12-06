/**
 * Example usage of DiffViewer component
 * 
 * This file demonstrates how to integrate the DiffViewer component
 * into your application after receiving a compression response.
 */

import DiffViewer from './DiffViewer';
import type { CompressionResponse } from '../types/api';

interface ExampleProps {
  originalText: string;
  compressionResult: CompressionResponse;
}

export function DiffViewerExample({ originalText, compressionResult }: ExampleProps) {
  return (
    <div className="w-full h-screen p-4">
      <DiffViewer
        originalText={originalText}
        compressedText={compressionResult.compressed_text}
        contentType={compressionResult.content_type}
      />
    </div>
  );
}

/**
 * Usage in main page:
 * 
 * ```tsx
 * const [originalText, setOriginalText] = useState('');
 * const [result, setResult] = useState<CompressionResponse | null>(null);
 * 
 * return (
 *   <div>
 *     {result && (
 *       <DiffViewer
 *         originalText={originalText}
 *         compressedText={result.compressed_text}
 *         contentType={result.content_type}
 *       />
 *     )}
 *   </div>
 * );
 * ```
 */
