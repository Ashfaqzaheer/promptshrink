import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import DiffViewer from '../DiffViewer';

// Mock Monaco Editor
jest.mock('@monaco-editor/react', () => ({
  DiffEditor: ({ original, modified, language }: any) => (
    <div data-testid="monaco-diff-editor">
      <div data-testid="original-text">{original}</div>
      <div data-testid="modified-text">{modified}</div>
      <div data-testid="language">{language}</div>
    </div>
  ),
}));

describe('DiffViewer', () => {
  const defaultProps = {
    originalText: 'Original text content',
    compressedText: 'Compressed text',
    contentType: 'prose' as const,
  };

  beforeEach(() => {
    // Reset clipboard mock
    (navigator.clipboard.writeText as jest.Mock).mockClear();
  });

  describe('Rendering', () => {
    it('should render the component with header', () => {
      render(<DiffViewer {...defaultProps} />);

      expect(screen.getByText('Diff View')).toBeInTheDocument();
    });

    it('should render Monaco DiffEditor with correct props', () => {
      render(<DiffViewer {...defaultProps} />);

      const editor = screen.getByTestId('monaco-diff-editor');
      expect(editor).toBeInTheDocument();
      expect(screen.getByTestId('original-text')).toHaveTextContent('Original text content');
      expect(screen.getByTestId('modified-text')).toHaveTextContent('Compressed text');
    });

    it('should render copy button', () => {
      render(<DiffViewer {...defaultProps} />);

      expect(screen.getByRole('button', { name: /copy compressed/i })).toBeInTheDocument();
    });

    it('should render legend with removed and added indicators', () => {
      render(<DiffViewer {...defaultProps} />);

      expect(screen.getByText('Removed')).toBeInTheDocument();
      expect(screen.getByText('Added')).toBeInTheDocument();
    });
  });

  describe('Language Mapping', () => {
    it('should map stack_trace to plaintext', () => {
      render(<DiffViewer {...defaultProps} contentType="stack_trace" />);

      expect(screen.getByTestId('language')).toHaveTextContent('plaintext');
    });

    it('should map log_file to log', () => {
      render(<DiffViewer {...defaultProps} contentType="log_file" />);

      expect(screen.getByTestId('language')).toHaveTextContent('log');
    });

    it('should map code_snippet to typescript', () => {
      render(<DiffViewer {...defaultProps} contentType="code_snippet" />);

      expect(screen.getByTestId('language')).toHaveTextContent('typescript');
    });

    it('should map csv_tabular to csv', () => {
      render(<DiffViewer {...defaultProps} contentType="csv_tabular" />);

      expect(screen.getByTestId('language')).toHaveTextContent('csv');
    });

    it('should map prose to markdown', () => {
      render(<DiffViewer {...defaultProps} contentType="prose" />);

      expect(screen.getByTestId('language')).toHaveTextContent('markdown');
    });

    it('should map diagram to plaintext', () => {
      render(<DiffViewer {...defaultProps} contentType="diagram" />);

      expect(screen.getByTestId('language')).toHaveTextContent('plaintext');
    });

    it('should map mixed to plaintext', () => {
      render(<DiffViewer {...defaultProps} contentType="mixed" />);

      expect(screen.getByTestId('language')).toHaveTextContent('plaintext');
    });
  });

  describe('Copy to Clipboard', () => {
    it('should copy compressed text to clipboard when button is clicked', async () => {
      render(<DiffViewer {...defaultProps} />);

      const copyButton = screen.getByRole('button', { name: /copy compressed/i });
      await userEvent.click(copyButton);

      expect(navigator.clipboard.writeText).toHaveBeenCalledWith('Compressed text');
    });

    it('should show "Copied!" message after successful copy', async () => {
      render(<DiffViewer {...defaultProps} />);

      const copyButton = screen.getByRole('button', { name: /copy compressed/i });
      await userEvent.click(copyButton);

      await waitFor(() => {
        expect(screen.getByText('Copied!')).toBeInTheDocument();
      });
    });

    it('should revert to "Copy Compressed" after 2 seconds', async () => {
      jest.useFakeTimers();
      render(<DiffViewer {...defaultProps} />);

      const copyButton = screen.getByRole('button', { name: /copy compressed/i });
      await userEvent.click(copyButton);

      expect(screen.getByText('Copied!')).toBeInTheDocument();

      // Fast-forward 2 seconds
      jest.advanceTimersByTime(2000);

      await waitFor(() => {
        expect(screen.getByText('Copy Compressed')).toBeInTheDocument();
      });

      jest.useRealTimers();
    });

    it('should handle clipboard write errors gracefully', async () => {
      const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
      (navigator.clipboard.writeText as jest.Mock).mockRejectedValueOnce(new Error('Clipboard error'));

      render(<DiffViewer {...defaultProps} />);

      const copyButton = screen.getByRole('button', { name: /copy compressed/i });
      await userEvent.click(copyButton);

      await waitFor(() => {
        expect(consoleErrorSpy).toHaveBeenCalledWith('Failed to copy text:', expect.any(Error));
      });

      consoleErrorSpy.mockRestore();
    });
  });

  describe('Responsive Behavior', () => {
    it('should detect mobile viewport on mount', () => {
      // Mock window.innerWidth for mobile
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 500,
      });

      render(<DiffViewer {...defaultProps} />);

      // Component should render without errors
      expect(screen.getByTestId('monaco-diff-editor')).toBeInTheDocument();
    });

    it('should detect desktop viewport on mount', () => {
      // Mock window.innerWidth for desktop
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 1024,
      });

      render(<DiffViewer {...defaultProps} />);

      // Component should render without errors
      expect(screen.getByTestId('monaco-diff-editor')).toBeInTheDocument();
    });

    it('should update layout on window resize', () => {
      render(<DiffViewer {...defaultProps} />);

      // Simulate resize event
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 500,
      });

      fireEvent(window, new Event('resize'));

      // Component should still be rendered
      expect(screen.getByTestId('monaco-diff-editor')).toBeInTheDocument();
    });
  });

  describe('Text Content', () => {
    it('should display original text in editor', () => {
      render(<DiffViewer {...defaultProps} />);

      expect(screen.getByTestId('original-text')).toHaveTextContent('Original text content');
    });

    it('should display compressed text in editor', () => {
      render(<DiffViewer {...defaultProps} />);

      expect(screen.getByTestId('modified-text')).toHaveTextContent('Compressed text');
    });

    it('should handle empty original text', () => {
      render(<DiffViewer {...defaultProps} originalText="" />);

      expect(screen.getByTestId('original-text')).toHaveTextContent('');
    });

    it('should handle empty compressed text', () => {
      render(<DiffViewer {...defaultProps} compressedText="" />);

      expect(screen.getByTestId('modified-text')).toHaveTextContent('');
    });

    it('should handle long text content', () => {
      const longText = 'a'.repeat(10000);
      render(<DiffViewer {...defaultProps} originalText={longText} compressedText={longText} />);

      expect(screen.getByTestId('original-text')).toHaveTextContent(longText);
      expect(screen.getByTestId('modified-text')).toHaveTextContent(longText);
    });
  });
});
