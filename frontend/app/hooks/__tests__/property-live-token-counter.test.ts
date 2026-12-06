/**
 * Property Test 24: Live Token Counter Update
 * 
 * Property: For any text input change in the Frontend UI, the token counter 
 * should update within 500 milliseconds.
 * 
 * Validates: Requirements 8.4, 16.5
 * 
 * This property test verifies that:
 * 1. Token count updates after debounce delay (500ms)
 * 2. Token count does not update before debounce delay
 * 3. Multiple rapid changes only trigger one update after final change
 * 4. Token count is accurate after debounce completes
 * 5. Empty text results in zero token count
 */

import { renderHook, waitFor } from '@testing-library/react';
import { useTokenCount } from '../useTokenCount';
import type { Provider } from '../../types/api';

describe('Property 24: Live Token Counter Update', () => {
  beforeEach(() => {
    jest.clearAllTimers();
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.runOnlyPendingTimers();
    jest.useRealTimers();
  });

  describe('Property: Token counter updates within 500ms', () => {
    it('PROPERTY: Token count updates after 500ms debounce delay', async () => {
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

      // Initial state should be 0 tokens
      expect(result.current.tokenCount).toBe(0);

      // Update text
      rerender({
        text: 'Hello world',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Token count should still be 0 immediately after change
      expect(result.current.tokenCount).toBe(0);

      // Fast-forward time by 500ms
      jest.advanceTimersByTime(500);

      // Wait for the debounced update
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      // Verify token count is reasonable for "Hello world" (should be ~2-3 tokens)
      expect(result.current.tokenCount).toBeGreaterThanOrEqual(2);
      expect(result.current.tokenCount).toBeLessThanOrEqual(5);
    });

    it('PROPERTY: Token count does NOT update before 500ms', () => {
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

      // Update text
      rerender({
        text: 'Hello world',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Fast-forward time by 499ms (just before debounce completes)
      jest.advanceTimersByTime(499);

      // Token count should still be 0
      expect(result.current.tokenCount).toBe(0);
    });

    it('PROPERTY: Token count updates exactly at 500ms boundary', async () => {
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

      // Update text
      rerender({
        text: 'Test text',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Fast-forward exactly 500ms
      jest.advanceTimersByTime(500);

      // Wait for update
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });
    });
  });

  describe('Property: Multiple rapid changes only trigger one update', () => {
    it('PROPERTY: Rapid text changes reset debounce timer', async () => {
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

      // First change
      rerender({
        text: 'H',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait 300ms
      jest.advanceTimersByTime(300);
      expect(result.current.tokenCount).toBe(0);

      // Second change (resets timer)
      rerender({
        text: 'He',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait another 300ms (total 600ms from first change, but only 300ms from second)
      jest.advanceTimersByTime(300);
      expect(result.current.tokenCount).toBe(0);

      // Third change (resets timer again)
      rerender({
        text: 'Hello',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait 500ms from last change
      jest.advanceTimersByTime(500);

      // Now token count should update with final text
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });
    });

    it('PROPERTY: Only final text value is used for token counting', async () => {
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

      // Rapid changes
      rerender({
        text: 'Short',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      jest.advanceTimersByTime(100);

      rerender({
        text: 'This is a much longer text with many more words',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      // Token count should reflect the longer text, not the short one
      expect(result.current.tokenCount).toBeGreaterThan(5);
    });
  });

  describe('Property: Token count accuracy after debounce', () => {
    it('PROPERTY: Empty text results in zero tokens', async () => {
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
      });
    });

    it('PROPERTY: Token count increases with text length', async () => {
      const shortText = 'Hi';
      const mediumText = 'Hello world, this is a test';
      const longText = 'This is a much longer text that contains many more words and should result in a significantly higher token count than the shorter texts';

      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: shortText,
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Get short text token count
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });
      const shortTokens = result.current.tokenCount;

      // Get medium text token count
      rerender({
        text: mediumText,
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(shortTokens);
      });
      const mediumTokens = result.current.tokenCount;

      // Get long text token count
      rerender({
        text: longText,
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });
      jest.advanceTimersByTime(500);
      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(mediumTokens);
      });

      // Verify ordering: short < medium < long
      expect(shortTokens).toBeLessThan(mediumTokens);
      expect(mediumTokens).toBeLessThan(result.current.tokenCount);
    });

    it('PROPERTY: Token count is non-negative for any text', async () => {
      const testTexts = [
        '',
        'a',
        'Hello',
        'Hello world',
        '12345',
        '!@#$%',
        'Mixed 123 content!',
        '\n\n\n',
        '   spaces   ',
      ];

      for (const text of testTexts) {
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
          expect(result.current.tokenCount).toBeGreaterThanOrEqual(0);
        });
      }
    });
  });

  describe('Property: Debounce timing is consistent', () => {
    it('PROPERTY: Multiple text changes all respect 500ms debounce', async () => {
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

      const changes = ['a', 'ab', 'abc', 'abcd', 'abcde'];

      for (const text of changes) {
        rerender({
          text,
          provider: 'openai' as Provider,
          model: 'gpt-4',
        });

        // Verify no update before 500ms
        jest.advanceTimersByTime(499);
        expect(result.current.tokenCount).toBe(0);

        // Complete the debounce
        jest.advanceTimersByTime(1);

        await waitFor(() => {
          expect(result.current.tokenCount).toBeGreaterThanOrEqual(0);
        });

        // Reset for next iteration
        rerender({
          text: '',
          provider: 'openai' as Provider,
          model: 'gpt-4',
        });
        jest.advanceTimersByTime(500);
        await waitFor(() => {
          expect(result.current.tokenCount).toBe(0);
        });
      }
    });

    it('PROPERTY: Debounce delay is exactly 500ms, not more', async () => {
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

      rerender({
        text: 'Test',
        provider: 'openai' as Provider,
        model: 'gpt-4',
      });

      // At 500ms, update should happen
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });

      const tokenCountAt500ms = result.current.tokenCount;

      // Advancing more time should not change the token count
      jest.advanceTimersByTime(1000);

      expect(result.current.tokenCount).toBe(tokenCountAt500ms);
    });
  });

  describe('Property: Cost estimation updates with token count', () => {
    it('PROPERTY: Cost updates after token count updates', async () => {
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
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBeGreaterThan(0);
      });
    });

    it('PROPERTY: Cost is zero for local provider regardless of token count', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: '',
            provider: 'local' as Provider,
            model: 'llama2',
          },
        }
      );

      // Update text
      rerender({
        text: 'This is a long text with many tokens',
        provider: 'local' as Provider,
        model: 'llama2',
      });

      // Wait for debounce
      jest.advanceTimersByTime(500);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
        expect(result.current.estimatedCost).toBe(0);
      });
    });
  });

  describe('Property: Provider and model changes do not affect debounce timing', () => {
    it('PROPERTY: Changing provider does not reset debounce timer', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: 'Test text',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait 300ms
      jest.advanceTimersByTime(300);

      // Change provider (but not text)
      rerender({
        text: 'Test text',
        provider: 'anthropic' as Provider,
        model: 'claude-3-opus',
      });

      // Wait remaining 200ms (total 500ms from text change)
      jest.advanceTimersByTime(200);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });
    });

    it('PROPERTY: Changing model does not reset debounce timer', async () => {
      const { result, rerender } = renderHook(
        ({ text, provider, model }) => useTokenCount(text, provider, model),
        {
          initialProps: {
            text: 'Test text',
            provider: 'openai' as Provider,
            model: 'gpt-4',
          },
        }
      );

      // Wait 300ms
      jest.advanceTimersByTime(300);

      // Change model (but not text)
      rerender({
        text: 'Test text',
        provider: 'openai' as Provider,
        model: 'gpt-3.5-turbo',
      });

      // Wait remaining 200ms (total 500ms from text change)
      jest.advanceTimersByTime(200);

      await waitFor(() => {
        expect(result.current.tokenCount).toBeGreaterThan(0);
      });
    });
  });
});
