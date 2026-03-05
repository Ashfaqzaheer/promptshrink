# DiffViewer Component

A React component that displays a side-by-side diff view using Monaco Editor, showing the differences between original and compressed text.

## Features

- **Side-by-side diff view** on desktop (768px+)
- **Stacked view** on mobile devices (<768px)
- **Syntax highlighting** based on detected content type
- **Visual diff indicators**: Green for additions, red for deletions
- **Copy-to-clipboard** functionality for compressed text
- **Responsive design** with automatic layout adjustment
- **Monaco Editor integration** with full diff capabilities

## Props

| Prop | Type | Description |
|------|------|-------------|
| `originalText` | `string` | The original input text before compression |
| `compressedText` | `string` | The compressed output text |
| `contentType` | `ContentType` | Detected content type for syntax highlighting |

## Content Type Mapping

The component automatically maps content types to Monaco Editor languages:

- `stack_trace` → plaintext
- `log_file` → log
- `code_snippet` → typescript
- `csv_tabular` → csv
- `prose` → markdown
- `diagram` → plaintext
- `mixed` → plaintext

## Usage

```tsx
import DiffViewer from './components/DiffViewer';
import type { CompressionResponse } from './types/api';

function MyComponent() {
  const [result, setResult] = useState<CompressionResponse | null>(null);
  const [originalText, setOriginalText] = useState('');

  return (
    <div className="h-screen">
      {result && (
        <DiffViewer
          originalText={originalText}
          compressedText={result.compressed_text}
          contentType={result.content_type}
        />
      )}
    </div>
  );
}
```

## Responsive Behavior

- **Desktop (≥768px)**: Side-by-side diff view with minimap enabled
- **Mobile (<768px)**: Stacked diff view with minimap disabled

## Accessibility

- Copy button includes `aria-label` for screen readers
- Visual feedback on successful copy operation
- Keyboard navigation supported through Monaco Editor

## Dependencies

- `@monaco-editor/react` ^4.6.0
- `react` ^18.3.0

## Requirements Satisfied

- **8.7**: Display compressed output in side-by-side diff view
- **19.1**: Use Monaco Editor for text display
- **19.2**: Display side-by-side diff view
- **19.3**: Highlight additions in green and deletions in red
- **19.4**: Support syntax highlighting based on content type
- **19.5**: Copy-to-clipboard functionality
