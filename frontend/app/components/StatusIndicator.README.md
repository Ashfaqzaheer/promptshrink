# StatusIndicator Component

A React component that provides visual feedback about the application state, including loading status, error messages, and backend connectivity.

## Features

- **Loading Indicator**: Animated spinner displayed during compression operations
- **Error Notifications**: Dismissible error messages with clear visual styling
- **Connection Status**: Real-time backend connectivity indicator
- **Smooth Transitions**: CSS transitions for state changes
- **Accessibility**: Proper ARIA labels and keyboard navigation support

## Props

| Prop | Type | Required | Description |
|------|------|----------|-------------|
| `loading` | `boolean` | Yes | Whether compression is in progress |
| `error` | `string \| null` | Yes | Error message to display, or null if no error |
| `connected` | `boolean` | Yes | Backend connection status |

## Usage

### Basic Usage

```tsx
import { StatusIndicator } from './components/StatusIndicator';
import { useCompression } from './hooks/useCompression';
import { useBackendStatus } from './hooks/useBackendStatus';

function MyComponent() {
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
```

### With Form Integration

```tsx
function CompressionPage() {
  const { compress, loading, error } = useCompression();
  const { connected } = useBackendStatus();

  return (
    <div>
      <StatusIndicator 
        loading={loading} 
        error={error} 
        connected={connected} 
      />
      
      <form onSubmit={handleSubmit}>
        {/* Form fields */}
      </form>
    </div>
  );
}
```

## Visual States

### Loading State
- Displays animated spinner with blue background
- Shows "Compressing your prompt..." message
- Automatically shown when `loading={true}`

### Error State
- Red background with error icon
- Displays error message
- Dismissible via close button
- Smooth fade-out animation on dismiss

### Connection Status
- Green indicator when connected
- Red indicator when disconnected
- Always visible at bottom of component
- Updates automatically via `useBackendStatus` hook

## Styling

The component uses TailwindCSS classes and follows the existing design system:

- **Colors**: Blue for loading, red for errors, green/red for connection status
- **Spacing**: Consistent padding and margins with other components
- **Typography**: Matches existing font sizes and weights
- **Transitions**: 300ms duration for smooth state changes

## Accessibility

- Error dismiss button has `aria-label="Dismiss error"`
- Connection status indicator has `aria-label` for screen readers
- Keyboard navigation supported for dismiss button
- Focus ring visible on interactive elements

## Related Components

- `CompressionForm`: Uses StatusIndicator to show compression state
- `useCompression`: Provides loading and error states
- `useBackendStatus`: Provides connection status

## Requirements Validated

This component validates the following requirements:

- **16.3**: Display loading indicator during compression
- **16.4**: Display error messages in visible notification
- **20.5**: Display connection status to backend

## Examples

See `StatusIndicator.example.tsx` for complete usage examples.
