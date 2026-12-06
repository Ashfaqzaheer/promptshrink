# Frontend Component Tests

This directory contains unit tests for all frontend React components using Jest and React Testing Library.

## Test Coverage

### CompressionForm.test.tsx
Tests for the main compression form component:
- Form field rendering
- User interactions (typing, selecting options)
- Form validation
- Submit button states
- Loading states
- Error handling
- Callback invocations

### DiffViewer.test.tsx
Tests for the Monaco Editor diff viewer component:
- Component rendering
- Language mapping for different content types
- Copy to clipboard functionality
- Responsive behavior
- Text content display

### MetricsPanel.test.tsx
Tests for the metrics display component:
- Token metrics display
- Cost metrics display
- Savings percentage display
- Validation score display with color coding
- Warning message display

### ProviderSelector.test.tsx
Tests for the provider and model selection component:
- Provider dropdown rendering
- Model selection for each provider
- Pricing display
- Auto-selection of models when provider changes
- Compression level selection

### StatusIndicator.test.tsx
Tests for the status indicator component:
- Loading state display
- Error notification display
- Connection status display
- Multiple simultaneous states
- Dismiss functionality
- Accessibility features

## Running Tests

### Install Dependencies
First, install the testing dependencies:
```bash
cd frontend
npm install
```

### Run All Tests
```bash
npm test
```

### Run Tests in Watch Mode
```bash
npm run test:watch
```

### Run Tests with Coverage
```bash
npm test -- --coverage
```

### Run Specific Test File
```bash
npm test CompressionForm.test.tsx
```

### Run Tests Matching Pattern
```bash
npm test -- --testNamePattern="should render"
```

## Test Structure

All tests follow the Arrange-Act-Assert pattern:
1. **Arrange**: Set up test data and mock dependencies
2. **Act**: Perform the action being tested
3. **Assert**: Verify the expected outcome

Tests are organized into describe blocks by functionality:
- `Rendering`: Tests for component rendering
- `Interactions`: Tests for user interactions
- `Loading State`: Tests for loading indicators
- `Error Handling`: Tests for error states
- `Accessibility`: Tests for accessibility features

## Mocking

### Hooks
Custom hooks are mocked using Jest:
```typescript
jest.mock('../../hooks/useCompression');
```

### Monaco Editor
Monaco Editor is mocked to avoid loading the full editor in tests:
```typescript
jest.mock('@monaco-editor/react', () => ({
  DiffEditor: ({ original, modified }: any) => (
    <div data-testid="monaco-diff-editor">
      <div data-testid="original-text">{original}</div>
      <div data-testid="modified-text">{modified}</div>
    </div>
  ),
}));
```

### Browser APIs
Browser APIs like `navigator.clipboard` and `window.matchMedia` are mocked in `jest.setup.js`.

## Best Practices

1. **Test user behavior, not implementation**: Focus on what users see and do
2. **Use accessible queries**: Prefer `getByRole`, `getByLabelText` over `getByTestId`
3. **Test error states**: Ensure components handle errors gracefully
4. **Test loading states**: Verify loading indicators appear correctly
5. **Test accessibility**: Ensure components are accessible to all users
6. **Keep tests isolated**: Each test should be independent
7. **Use descriptive test names**: Test names should clearly describe what is being tested

## Troubleshooting

### Tests fail with "Cannot find module"
Make sure all dependencies are installed:
```bash
npm install
```

### Tests timeout
Increase the timeout in jest.config.js:
```javascript
testTimeout: 10000
```

### Monaco Editor errors
The Monaco Editor is mocked in tests. If you see errors related to Monaco, check the mock in the test file.

### Async tests fail
Use `waitFor` from React Testing Library for async operations:
```typescript
await waitFor(() => {
  expect(screen.getByText('Expected text')).toBeInTheDocument();
});
```
