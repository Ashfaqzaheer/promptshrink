/**
 * Property Test 25: Cost Estimation Update
 * 
 * Property: For any change in token count or selected model in the Frontend UI, 
 * the estimated cost should recalculate based on the current values.
 * 
 * Validates: Requirements 8.5, 17.5
 * 
 * This property test verifies that:
 * 1. Cost updates when token count changes
 * 2. Cost updates when model changes
 * 3. Cost updates when provider changes
 * 4. Cost calculation uses correct pricing for each model
 * 5. Cost is zero for local provider
 * 6. Cost reflects the formula: (tokens / 1000) * rate
 */

import { renderHook, waitFor } from '@testing-library/react';
import { useTokenCount } from '../useTokenCount';
import type { Provider } from '../../types/api';

describe('Property 25: Cost Estimation Update', () => {
  beforeEach(() => {
    jest.clearAllTimers();
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.runOnlyPendingTimers();
    jest.useRealTimers();
  });

  // Pricing data matching backend configuration
  const PRICING = {
    openai: {
      'gpt-4': { input_cost_per_1k_tokens: 0.03 },
      'gpt-4-turbo': { input_cost_per_1k_tokens: 0.01 },
      'gpt-3.5-turbo': { input_cost_per_1k_tokens: 0.0015 },
    },
    anthropic: {
      'claude-3-opus': { input_cost_per_1k_tokens: 0.015 },
      'claude-3-sonnet': { input_cost_per_1k_tokens: 0.003 },
      'claude-3-haiku': { input_cost_per_1k_tokens: 0.00025 },
    },
    local: {
      default: { input_cost_per_1k_tokens: 0.0 },
    },
  } as const;

  describe('Property: Cost updates when token count changes', () => {
    it('PROPERTY: Increasing token count increases estimated cost', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: 'Short',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const initialCost = result.current.estimatedCost;
      const initialTokens = result.current.tokenCount;

      // Increase text length
      rerender({
        text: 'This is a much longer text with many more words and tokens',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(initialTokens);
        expect(result.current.estimatedCost).toBeGreaterThan(initialCost);
      });
    });

    it('PROPERTY: Decreasing token count decreases estimated cost', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: 'This is a long text with many words',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const initialCost = result.current.estimatedCost;
      const initialTokens = result.current.tokenCount;

      // Decrease text length
      rerender({
        text: 'Short',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeLessThan(initialTokens);
        expect(result.current.estimatedCost).toBeLessThan(initialCost);
      });
    });

    it('PROPERTY: Zero tokens results in zero cost', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: 'Some text',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBeGreaterThan(0);
      });

      // Clear text
      rerender({
        text: '',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(0);
        expect(result.current.estimatedCost).toBe(0);
      });
    });
  });

  describe('Property: Cost updates when model changes', () => {
    it('PROPERTY: Changing to more expensive model increases cost', async () => {
      const text = 'Test text for cost calculation';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-3.5-turbo', // Cheapest OpenAI model
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const cheapCost = result.current.estimatedCost;
      const tokenCount = result.current.tokenCount;

      // Change to more expensive model
      rerender({
        text,
        provider: 'openai' as Provider,
        model: 'gpt-4', // Most expensive OpenAI model
      });

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(tokenCount); // Token count unchanged
        expect(result.current.estimatedCost).toBeGreaterThan(cheapCost);
      });
    });

    it('PROPERTY: Changing to cheaper model decreases cost', async () => {
      const text = 'Test text for cost calculation';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-4', // Most expensive OpenAI model
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const expensiveCost = result.current.estimatedCost;
      const tokenCount = result.current.tokenCount;

      // Change to cheaper model
      rerender({
        text,
        provider: 'openai' as Provider,
        model: 'gpt-3.5-turbo', // Cheapest OpenAI model
      });

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(tokenCount); // Token count unchanged
        expect(result.current.estimatedCost).toBeLessThan(expensiveCost);
      });
    });

    it('PROPERTY: Cost updates for all OpenAI models', async () => {
      const text = 'Test text';
      const models = ['gpt-4', 'gpt-4-turbo', 'gpt-3.5-turbo'];

      for (const model of models) {
        const { result } = renderHook(
          ({ text, provider, model }) => useTokenCount(text, provider, model),
          {
            initialProps: {
              text,
              provider: 'openai' as Provider,
              model,
            },
          }
        );

        jest.advanceTimersByTime(500);

        await waitFor(() => {
          expect(result.current.tokenCount).toBeGreaterThan(0);
          expect(result.current.estimatedCost).toBeGreaterThan(0);
        });

        // Verify cost matches expected pricing
        const expectedCost =
          (result.current.tokenCount / 1000) *
          PRICING.openai[model as keyof typeof PRICING.openai].input_cost_per_1k_tokens;

        expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
      }
    });

    it('PROPERTY: Cost updates for all Anthropic models', async () => {
      const text = 'Test text';
      const models = ['claude-3-opus', 'claude-3-sonnet', 'claude-3-haiku'];

      for (const model of models) {
        const { result } = renderHook(
          ({ text, provider, model }) => useTokenCount(text, provider, model),
          {
            initialProps: {
              text,
              provider: 'anthropic' as Provider,
              model,
            },
          }
        );

        jest.advanceTimersByTime(500);

        await waitFor(() => {
          expect(result.current.tokenCount).toBeGreaterThan(0);
          expect(result.current.estimatedCost).toBeGreaterThan(0);
        });

        // Verify cost matches expected pricing
        const expectedCost =
          (result.current.tokenCount / 1000) *
          PRICING.anthropic[model as keyof typeof PRICING.anthropic].input_cost_per_1k_tokens;

        expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
      }
    });
  });

  describe('Property: Cost updates when provider changes', () => {
    it('PROPERTY: Changing from OpenAI to Anthropic updates cost', async () => {
      const text = 'Test text for provider change';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const openaiCost = result.current.estimatedCost;
      const tokenCount = result.current.tokenCount;

      // Change to Anthropic
      rerender({
        text,
        provider: 'anthropic' as Provider,
        model: 'claude-3-opus',
      });

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(tokenCount); // Token count unchanged
        expect(result.current.estimatedCost).not.toBe(openaiCost); // Cost changed
      });

      // Verify cost matches Anthropic pricing
      const expectedCost =
        (tokenCount / 1000) * PRICING.anthropic['claude-3-opus'].input_cost_per_1k_tokens;
      expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
    });

    it('PROPERTY: Changing to local provider sets cost to zero', async () => {
      const text = 'Test text';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBeGreaterThan(0);
      });

      const tokenCount = result.current.tokenCount;

      // Change to local provider
      rerender({
        text,
        provider: 'local' as Provider,
        model: 'llama2',
      });

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(tokenCount); // Token count unchanged
        expect(result.current.estimatedCost).toBe(0); // Cost is zero for local
      });
    });

    it('PROPERTY: Changing from local provider updates cost', async () => {
      const text = 'Test text';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'local' as Provider,
            model: 'llama2',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBe(0);
      });

      const tokenCount = result.current.tokenCount;

      // Change to OpenAI
      rerender({
        text,
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      await waitFor(() => {
        expect(result.current.tokenCount).toBe(tokenCount); // Token count unchanged
        expect(result.current.estimatedCost).toBeGreaterThan(0); // Cost now calculated
      });

      // Verify cost matches OpenAI pricing
      const expectedCost = (tokenCount / 1000) * PRICING.openai['gpt-4'].input_cost_per_1k_tokens;
      expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
    });
  });

  describe('Property: Cost calculation formula', () => {
    it('PROPERTY: Cost follows formula (tokens / 1000) * rate', async () => {
      const text = 'Test text for formula verification';

      const testCases: Array<{
        provider: Provider;
        model: string;
        rate: number;
      }> = [
        { provider: 'openai', model: 'gpt-4', rate: 0.03 },
        { provider: 'openai', model: 'gpt-4-turbo', rate: 0.01 },
        { provider: 'openai', model: 'gpt-3.5-turbo', rate: 0.0015 },
        { provider: 'anthropic', model: 'claude-3-opus', rate: 0.015 },
        { provider: 'anthropic', model: 'claude-3-sonnet', rate: 0.003 },
        { provider: 'anthropic', model: 'claude-3-haiku', rate: 0.00025 },
      ];

      for (const testCase of testCases) {
        const { result } = renderHook(
          ({ text, provider, model }) => useTokenCount(text, provider, model),
          {
            initialProps: {
              text,
              provider: testCase.provider,
              model: testCase.model,
            },
          }
        );

        jest.advanceTimersByTime(500);

        await waitFor(() => {
          expect(result.current.tokenCount).toBeGreaterThan(0);
        });

        const expectedCost = (result.current.tokenCount / 1000) * testCase.rate;
        expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
      }
    });

    it('PROPERTY: Cost is proportional to token count', async () => {
      const model = 'gpt-4';
      const provider = 'openai' as Provider;

      // Test with different text lengths
      const texts = [
        'Short',
        'This is a medium length text',
        'This is a much longer text with many more words and should result in proportionally higher cost',
      ];

      const costs: number[] = [];
      const tokens: number[] = [];

      for (const text of texts) {
        const { result } = renderHook(
          ({ text, provider, model }) => useTokenCount(text, provider, model),
          {
            initialProps: {
              text,
              provider,
              model,
            },
          }
        );

        jest.advanceTimersByTime(500);

        await waitFor(() => {
          expect(result.current.tokenCount).toBeGreaterThan(0);
        });

        costs.push(result.current.estimatedCost);
        tokens.push(result.current.tokenCount);
      }

      // Verify proportionality: cost1/tokens1 = cost2/tokens2
      const rate1 = costs[0] / tokens[0];
      const rate2 = costs[1] / tokens[1];
      const rate3 = costs[2] / tokens[2];

      expect(rate1).toBeCloseTo(rate2, 6);
      expect(rate2).toBeCloseTo(rate3, 6);
      expect(rate1).toBeCloseTo(PRICING.openai['gpt-4'].input_cost_per_1k_tokens / 1000, 6);
    });
  });

  describe('Property: Cost is always non-negative', () => {
    it('PROPERTY: Cost is never negative for any input', async () => {
      const testCases: Array<{
        text: string;
        provider: Provider;
        model: string;
      }> = [
        { text: '', provider: 'openai', model: 'gpt-4' },
        { text: 'a', provider: 'openai', model: 'gpt-4' },
        { text: 'Test', provider: 'anthropic', model: 'claude-3-opus' },
        { text: 'Long text', provider: 'local', model: 'llama2' },
        { text: '12345', provider: 'openai', model: 'gpt-3.5-turbo' },
        { text: '\n\n\n', provider: 'anthropic', model: 'claude-3-haiku' },
      ];

      for (const testCase of testCases) {
        const { result } = renderHook(
          ({ text, provider, model }) => useTokenCount(text, provider, model),
          {
            initialProps: testCase,
          }
        );

        jest.advanceTimersByTime(500);

        await waitFor(() => {
          expect(result.current.estimatedCost).toBeGreaterThanOrEqual(0);
        });
      }
    });
  });

  describe('Property: Cost updates are immediate after debounce', () => {
    it('PROPERTY: Cost updates immediately when token count updates', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: '',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Initial state
      expect(result.current.tokenCount).toBe(0);
      expect(result.current.estimatedCost).toBe(0);

      // Update text
      rerender({
        text: 'Hello world',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        // Both should update together
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBeGreaterThan(0);
      });

      // Verify they updated in the same render cycle
      const expectedCost =
        (result.current.tokenCount / 1000) * PRICING.openai['gpt-4'].input_cost_per_1k_tokens;
      expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
    });

    it('PROPERTY: Cost updates immediately when model changes', async () => {
      const text = 'Test text';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait for initial debounce
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const tokenCount = result.current.tokenCount;

      // Change model
      rerender({
        text,
        provider: 'openai' as Provider,
        model: 'gpt-3.5-turbo',
      });

      // Cost should update immediately (no debounce for model change)
      await waitFor(() => {
        const expectedCost =
          (tokenCount / 1000) * PRICING.openai['gpt-3.5-turbo'].input_cost_per_1k_tokens;
        expect(result.current.estimatedCost).toBeCloseTo(expectedCost, 6);
      });
    });
  });

  describe('Property: Cost per 1000 tokens display', () => {
    it('PROPERTY: Cost estimation reflects rate per 1000 tokens', async () => {
      // This test verifies Requirement 17.5: display estimated cost per 1000 tokens
      const text = 'a'.repeat(4000); // Approximately 1000 tokens

      const { result } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text,
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      // For approximately 1000 tokens, cost should be close to the rate
      const costPer1kTokens =
        (result.current.estimatedCost / result.current.tokenCount) * 1000;

      expect(costPer1kTokens).toBeCloseTo(
        PRICING.openai['gpt-4'].input_cost_per_1k_tokens,
        2
      );
    });
  });
});
