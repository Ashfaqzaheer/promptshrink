import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ProviderSelector } from '../ProviderSelector';

describe('ProviderSelector', () => {
  const mockOnProviderChange = jest.fn();
  const mockOnModelChange = jest.fn();
  const mockOnCompressionLevelChange = jest.fn();

  const defaultProps = {
    provider: 'openai' as const,
    model: 'gpt-4',
    compressionLevel: 'balanced' as const,
    onProviderChange: mockOnProviderChange,
    onModelChange: mockOnModelChange,
    onCompressionLevelChange: mockOnCompressionLevelChange,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Rendering', () => {
    it('should render all form fields', () => {
      render(<ProviderSelector {...defaultProps} />);

      expect(screen.getByLabelText(/provider/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/model/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/compression level/i)).toBeInTheDocument();
    });

    it('should render provider dropdown with all options', () => {
      render(<ProviderSelector {...defaultProps} />);

      const providerSelect = screen.getByLabelText(/provider/i);
      expect(providerSelect).toHaveValue('openai');

      const options = screen.getAllByRole('option', { name: /openai|anthropic|local/i });
      expect(options).toHaveLength(3);
    });

    it('should render compression level dropdown with all options', () => {
      render(<ProviderSelector {...defaultProps} />);

      const levelSelect = screen.getByLabelText(/compression level/i);
      
      expect(screen.getByRole('option', { name: /light/i })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: /balanced/i })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: /aggressive/i })).toBeInTheDocument();
    });
  });

  describe('OpenAI Provider', () => {
    it('should display OpenAI models when OpenAI is selected', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" />);

      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'gpt-4-turbo' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'gpt-3.5-turbo' })).toBeInTheDocument();
    });

    it('should display pricing for OpenAI models', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      expect(screen.getByText('$0.0300 per 1K tokens')).toBeInTheDocument();
    });

    it('should display correct pricing for gpt-4-turbo', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4-turbo" />);

      expect(screen.getByText('$0.0100 per 1K tokens')).toBeInTheDocument();
    });

    it('should display correct pricing for gpt-3.5-turbo', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-3.5-turbo" />);

      expect(screen.getByText('$0.0015 per 1K tokens')).toBeInTheDocument();
    });
  });

  describe('Anthropic Provider', () => {
    it('should display Anthropic models when Anthropic is selected', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />);

      expect(screen.getByRole('option', { name: 'claude-3-opus' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'claude-3-sonnet' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'claude-3-haiku' })).toBeInTheDocument();
    });

    it('should display pricing for Anthropic models', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />);

      expect(screen.getByText('$0.0150 per 1K tokens')).toBeInTheDocument();
    });

    it('should display correct pricing for claude-3-sonnet', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-sonnet" />);

      expect(screen.getByText('$0.0030 per 1K tokens')).toBeInTheDocument();
    });

    it('should display correct pricing for claude-3-haiku', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-haiku" />);

      expect(screen.getByText('$0.0003 per 1K tokens')).toBeInTheDocument();
    });
  });

  describe('Local Provider', () => {
    it('should display text input for model when Local is selected', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      const modelInput = screen.getByLabelText(/model/i);
      expect(modelInput).toHaveAttribute('type', 'text');
      expect(modelInput).toHaveAttribute('placeholder', 'Enter model name (e.g., llama2)');
    });

    it('should display "Free (local inference)" for local provider', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      expect(screen.getByText('Free (local inference)')).toBeInTheDocument();
    });

    it('should not display pricing for local provider', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      expect(screen.queryByText(/per 1K tokens/i)).not.toBeInTheDocument();
    });
  });

  describe('Model Updates on Provider Change', () => {
    it('should auto-select first OpenAI model when switching to OpenAI', async () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'openai');

      expect(mockOnProviderChange).toHaveBeenCalledWith('openai');
      expect(mockOnModelChange).toHaveBeenCalledWith('gpt-4');
    });

    it('should auto-select first Anthropic model when switching to Anthropic', async () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'anthropic');

      expect(mockOnProviderChange).toHaveBeenCalledWith('anthropic');
      expect(mockOnModelChange).toHaveBeenCalledWith('claude-3-opus');
    });

    it('should clear model when switching to Local provider', async () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'local');

      expect(mockOnProviderChange).toHaveBeenCalledWith('local');
      expect(mockOnModelChange).toHaveBeenCalledWith('');
    });
  });

  describe('User Interactions', () => {
    it('should call onProviderChange when provider is changed', async () => {
      render(<ProviderSelector {...defaultProps} />);

      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'anthropic');

      expect(mockOnProviderChange).toHaveBeenCalledWith('anthropic');
    });

    it('should call onModelChange when model is changed', async () => {
      render(<ProviderSelector {...defaultProps} />);

      const modelSelect = screen.getByLabelText(/model/i);
      await userEvent.selectOptions(modelSelect, 'gpt-3.5-turbo');

      expect(mockOnModelChange).toHaveBeenCalledWith('gpt-3.5-turbo');
    });

    it('should call onCompressionLevelChange when compression level is changed', async () => {
      render(<ProviderSelector {...defaultProps} />);

      const levelSelect = screen.getByLabelText(/compression level/i);
      await userEvent.selectOptions(levelSelect, 'aggressive');

      expect(mockOnCompressionLevelChange).toHaveBeenCalledWith('aggressive');
    });

    it('should update local model input when user types', async () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      const modelInput = screen.getByLabelText(/model/i);
      await userEvent.type(modelInput, 'llama2');

      expect(mockOnModelChange).toHaveBeenCalledTimes(6); // Called for each character
      expect(mockOnModelChange).toHaveBeenLastCalledWith('llama2');
    });
  });

  describe('Compression Level Descriptions', () => {
    it('should display description for light compression level', () => {
      render(<ProviderSelector {...defaultProps} />);

      expect(screen.getByRole('option', { name: /light.*prioritize semantic preservation/i })).toBeInTheDocument();
    });

    it('should display description for balanced compression level', () => {
      render(<ProviderSelector {...defaultProps} />);

      expect(screen.getByRole('option', { name: /balanced.*balance preservation and reduction/i })).toBeInTheDocument();
    });

    it('should display description for aggressive compression level', () => {
      render(<ProviderSelector {...defaultProps} />);

      expect(screen.getByRole('option', { name: /aggressive.*maximize token reduction/i })).toBeInTheDocument();
    });
  });

  describe('Selected Values', () => {
    it('should reflect current provider value', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" />);

      const providerSelect = screen.getByLabelText(/provider/i);
      expect(providerSelect).toHaveValue('anthropic');
    });

    it('should reflect current model value', () => {
      render(<ProviderSelector {...defaultProps} model="gpt-3.5-turbo" />);

      const modelSelect = screen.getByLabelText(/model/i);
      expect(modelSelect).toHaveValue('gpt-3.5-turbo');
    });

    it('should reflect current compression level value', () => {
      render(<ProviderSelector {...defaultProps} compressionLevel="aggressive" />);

      const levelSelect = screen.getByLabelText(/compression level/i);
      expect(levelSelect).toHaveValue('aggressive');
    });

    it('should reflect custom local model value', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="custom-model" />);

      const modelInput = screen.getByLabelText(/model/i);
      expect(modelInput).toHaveValue('custom-model');
    });
  });
});
