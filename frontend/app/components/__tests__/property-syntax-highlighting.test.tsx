/**
 * Property Test 37: Syntax Highlighting
 * 
 * Property: For any detected ContentType, the DiffViewer SHALL apply 
 * appropriate syntax highlighting based on the content type.
 * 
 * Validates: Requirement 19.4
 * 
 * This property test verifies that:
 * 1. Each content type maps to a valid Monaco Editor language
 * 2. The language mapping is consistent and deterministic
 * 3. All content types have a defined language mapping
 * 4. The language is correctly passed to Monaco Editor
 */

import React from 'react';
import { render } from '@testing-library/react';
import DiffViewer from '../DiffViewer';
import type { ContentType } from '../../types/api';

// Mock Monaco Editor to avoid loading the full editor in tests
jest.mock('@monaco-editor/react', () => ({
  DiffEditor: ({ language, ...props }: any) => (
    <div 
      data-testid="monaco-diff-editor" 
      data-language={language}
      data-original={props.original}
      data-modified={props.modified}
    >
      Monaco Diff Editor Mock (Language: {language})
    </div>
  ),
}));

describe('Property 37: Syntax Highlighting', () => {
  const defaultProps = {
    originalText: 'Original text content',
    compressedText: 'Compressed text content',
  };

  // Define expected language mappings for each content type
  const EXPECTED_LANGUAGE_MAP: Record<ContentType, string> = {
    'stack_trace': 'plaintext',
    'log_file': 'log',
    'code_snippet': 'typescript',
    'csv_tabular': 'csv',
    'prose': 'markdown',
    'diagram': 'plaintext',
    'mixed': 'plaintext',
  };

  // All valid content types
  const ALL_CONTENT_TYPES: ContentType[] = [
    'stack_trace',
    'log_file',
    'code_snippet',
    'csv_tabular',
    'prose',
    'diagram',
    'mixed',
  ];

  describe('Property: Each content type maps to a valid Monaco language', () => {
    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Content type "%s" maps to a valid Monaco language',
      (contentType) => {
        const { getByTestId } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );

        const editor = getByTestId('monaco-diff-editor');
        const language = editor.getAttribute('data-language');

        // Verify language is defined and not empty
        expect(language).toBeDefined();
        expect(language).not.toBe('');
        expect(typeof language).toBe('string');

        // Verify language matches expected mapping
        expect(language).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );
  });

  describe('Property: Language mapping is consistent and deterministic', () => {
    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Content type "%s" always maps to the same language',
      (contentType) => {
        // Render multiple times with same content type
        const { getByTestId: getByTestId1, unmount: unmount1 } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );
        const language1 = getByTestId1('monaco-diff-editor').getAttribute('data-language');
        unmount1();

        const { getByTestId: getByTestId2, unmount: unmount2 } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );
        const language2 = getByTestId2('monaco-diff-editor').getAttribute('data-language');
        unmount2();

        const { getByTestId: getByTestId3 } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );
        const language3 = getByTestId3('monaco-diff-editor').getAttribute('data-language');

        // Verify all renders produce the same language
        expect(language1).toBe(language2);
        expect(language2).toBe(language3);
        expect(language1).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );
  });

  describe('Property: All content types have defined language mappings', () => {
    it('PROPERTY: Every ContentType has a corresponding language mapping', () => {
      // Verify all content types are covered in the expected map
      ALL_CONTENT_TYPES.forEach((contentType) => {
        expect(EXPECTED_LANGUAGE_MAP).toHaveProperty(contentType);
        expect(EXPECTED_LANGUAGE_MAP[contentType]).toBeDefined();
        expect(EXPECTED_LANGUAGE_MAP[contentType]).not.toBe('');
      });
    });

    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Content type "%s" does not map to undefined or null',
      (contentType) => {
        const { getByTestId } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );

        const editor = getByTestId('monaco-diff-editor');
        const language = editor.getAttribute('data-language');

        expect(language).not.toBeNull();
        expect(language).not.toBeUndefined();
        expect(language).not.toBe('undefined');
        expect(language).not.toBe('null');
      }
    );
  });

  describe('Property: Language is correctly passed to Monaco Editor', () => {
    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Monaco Editor receives the language prop for content type "%s"',
      (contentType) => {
        const { getByTestId } = render(
          <DiffViewer {...defaultProps} contentType={contentType} />
        );

        const editor = getByTestId('monaco-diff-editor');
        const language = editor.getAttribute('data-language');

        // Verify Monaco Editor received the language
        expect(language).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );

    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Monaco Editor receives original and modified text along with language for "%s"',
      (contentType) => {
        const testOriginal = 'Test original text';
        const testCompressed = 'Test compressed text';

        const { getByTestId } = render(
          <DiffViewer 
            originalText={testOriginal}
            compressedText={testCompressed}
            contentType={contentType} 
          />
        );

        const editor = getByTestId('monaco-diff-editor');
        
        // Verify all props are passed correctly
        expect(editor.getAttribute('data-language')).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
        expect(editor.getAttribute('data-original')).toBe(testOriginal);
        expect(editor.getAttribute('data-modified')).toBe(testCompressed);
      }
    );
  });

  describe('Property: Specific language mappings are correct', () => {
    it('PROPERTY: stack_trace maps to plaintext', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="stack_trace" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('plaintext');
    });

    it('PROPERTY: log_file maps to log', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="log_file" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('log');
    });

    it('PROPERTY: code_snippet maps to typescript', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="code_snippet" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('typescript');
    });

    it('PROPERTY: csv_tabular maps to csv', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="csv_tabular" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('csv');
    });

    it('PROPERTY: prose maps to markdown', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="prose" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('markdown');
    });

    it('PROPERTY: diagram maps to plaintext', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="diagram" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('plaintext');
    });

    it('PROPERTY: mixed maps to plaintext', () => {
      const { getByTestId } = render(
        <DiffViewer {...defaultProps} contentType="mixed" />
      );
      expect(getByTestId('monaco-diff-editor').getAttribute('data-language')).toBe('plaintext');
    });
  });

  describe('Property: Language mapping is independent of text content', () => {
    it('PROPERTY: Same content type produces same language regardless of text content', () => {
      const contentType: ContentType = 'code_snippet';
      const expectedLanguage = EXPECTED_LANGUAGE_MAP[contentType];

      // Test with different text contents
      const testCases = [
        { original: 'function test() {}', compressed: 'function test(){}', name: 'function' },
        { original: 'const x = 1;', compressed: 'const x=1', name: 'const' },
        { original: '', compressed: '', name: 'empty' },
        { original: 'a'.repeat(1000), compressed: 'a'.repeat(500), name: 'long' },
      ];

      testCases.forEach(({ original, compressed, name }) => {
        const { getByTestId, unmount } = render(
          <DiffViewer 
            originalText={original}
            compressedText={compressed}
            contentType={contentType} 
          />
        );

        const language = getByTestId('monaco-diff-editor').getAttribute('data-language');
        expect(language).toBe(expectedLanguage);
        
        // Clean up after each render
        unmount();
      });
    });
  });

  describe('Property: Language mapping handles edge cases', () => {
    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Empty text content does not affect language mapping for %s',
      (contentType) => {
        const { getByTestId } = render(
          <DiffViewer 
            originalText=""
            compressedText=""
            contentType={contentType} 
          />
        );

        const language = getByTestId('monaco-diff-editor').getAttribute('data-language');
        expect(language).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );

    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Very long text content does not affect language mapping for %s',
      (contentType) => {
        const longText = 'x'.repeat(100000);

        const { getByTestId } = render(
          <DiffViewer 
            originalText={longText}
            compressedText={longText}
            contentType={contentType} 
          />
        );

        const language = getByTestId('monaco-diff-editor').getAttribute('data-language');
        expect(language).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );

    it.each(ALL_CONTENT_TYPES)(
      'PROPERTY: Special characters in text do not affect language mapping for %s',
      (contentType) => {
        const specialText = '!@#$%^&*()_+-=[]{}|;:\'",.<>?/~`\n\t\r';

        const { getByTestId } = render(
          <DiffViewer 
            originalText={specialText}
            compressedText={specialText}
            contentType={contentType} 
          />
        );

        const language = getByTestId('monaco-diff-editor').getAttribute('data-language');
        expect(language).toBe(EXPECTED_LANGUAGE_MAP[contentType]);
      }
    );
  });

  describe('Property: Language mapping is type-safe', () => {
    it('PROPERTY: Only valid ContentType values are accepted', () => {
      // This test verifies TypeScript type safety at runtime
      // If an invalid content type is passed, TypeScript should catch it at compile time
      
      ALL_CONTENT_TYPES.forEach((contentType) => {
        // This should compile and run without errors
        expect(() => {
          render(<DiffViewer {...defaultProps} contentType={contentType} />);
        }).not.toThrow();
      });
    });
  });
});
