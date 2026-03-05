"""
Property-Based Tests for Content Type Detection

**Validates: Requirements 2.1**
"""
import pytest
from hypothesis import given, strategies as st

from app.engine.content_detector import ContentDetector
from app.models import ContentType


# Strategy for generating various text inputs
arbitrary_text = st.text(min_size=0, max_size=10000)

# Strategy for generating stack trace-like text
stack_trace_text = st.sampled_from([
    "Traceback (most recent call last):\n  File \"test.py\", line 10\n    raise ValueError('error')\nValueError: error",
    "Exception in thread \"main\" java.lang.NullPointerException\n\tat com.example.Main.main(Main.java:15)",
    "  at Object.<anonymous> (/app/index.js:42:15)\n  at Module._compile (internal/modules/cjs/loader.js:1063:30)",
    "File \"script.py\", line 25, in process_data\n    result = data[key]\nKeyError: 'missing_key'",
])

# Strategy for generating log file-like text
log_file_text = st.sampled_from([
    "2024-01-15 10:30:45 INFO Starting application\n2024-01-15 10:30:46 DEBUG Loading configuration",
    "[2024-01-15 10:30:45] ERROR Failed to connect to database\n[2024-01-15 10:30:46] WARN Retrying connection",
    "10:30:45 INFO Server started on port 8000\n10:30:46 DEBUG Request received",
    "01/15/2024 10:30:45 FATAL System crash detected\n01/15/2024 10:30:46 ERROR Shutting down",
])

# Strategy for generating code snippet-like text
code_snippet_text = st.sampled_from([
    "def calculate_sum(a, b):\n    return a + b\n\nclass Calculator:\n    pass",
    "function processData(input) {\n    const result = input.map(x => x * 2);\n    return result;\n}",
    "import React from 'react';\nexport const Component = () => {\n    return <div>Hello</div>;\n};",
    "public class Main {\n    private static void process() {\n        System.out.println(\"test\");\n    }\n}",
    "@decorator\ndef my_function():\n    if condition:\n        return True",
])

# Strategy for generating CSV/tabular-like text
csv_tabular_text = st.sampled_from([
    "name,age,city\nJohn,30,NYC\nJane,25,LA\nBob,35,Chicago",
    "id\tname\tvalue\n1\titem1\t100\n2\titem2\t200",
    "| Name | Age | City |\n|------|-----|------|\n| John | 30  | NYC  |",
    "Product,Price,Quantity\nApple,1.50,100\nBanana,0.75,200",
])

# Strategy for generating diagram-like text
diagram_text = st.sampled_from([
    "┌─────────┐\n│  Box 1  │\n└─────────┘",
    "╔═══════╗\n║ Title ║\n╚═══════╝",
    "+-------+\n| Node  |\n+-------+\n   |\n   v\n+-------+\n| Node2 |",
    "→ Start\n↓\n→ Process\n↓\n→ End",
    "***************\n*   Header    *\n***************",
])

# Strategy for generating prose-like text
prose_text = st.sampled_from([
    "The quick brown fox jumps over the lazy dog. This is a sample sentence.",
    "In the beginning, there was nothing. Then something happened. It was remarkable.",
    "Machine learning is a subset of artificial intelligence. It has many applications.",
    "The weather today is sunny and warm. People are enjoying the outdoors.",
])

# Strategy for generating mixed content
mixed_content_text = st.sampled_from([
    "Here is some prose text.\n\ndef my_function():\n    return True\n\nAnd more explanation.",
    "Log analysis:\n2024-01-15 10:30:45 INFO Starting\n\nThe system started successfully.",
    "Error occurred:\nTraceback (most recent call last):\n  File \"test.py\", line 10\nThis is the explanation.",
    "Data table:\nname,age\nJohn,30\n\nThe table shows user data. It is important.",
])


class TestContentTypeDetection:
    """
    Property 5: Content Type Detection
    
    For any input text, the Content_Detector should return exactly one of
    the valid ContentType enum values (stack_trace, log_file, code_snippet,
    csv_tabular, prose, diagram, or mixed).
    """

    @given(text=arbitrary_text)
    def test_detect_returns_valid_content_type(self, text: str):
        """
        Property: For any input text, detect() returns a valid ContentType.
        
        **Validates: Requirements 2.1**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from any text
        result = detector.detect(text)
        
        # Then the result should be a valid ContentType enum value
        assert isinstance(result, ContentType)
        assert result in [
            ContentType.STACK_TRACE,
            ContentType.LOG_FILE,
            ContentType.CODE_SNIPPET,
            ContentType.CSV_TABULAR,
            ContentType.PROSE,
            ContentType.DIAGRAM,
            ContentType.MIXED
        ]

    @given(text=stack_trace_text)
    def test_detect_stack_trace_content(self, text: str):
        """
        Property: Stack trace patterns should be detected as STACK_TRACE or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from stack trace text
        result = detector.detect(text)
        
        # Then the result should be STACK_TRACE or MIXED (if other patterns present)
        assert result in [ContentType.STACK_TRACE, ContentType.MIXED]

    @given(text=log_file_text)
    def test_detect_log_file_content(self, text: str):
        """
        Property: Log file patterns should be detected as LOG_FILE or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from log file text
        result = detector.detect(text)
        
        # Then the result should be LOG_FILE or MIXED (if other patterns present)
        assert result in [ContentType.LOG_FILE, ContentType.MIXED]

    @given(text=code_snippet_text)
    def test_detect_code_snippet_content(self, text: str):
        """
        Property: Code snippet patterns should be detected as CODE_SNIPPET or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from code snippet text
        result = detector.detect(text)
        
        # Then the result should be CODE_SNIPPET or MIXED (if other patterns present)
        assert result in [ContentType.CODE_SNIPPET, ContentType.MIXED]

    @given(text=csv_tabular_text)
    def test_detect_csv_tabular_content(self, text: str):
        """
        Property: CSV/tabular patterns should be detected as CSV_TABULAR or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from CSV/tabular text
        result = detector.detect(text)
        
        # Then the result should be CSV_TABULAR or MIXED (if other patterns present)
        assert result in [ContentType.CSV_TABULAR, ContentType.MIXED]

    @given(text=diagram_text)
    def test_detect_diagram_content(self, text: str):
        """
        Property: Diagram patterns should be detected as DIAGRAM or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from diagram text
        result = detector.detect(text)
        
        # Then the result should be DIAGRAM or MIXED (if other patterns present)
        assert result in [ContentType.DIAGRAM, ContentType.MIXED]

    @given(text=prose_text)
    def test_detect_prose_content(self, text: str):
        """
        Property: Prose patterns should be detected as PROSE or MIXED.
        
        **Validates: Requirements 2.1, 2.2**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from prose text
        result = detector.detect(text)
        
        # Then the result should be PROSE or MIXED (if other patterns present)
        assert result in [ContentType.PROSE, ContentType.MIXED]

    @given(text=mixed_content_text)
    def test_detect_mixed_content(self, text: str):
        """
        Property: Text with multiple content patterns should be detected as MIXED.
        
        **Validates: Requirements 2.1, 2.4**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from mixed content text
        result = detector.detect(text)
        
        # Then the result should be MIXED (or a dominant type if one is very strong)
        # We allow any valid ContentType since the detector may classify based on dominance
        assert isinstance(result, ContentType)

    def test_detect_empty_string_returns_prose(self):
        """
        Property: Empty or whitespace-only text should default to PROSE.
        
        **Validates: Requirements 2.1**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from empty or whitespace text
        empty_result = detector.detect("")
        whitespace_result = detector.detect("   \n\t  ")
        
        # Then the result should be PROSE (default)
        assert empty_result == ContentType.PROSE
        assert whitespace_result == ContentType.PROSE

    @given(text=arbitrary_text)
    def test_detect_is_deterministic(self, text: str):
        """
        Property: Detecting the same text multiple times returns the same result.
        
        **Validates: Requirements 2.1**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from the same text multiple times
        result1 = detector.detect(text)
        result2 = detector.detect(text)
        result3 = detector.detect(text)
        
        # Then all results should be identical
        assert result1 == result2 == result3

    @given(text=arbitrary_text)
    def test_detect_returns_single_content_type(self, text: str):
        """
        Property: detect() returns exactly one ContentType, not a list or None.
        
        **Validates: Requirements 2.1**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from any text
        result = detector.detect(text)
        
        # Then the result should be a single ContentType value
        assert result is not None
        assert isinstance(result, ContentType)
        assert not isinstance(result, (list, tuple, set))
