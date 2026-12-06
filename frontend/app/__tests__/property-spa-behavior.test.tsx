/**
 * Property Test 26: SPA Behavior
 * 
 * Property: For any compression operation initiated from the Frontend UI, 
 * the page should not reload.
 * 
 * Validates: Requirements 8.10
 * 
 * This property test verifies that:
 * 1. Compression operations do not trigger page reloads
 * 2. State is preserved across compression operations
 * 3. Navigation events are not triggered during compression
 * 4. The application behaves as a true Single Page Application
 * 5. Multiple compression operations can be performed without page reload
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Home from '../page';

// Mock fetch for API calls
global.fetch = jest.fn();

// Mock Monaco Editor to avoid loading issues in tests
jest.mock('../components/DiffViewer', () => ({
  __esModule: true,
  default: ({ originalText, compressedText }: { originalText: string; compressedText: string }) => (
    <div data-testid="diff-viewer">
      <div data-testid="original-text">{originalText}</div>
      <div data-testid="compressed-text">{compressedText}</div>
    </div>
  ),
}));

describe('Property 26: SPA Behavior', () => {
  let mockFetch: jest.MockedFunction<typeof fetch>;
  let originalLocation: Location;

  beforeEach(() => {
    mockFetch = global.fetch as jest.MockedFunction<typeof fetch>;
    mockFetch.mockClear();

    // Store original location
    originalLocation = window.location;

    // Mock window.location with tracking
    delete (window as any).location;
    (window as any).location = {
      ...originalLocation,
      reload: jest.fn(),
      replace: jest.fn(),
      assign: jest.fn(),
      href: originalLocation.href,
    };

    // Mock successful compression response
    mockFetch.mockResolvedValue({
      ok: true,
      json: async () => ({
        compressed_text: 'Compressed output',
        original_tokens: 100,
        compressed_tokens: 50,
        tokens_saved: 50,
        original_cost: 0.003,
        compressed_cost: 0.0015,
        cost_saved: 0.0015,
        savings_percentage: 50.0,
        content_type: 'prose',
        validation_score: 0.95,
        warning: false,
      }),
    } as Response);
  });

  afterEach(() => {
    // Restore original location
    (window as any).location = originalLocation;
  });

  describe('Property: Compression does not trigger page reload', () => {
    it('PROPERTY: Page reload is never called during compression', async () => {
      render(<Home />);

      // Fill in the form
      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input text for compression');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key-123');

      // Submit compression
      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for compression to complete
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify page reload was never called
      expect(window.location.reload).not.toHaveBeenCalled();
    });

    it('PROPERTY: Location.replace is never called during compression', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input text');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify location.replace was never called
      expect(window.location.replace).not.toHaveBeenCalled();
    });

    it('PROPERTY: Location.assign is never called during compression', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input text');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify location.assign was never called
      expect(window.location.assign).not.toHaveBeenCalled();
    });
  });

  describe('Property: State is preserved across compression operations', () => {
    it('PROPERTY: Component state persists after compression completes', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      const testInput = 'Test input text for state preservation';
      await userEvent.type(inputTextarea, testInput);

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for compression to complete
      await waitFor(() => {
        expect(screen.getByTestId('diff-viewer')).toBeInTheDocument();
      });

      // Verify input text is still in the textarea (state preserved)
      expect(inputTextarea).toHaveValue(testInput);

      // Verify API key is still in the input (state preserved)
      expect(apiKeyInput).toHaveValue('test-api-key');
    });

    it('PROPERTY: Provider selection persists after compression', async () => {
      render(<Home />);

      // Select Anthropic provider
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'anthropic');

      // Fill in form
      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      // Submit compression
      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify provider selection is still Anthropic
      expect(providerSelect).toHaveValue('anthropic');
    });

    it('PROPERTY: Compression level persists after compression', async () => {
      render(<Home />);

      // Select aggressive compression level
      const compressionLevelSelect = screen.getByLabelText(/compression level/i);
      await userEvent.selectOptions(compressionLevelSelect, 'aggressive');

      // Fill in form
      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      // Submit compression
      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify compression level is still aggressive
      expect(compressionLevelSelect).toHaveValue('aggressive');
    });
  });

  describe('Property: Multiple compressions without page reload', () => {
    it('PROPERTY: Multiple compression operations can be performed sequentially', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      const apiKeyInput = screen.getByLabelText(/api key/i);
      const compressButton = screen.getByRole('button', { name: /compress/i });

      // First compression
      await userEvent.clear(inputTextarea);
      await userEvent.type(inputTextarea, 'First compression text');
      await userEvent.clear(apiKeyInput);
      await userEvent.type(apiKeyInput, 'api-key-1');
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledTimes(1);
      });

      expect(window.location.reload).not.toHaveBeenCalled();

      // Second compression
      await userEvent.clear(inputTextarea);
      await userEvent.type(inputTextarea, 'Second compression text');
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledTimes(2);
      });

      expect(window.location.reload).not.toHaveBeenCalled();

      // Third compression
      await userEvent.clear(inputTextarea);
      await userEvent.type(inputTextarea, 'Third compression text');
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledTimes(3);
      });

      // Verify page reload was never called across all operations
      expect(window.location.reload).not.toHaveBeenCalled();
      expect(window.location.replace).not.toHaveBeenCalled();
      expect(window.location.assign).not.toHaveBeenCalled();
    });

    it('PROPERTY: Results from previous compression are replaced, not accumulated', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      const apiKeyInput = screen.getByLabelText(/api key/i);
      const compressButton = screen.getByRole('button', { name: /compress/i });

      // First compression
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          compressed_text: 'First compressed output',
          original_tokens: 100,
          compressed_tokens: 50,
          tokens_saved: 50,
          original_cost: 0.003,
          compressed_cost: 0.0015,
          cost_saved: 0.0015,
          savings_percentage: 50.0,
          content_type: 'prose',
          validation_score: 0.95,
          warning: false,
        }),
      } as Response);

      await userEvent.type(inputTextarea, 'First text');
      await userEvent.type(apiKeyInput, 'api-key');
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(screen.getByText('First compressed output')).toBeInTheDocument();
      });

      // Second compression
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          compressed_text: 'Second compressed output',
          original_tokens: 200,
          compressed_tokens: 100,
          tokens_saved: 100,
          original_cost: 0.006,
          compressed_cost: 0.003,
          cost_saved: 0.003,
          savings_percentage: 50.0,
          content_type: 'code_snippet',
          validation_score: 0.92,
          warning: false,
        }),
      } as Response);

      await userEvent.clear(inputTextarea);
      await userEvent.type(inputTextarea, 'Second text');
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(screen.getByText('Second compressed output')).toBeInTheDocument();
      });

      // Verify first result is no longer present (replaced, not accumulated)
      expect(screen.queryByText('First compressed output')).not.toBeInTheDocument();

      // Verify no page reload occurred
      expect(window.location.reload).not.toHaveBeenCalled();
    });
  });

  describe('Property: Fetch API is used instead of form submission', () => {
    it('PROPERTY: Compression uses fetch API, not form submission', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Verify fetch was called
      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalledWith(
          expect.stringContaining('/compress'),
          expect.objectContaining({
            method: 'POST',
            headers: expect.objectContaining({
              'Content-Type': 'application/json',
            }),
            body: expect.any(String),
          })
        );
      });

      // Verify no navigation occurred
      expect(window.location.reload).not.toHaveBeenCalled();
      expect(window.location.replace).not.toHaveBeenCalled();
      expect(window.location.assign).not.toHaveBeenCalled();
    });

    it('PROPERTY: No HTML form element with action attribute exists', () => {
      render(<Home />);

      // Query for any form elements with action attribute
      const formsWithAction = document.querySelectorAll('form[action]');
      
      // Verify no forms with action attribute exist (which would cause navigation)
      expect(formsWithAction).toHaveLength(0);
    });
  });

  describe('Property: Error handling does not cause page reload', () => {
    it('PROPERTY: API errors do not trigger page reload', async () => {
      // Mock API error
      mockFetch.mockResolvedValueOnce({
        ok: false,
        json: async () => ({
          error_message: 'Invalid API key',
          status_code: 401,
        }),
      } as Response);

      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'invalid-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for error to be displayed
      await waitFor(() => {
        expect(screen.getByText(/invalid api key/i)).toBeInTheDocument();
      });

      // Verify no page reload occurred despite error
      expect(window.location.reload).not.toHaveBeenCalled();
      expect(window.location.replace).not.toHaveBeenCalled();
      expect(window.location.assign).not.toHaveBeenCalled();
    });

    it('PROPERTY: Network errors do not trigger page reload', async () => {
      // Mock network error
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for error to be displayed
      await waitFor(() => {
        expect(screen.getByText(/network error/i)).toBeInTheDocument();
      });

      // Verify no page reload occurred despite error
      expect(window.location.reload).not.toHaveBeenCalled();
      expect(window.location.replace).not.toHaveBeenCalled();
      expect(window.location.assign).not.toHaveBeenCalled();
    });
  });

  describe('Property: DOM is updated without full page refresh', () => {
    it('PROPERTY: Results appear in DOM without page reload', async () => {
      render(<Home />);

      // Verify initial state (no results)
      expect(screen.queryByTestId('diff-viewer')).not.toBeInTheDocument();

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input text');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for results to appear
      await waitFor(() => {
        expect(screen.getByTestId('diff-viewer')).toBeInTheDocument();
      });

      // Verify results are displayed
      expect(screen.getByTestId('compressed-text')).toHaveTextContent('Compressed output');

      // Verify no page reload occurred
      expect(window.location.reload).not.toHaveBeenCalled();
    });

    it('PROPERTY: Metrics panel updates without page reload', async () => {
      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      // Wait for metrics to appear
      await waitFor(() => {
        expect(screen.getByText('Tokens Saved')).toBeInTheDocument();
      });

      // Verify metrics are displayed
      expect(screen.getByText(/50\.0%/)).toBeInTheDocument();

      // Verify no page reload occurred
      expect(window.location.reload).not.toHaveBeenCalled();
    });
  });

  describe('Property: Browser history is not affected', () => {
    it('PROPERTY: Compression does not add entries to browser history', async () => {
      const historyLengthBefore = window.history.length;

      render(<Home />);

      const inputTextarea = screen.getByLabelText(/input text/i);
      await userEvent.type(inputTextarea, 'Test input');

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-key');

      const compressButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(compressButton);

      await waitFor(() => {
        expect(mockFetch).toHaveBeenCalled();
      });

      // Verify history length hasn't changed
      expect(window.history.length).toBe(historyLengthBefore);
    });
  });
});
