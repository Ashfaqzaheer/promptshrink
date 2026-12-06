import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CompressionForm } from '../CompressionForm';
import { useCompression } from '../../hooks/useCompression';
import { useTokenCount } from '../../hooks/useTokenCount';

// Mock the hooks
jest.mock('../../hooks/useCompression');
jest.mock('../../hooks/useTokenCount');

const mockUseCompression = useCompression as jest.MockedFunction<typeof useCompression>;
const mockUseTokenCount = useTokenCount as jest.MockedFunction<typeof useTokenCount>;

describe('CompressionForm', () => {
  const mockOnCompressionComplete = jest.fn();
  const mockCompress = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    
    // Default mock implementations
    mockUseCompression.mockReturnValue({
      compress: mockCompress,
      loading: false,
      error: null,
      data: null,
    });

    mockUseTokenCount.mockReturnValue({
      tokenCount: 100,
      estimatedCost: 0.003,
    });
  });

  describe('Rendering', () => {
    it('should render all form fields', () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      expect(screen.getByLabelText(/input text/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/provider/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/model/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/compression level/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/api key/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /compress/i })).toBeInTheDocument();
    });

    it('should display token count and estimated cost', () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      expect(screen.getByText(/tokens:/i)).toBeInTheDocument();
      expect(screen.getByText('100')).toBeInTheDocument();
      expect(screen.getByText(/est\. cost:/i)).toBeInTheDocument();
      expect(screen.getByText('$0.0030')).toBeInTheDocument();
    });

    it('should display content type badge when data is available', () => {
      mockUseCompression.mockReturnValue({
        compress: mockCompress,
        loading: false,
        error: null,
        data: {
          compressed_text: 'compressed',
          original_tokens: 100,
          compressed_tokens: 50,
          tokens_saved: 50,
          original_cost: 0.003,
          compressed_cost: 0.0015,
          cost_saved: 0.0015,
          savings_percentage: 50,
          content_type: 'code_snippet',
          validation_score: 0.95,
          warning: false,
        },
      });

      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      expect(screen.getByText(/code snippet/i)).toBeInTheDocument();
    });

    it('should not show API key field for local provider', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'local');

      expect(screen.queryByLabelText(/api key/i)).not.toBeInTheDocument();
    });

    it('should show API key field for OpenAI and Anthropic providers', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      // OpenAI (default)
      expect(screen.getByLabelText(/api key/i)).toBeInTheDocument();

      // Anthropic
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'anthropic');
      expect(screen.getByLabelText(/api key/i)).toBeInTheDocument();
    });
  });

  describe('Interactions', () => {
    it('should update input text when user types', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const textarea = screen.getByLabelText(/input text/i);
      await userEvent.type(textarea, 'Test input text');

      expect(textarea).toHaveValue('Test input text');
    });

    it('should update API key when user types', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      expect(apiKeyInput).toHaveValue('test-api-key');
    });

    it('should disable submit button when input text is empty', () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const submitButton = screen.getByRole('button', { name: /compress/i });
      expect(submitButton).toBeDisabled();
    });

    it('should disable submit button when API key is empty for non-local providers', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const textarea = screen.getByLabelText(/input text/i);
      await userEvent.type(textarea, 'Test input');

      const submitButton = screen.getByRole('button', { name: /compress/i });
      expect(submitButton).toBeDisabled();
    });

    it('should enable submit button when all required fields are filled', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const textarea = screen.getByLabelText(/input text/i);
      const apiKeyInput = screen.getByLabelText(/api key/i);

      await userEvent.type(textarea, 'Test input');
      await userEvent.type(apiKeyInput, 'test-api-key');

      const submitButton = screen.getByRole('button', { name: /compress/i });
      expect(submitButton).not.toBeDisabled();
    });

    it('should call compress function on form submit', async () => {
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const textarea = screen.getByLabelText(/input text/i);
      const apiKeyInput = screen.getByLabelText(/api key/i);

      await userEvent.type(textarea, 'Test input');
      await userEvent.type(apiKeyInput, 'test-api-key');

      const submitButton = screen.getByRole('button', { name: /compress/i });
      await userEvent.click(submitButton);

      expect(mockCompress).toHaveBeenCalledWith({
        input_text: 'Test input',
        provider: 'openai',
        model: 'gpt-4',
        api_key: 'test-api-key',
        compression_level: 'balanced',
      });
    });

    it('should show alert when submitting with empty input text', async () => {
      const alertSpy = jest.spyOn(window, 'alert').mockImplementation(() => {});
      
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const apiKeyInput = screen.getByLabelText(/api key/i);
      await userEvent.type(apiKeyInput, 'test-api-key');

      const form = screen.getByRole('button', { name: /compress/i }).closest('form');
      fireEvent.submit(form!);

      expect(alertSpy).toHaveBeenCalledWith('Please enter text to compress');
      alertSpy.mockRestore();
    });

    it('should show alert when submitting without API key for non-local providers', async () => {
      const alertSpy = jest.spyOn(window, 'alert').mockImplementation(() => {});
      
      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const textarea = screen.getByLabelText(/input text/i);
      await userEvent.type(textarea, 'Test input');

      const form = screen.getByRole('button', { name: /compress/i }).closest('form');
      fireEvent.submit(form!);

      expect(alertSpy).toHaveBeenCalledWith('Please enter your API key');
      alertSpy.mockRestore();
    });
  });

  describe('Loading State', () => {
    it('should show loading indicator when compression is in progress', () => {
      mockUseCompression.mockReturnValue({
        compress: mockCompress,
        loading: true,
        error: null,
        data: null,
      });

      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      expect(screen.getByText(/compressing\.\.\./i)).toBeInTheDocument();
    });

    it('should disable submit button when loading', () => {
      mockUseCompression.mockReturnValue({
        compress: mockCompress,
        loading: true,
        error: null,
        data: null,
      });

      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      const submitButton = screen.getByRole('button', { name: /compressing\.\.\./i });
      expect(submitButton).toBeDisabled();
    });
  });

  describe('Error Handling', () => {
    it('should display error message when compression fails', () => {
      mockUseCompression.mockReturnValue({
        compress: mockCompress,
        loading: false,
        error: 'Invalid API key',
        data: null,
      });

      render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      expect(screen.getByText('Invalid API key')).toBeInTheDocument();
    });
  });

  describe('Callback Invocation', () => {
    it('should call onCompressionComplete when compression succeeds', async () => {
      const mockData = {
        compressed_text: 'compressed',
        original_tokens: 100,
        compressed_tokens: 50,
        tokens_saved: 50,
        original_cost: 0.003,
        compressed_cost: 0.0015,
        cost_saved: 0.0015,
        savings_percentage: 50,
        content_type: 'prose' as const,
        validation_score: 0.95,
        warning: false,
      };

      const { rerender } = render(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      // Simulate compression completing
      mockUseCompression.mockReturnValue({
        compress: mockCompress,
        loading: false,
        error: null,
        data: mockData,
      });

      rerender(<CompressionForm onCompressionComplete={mockOnCompressionComplete} />);

      await waitFor(() => {
        expect(mockOnCompressionComplete).toHaveBeenCalledWith(mockData, '');
      });
    });
  });
});
