/**
 * Property Test 36: Model List Updates
 * 
 * Property: For any provider selection, the Frontend UI SHALL display 
 * available models based on the selected provider.
 * 
 * Validates: Requirement 17.1
 * 
 * This property test verifies that:
 * 1. When a provider is selected, only models for that provider are available
 * 2. The model list updates correctly when switching between providers
 * 3. Each provider has the correct set of models
 * 4. Local provider shows text input instead of dropdown
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ProviderSelector } from '../ProviderSelector';
import type { Provider } from '../../types/api';

describe('Property 36: Model List Updates', () => {
  const mockOnProviderChange = jest.fn();
  const mockOnModelChange = jest.fn();
  const mockOnCompressionLevelChange = jest.fn();

  const defaultProps = {
    provider: 'openai' as Provider,
    model: 'gpt-4',
    compressionLevel: 'balanced' as const,
    onProviderChange: mockOnProviderChange,
    onModelChange: mockOnModelChange,
    onCompressionLevelChange: mockOnCompressionLevelChange,
  };

  // Define expected models per provider
  const EXPECTED_MODELS: Record<Provider, string[]> = {
    openai: ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo'],
    anthropic: ['claude-3-opus', 'claude-3-sonnet', 'claude-3-haiku'],
    local: [], // Local uses text input, not dropdown
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Property: Model list matches selected provider', () => {
    it('PROPERTY: For OpenAI provider, only OpenAI models are available', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      const modelSelect = screen.getByLabelText(/model/i);
      expect(modelSelect.tagName).toBe('SELECT');

      // Verify all expected OpenAI models are present
      EXPECTED_MODELS.openai.forEach((model) => {
        expect(screen.getByRole('option', { name: model })).toBeInTheDocument();
      });

      // Verify Anthropic models are NOT present
      EXPECTED_MODELS.anthropic.forEach((model) => {
        expect(screen.queryByRole('option', { name: model })).not.toBeInTheDocument();
      });
    });

    it('PROPERTY: For Anthropic provider, only Anthropic models are available', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />);

      const modelSelect = screen.getByLabelText(/model/i);
      expect(modelSelect.tagName).toBe('SELECT');

      // Verify all expected Anthropic models are present
      EXPECTED_MODELS.anthropic.forEach((model) => {
        expect(screen.getByRole('option', { name: model })).toBeInTheDocument();
      });

      // Verify OpenAI models are NOT present
      EXPECTED_MODELS.openai.forEach((model) => {
        expect(screen.queryByRole('option', { name: model })).not.toBeInTheDocument();
      });
    });

    it('PROPERTY: For Local provider, text input is shown instead of dropdown', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      const modelInput = screen.getByLabelText(/model/i);
      
      // Verify it's a text input, not a select
      expect(modelInput.tagName).toBe('INPUT');
      expect(modelInput).toHaveAttribute('type', 'text');

      // Verify no model dropdown exists (only provider and compression level dropdowns)
      const selects = screen.getAllByRole('combobox');
      expect(selects).toHaveLength(2); // Only provider and compression level selects
    });
  });

  describe('Property: Model list updates when provider changes', () => {
    it('PROPERTY: Switching from OpenAI to Anthropic updates model list', async () => {
      const { rerender } = render(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );

      // Verify OpenAI models are present
      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'claude-3-opus' })).not.toBeInTheDocument();

      // Change provider to Anthropic
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'anthropic');

      // Rerender with new provider
      rerender(
        <ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />
      );

      // Verify Anthropic models are now present and OpenAI models are gone
      expect(screen.getByRole('option', { name: 'claude-3-opus' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'gpt-4' })).not.toBeInTheDocument();
    });

    it('PROPERTY: Switching from Anthropic to OpenAI updates model list', async () => {
      const { rerender } = render(
        <ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />
      );

      // Verify Anthropic models are present
      expect(screen.getByRole('option', { name: 'claude-3-opus' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'gpt-4' })).not.toBeInTheDocument();

      // Change provider to OpenAI
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'openai');

      // Rerender with new provider
      rerender(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );

      // Verify OpenAI models are now present and Anthropic models are gone
      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'claude-3-opus' })).not.toBeInTheDocument();
    });

    it('PROPERTY: Switching to Local provider shows text input', async () => {
      const { rerender } = render(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );

      // Verify dropdown is present
      let modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('SELECT');

      // Change provider to Local
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'local');

      // Rerender with new provider
      rerender(
        <ProviderSelector {...defaultProps} provider="local" model="" />
      );

      // Verify text input is now present
      modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('INPUT');
      expect(modelField).toHaveAttribute('type', 'text');
    });

    it('PROPERTY: Switching from Local provider shows dropdown', async () => {
      const { rerender } = render(
        <ProviderSelector {...defaultProps} provider="local" model="" />
      );

      // Verify text input is present
      let modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('INPUT');

      // Change provider to OpenAI
      const providerSelect = screen.getByLabelText(/provider/i);
      await userEvent.selectOptions(providerSelect, 'openai');

      // Rerender with new provider
      rerender(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );

      // Verify dropdown is now present
      modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('SELECT');
      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();
    });
  });

  describe('Property: Model count matches expected count per provider', () => {
    it('PROPERTY: OpenAI provider has exactly 3 models', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      // Get the model select specifically
      const modelSelect = screen.getByLabelText(/model/i);
      const modelOptions = Array.from(modelSelect.querySelectorAll('option'));
      
      expect(modelOptions).toHaveLength(EXPECTED_MODELS.openai.length);
      expect(modelOptions).toHaveLength(3);
    });

    it('PROPERTY: Anthropic provider has exactly 3 models', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />);

      // Get the model select specifically
      const modelSelect = screen.getByLabelText(/model/i);
      const modelOptions = Array.from(modelSelect.querySelectorAll('option'));
      
      expect(modelOptions).toHaveLength(EXPECTED_MODELS.anthropic.length);
      expect(modelOptions).toHaveLength(3);
    });

    it('PROPERTY: Local provider has no dropdown options', () => {
      render(<ProviderSelector {...defaultProps} provider="local" model="" />);

      // Verify model field is an input, not a select
      const modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('INPUT');
      
      // Verify only 2 selects exist (provider and compression level)
      const selects = screen.getAllByRole('combobox');
      expect(selects).toHaveLength(2);
    });
  });

  describe('Property: All providers can be cycled through', () => {
    it('PROPERTY: Can cycle through all providers and model lists update correctly', async () => {
      const { rerender } = render(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );

      const providerSelect = screen.getByLabelText(/provider/i);

      // Start with OpenAI
      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();

      // Switch to Anthropic
      await userEvent.selectOptions(providerSelect, 'anthropic');
      rerender(
        <ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />
      );
      expect(screen.getByRole('option', { name: 'claude-3-opus' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'gpt-4' })).not.toBeInTheDocument();

      // Switch to Local
      await userEvent.selectOptions(providerSelect, 'local');
      rerender(
        <ProviderSelector {...defaultProps} provider="local" model="" />
      );
      const modelField = screen.getByLabelText(/model/i);
      expect(modelField.tagName).toBe('INPUT');
      
      // Verify only 2 selects exist (provider and compression level)
      const selectsLocal = screen.getAllByRole('combobox');
      expect(selectsLocal).toHaveLength(2);

      // Switch back to OpenAI
      await userEvent.selectOptions(providerSelect, 'openai');
      rerender(
        <ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />
      );
      expect(screen.getByRole('option', { name: 'gpt-4' })).toBeInTheDocument();
      expect(screen.queryByRole('option', { name: 'claude-3-opus' })).not.toBeInTheDocument();
    });
  });

  describe('Property: Model list is never empty for non-local providers', () => {
    it('PROPERTY: OpenAI always has at least one model available', () => {
      render(<ProviderSelector {...defaultProps} provider="openai" model="gpt-4" />);

      const modelOptions = screen.getAllByRole('option');
      expect(modelOptions.length).toBeGreaterThan(0);
    });

    it('PROPERTY: Anthropic always has at least one model available', () => {
      render(<ProviderSelector {...defaultProps} provider="anthropic" model="claude-3-opus" />);

      const modelOptions = screen.getAllByRole('option');
      expect(modelOptions.length).toBeGreaterThan(0);
    });
  });
});
