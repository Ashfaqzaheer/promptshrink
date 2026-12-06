import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { StatusIndicator } from '../StatusIndicator';

describe('StatusIndicator', () => {
  const defaultProps = {
    loading: false,
    error: null,
    connected: true,
  };

  describe('Rendering', () => {
    it('should render without errors', () => {
      render(<StatusIndicator {...defaultProps} />);

      expect(screen.getByText(/backend status:/i)).toBeInTheDocument();
    });

    it('should render connection status section', () => {
      render(<StatusIndicator {...defaultProps} />);

      expect(screen.getByText(/backend status:/i)).toBeInTheDocument();
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('should display loading indicator when loading is true', () => {
      render(<StatusIndicator {...defaultProps} loading={true} />);

      expect(screen.getByText(/compressing your prompt/i)).toBeInTheDocument();
    });

    it('should display loading spinner when loading is true', () => {
      render(<StatusIndicator {...defaultProps} loading={true} />);

      const spinner = screen.getByText(/compressing your prompt/i).previousSibling;
      expect(spinner).toBeInTheDocument();
    });

    it('should not display loading indicator when loading is false', () => {
      render(<StatusIndicator {...defaultProps} loading={false} />);

      expect(screen.queryByText(/compressing your prompt/i)).not.toBeInTheDocument();
    });

    it('should apply animation class to loading spinner', () => {
      render(<StatusIndicator {...defaultProps} loading={true} />);

      const loadingSection = screen.getByText(/compressing your prompt/i).closest('div');
      expect(loadingSection).toHaveClass('bg-blue-50', 'border-blue-200');
    });
  });

  describe('Error State', () => {
    it('should display error message when error is provided', () => {
      render(<StatusIndicator {...defaultProps} error="Invalid API key" />);

      expect(screen.getByText('Error')).toBeInTheDocument();
      expect(screen.getByText('Invalid API key')).toBeInTheDocument();
    });

    it('should not display error when error is null', () => {
      render(<StatusIndicator {...defaultProps} error={null} />);

      expect(screen.queryByText('Error')).not.toBeInTheDocument();
    });

    it('should display error icon when error is shown', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const errorSection = screen.getByText('Error').closest('div');
      expect(errorSection).toBeInTheDocument();
    });

    it('should display dismiss button for errors', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const dismissButton = screen.getByRole('button', { name: /dismiss error/i });
      expect(dismissButton).toBeInTheDocument();
    });

    it('should dismiss error when dismiss button is clicked', async () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const dismissButton = screen.getByRole('button', { name: /dismiss error/i });
      await userEvent.click(dismissButton);

      await waitFor(() => {
        expect(screen.queryByText('Test error')).not.toBeInTheDocument();
      });
    });

    it('should show error again when error prop changes', () => {
      const { rerender } = render(<StatusIndicator {...defaultProps} error={null} />);

      expect(screen.queryByText('Error')).not.toBeInTheDocument();

      rerender(<StatusIndicator {...defaultProps} error="New error" />);

      expect(screen.getByText('Error')).toBeInTheDocument();
      expect(screen.getByText('New error')).toBeInTheDocument();
    });

    it('should update error message when error prop changes', () => {
      const { rerender } = render(<StatusIndicator {...defaultProps} error="First error" />);

      expect(screen.getByText('First error')).toBeInTheDocument();

      rerender(<StatusIndicator {...defaultProps} error="Second error" />);

      expect(screen.getByText('Second error')).toBeInTheDocument();
      expect(screen.queryByText('First error')).not.toBeInTheDocument();
    });

    it('should apply error styling to error notification', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const errorSection = screen.getByText('Test error').closest('div');
      expect(errorSection).toHaveClass('bg-red-50', 'border-red-200');
    });
  });

  describe('Connection Status', () => {
    it('should display "Connected" when connected is true', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      expect(screen.getByText('Connected')).toBeInTheDocument();
    });

    it('should display "Disconnected" when connected is false', () => {
      render(<StatusIndicator {...defaultProps} connected={false} />);

      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });

    it('should display green indicator when connected', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      const indicator = screen.getByLabelText('Connected');
      expect(indicator).toHaveClass('bg-green-500');
    });

    it('should display red indicator when disconnected', () => {
      render(<StatusIndicator {...defaultProps} connected={false} />);

      const indicator = screen.getByLabelText('Disconnected');
      expect(indicator).toHaveClass('bg-red-500');
    });

    it('should display help text when disconnected', () => {
      render(<StatusIndicator {...defaultProps} connected={false} />);

      expect(screen.getByText('Check backend service')).toBeInTheDocument();
    });

    it('should not display help text when connected', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      expect(screen.queryByText('Check backend service')).not.toBeInTheDocument();
    });

    it('should apply green text color when connected', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      const statusText = screen.getByText('Connected');
      expect(statusText).toHaveClass('text-green-700');
    });

    it('should apply red text color when disconnected', () => {
      render(<StatusIndicator {...defaultProps} connected={false} />);

      const statusText = screen.getByText('Disconnected');
      expect(statusText).toHaveClass('text-red-700');
    });
  });

  describe('Multiple States', () => {
    it('should display both loading and connection status', () => {
      render(<StatusIndicator {...defaultProps} loading={true} connected={true} />);

      expect(screen.getByText(/compressing your prompt/i)).toBeInTheDocument();
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });

    it('should display both error and connection status', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" connected={true} />);

      expect(screen.getByText('Test error')).toBeInTheDocument();
      expect(screen.getByText('Connected')).toBeInTheDocument();
    });

    it('should display loading, error, and connection status together', () => {
      render(<StatusIndicator {...defaultProps} loading={true} error="Test error" connected={false} />);

      expect(screen.getByText(/compressing your prompt/i)).toBeInTheDocument();
      expect(screen.getByText('Test error')).toBeInTheDocument();
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
    });

    it('should prioritize showing all states when multiple are active', () => {
      render(<StatusIndicator {...defaultProps} loading={true} error="Error message" connected={false} />);

      // All states should be visible
      expect(screen.getByText(/compressing your prompt/i)).toBeInTheDocument();
      expect(screen.getByText('Error message')).toBeInTheDocument();
      expect(screen.getByText('Disconnected')).toBeInTheDocument();
      expect(screen.getByText('Check backend service')).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have accessible dismiss button', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const dismissButton = screen.getByRole('button', { name: /dismiss error/i });
      expect(dismissButton).toHaveAttribute('aria-label', 'Dismiss error');
    });

    it('should have accessible connection status indicator', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      const indicator = screen.getByLabelText('Connected');
      expect(indicator).toBeInTheDocument();
    });

    it('should have accessible disconnection status indicator', () => {
      render(<StatusIndicator {...defaultProps} connected={false} />);

      const indicator = screen.getByLabelText('Disconnected');
      expect(indicator).toBeInTheDocument();
    });
  });

  describe('Transitions and Animations', () => {
    it('should apply transition classes to loading indicator', () => {
      render(<StatusIndicator {...defaultProps} loading={true} />);

      const loadingSection = screen.getByText(/compressing your prompt/i).closest('div');
      expect(loadingSection).toHaveClass('transition-all', 'duration-300');
    });

    it('should apply transition classes to error notification', () => {
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const errorSection = screen.getByText('Test error').closest('div');
      expect(errorSection).toHaveClass('transition-all', 'duration-300');
    });

    it('should apply transition classes to connection indicator', () => {
      render(<StatusIndicator {...defaultProps} connected={true} />);

      const indicator = screen.getByLabelText('Connected');
      expect(indicator).toHaveClass('transition-colors', 'duration-300');
    });

    it('should apply animation to loading spinner', () => {
      render(<StatusIndicator {...defaultProps} loading={true} />);

      const spinner = screen.getByText(/compressing your prompt/i).previousSibling;
      expect(spinner).toHaveClass('animate-spin');
    });
  });

  describe('Error Message Persistence', () => {
    it('should clear error message after dismiss animation', async () => {
      jest.useFakeTimers();
      render(<StatusIndicator {...defaultProps} error="Test error" />);

      const dismissButton = screen.getByRole('button', { name: /dismiss error/i });
      await userEvent.click(dismissButton);

      // Fast-forward past the animation timeout
      jest.advanceTimersByTime(300);

      await waitFor(() => {
        expect(screen.queryByText('Test error')).not.toBeInTheDocument();
      });

      jest.useRealTimers();
    });
  });
});
