"""
Property-Based Tests for Content Detection Performance

**Validates: Requirements 2.5**
"""
import time
import pytest
from hypothesis import given, strategies as st, settings

from app.engine.content_detector import ContentDetector
from app.models import ContentType


# Strategy for generating various text inputs of different sizes
# Note: Using alphabet to avoid pathological cases with repeated characters
small_text = st.text(alphabet=st.characters(blacklist_categories=('Cs',)), min_size=10, max_size=1000)
medium_text = st.text(alphabet=st.characters(blacklist_categories=('Cs',)), min_size=1000, max_size=3000)
large_text = st.text(alphabet=st.characters(blacklist_categories=('Cs',)), min_size=3000, max_size=5000)

# Strategy for generating realistic content samples
realistic_stack_trace = st.sampled_from([
    "Traceback (most recent call last):\n  File \"test.py\", line 10\n    raise ValueError('error')\nValueError: error",
    "Exception in thread \"main\" java.lang.NullPointerException\n\tat com.example.Main.main(Main.java:15)",
    "  at Object.<anonymous> (/app/index.js:42:15)\n  at Module._compile (internal/modules/cjs/loader.js:1063:30)",
])

realistic_log_file = st.sampled_from([
    "2024-01-15 10:30:45 INFO Starting application\n2024-01-15 10:30:46 DEBUG Loading configuration",
    "[2024-01-15 10:30:45] ERROR Failed to connect to database\n[2024-01-15 10:30:46] WARN Retrying connection",
])

realistic_code_snippet = st.sampled_from([
    "def calculate_sum(a, b):\n    return a + b\n\nclass Calculator:\n    pass",
    "function processData(input) {\n    const result = input.map(x => x * 2);\n    return result;\n}",
])

realistic_csv = st.sampled_from([
    "name,age,city\nJohn,30,NYC\nJane,25,LA\nBob,35,Chicago",
    "id\tname\tvalue\n1\titem1\t100\n2\titem2\t200",
])

realistic_diagram = st.sampled_from([
    "┌─────────┐\n│  Box 1  │\n└─────────┘",
    "╔═══════╗\n║ Title ║\n╚═══════╝",
])

realistic_prose = st.sampled_from([
    "The quick brown fox jumps over the lazy dog. This is a sample sentence.",
    "Machine learning is a subset of artificial intelligence. It has many applications.",
])


class TestContentDetectionPerformance:
    """
    Property 7: Content Detection Performance
    
    For any input text, the Content_Detector should return the detected
    ContentType within 100 milliseconds.
    """

    @given(text=small_text)
    @settings(max_examples=50)
    def test_detect_performance_small_text(self, text: str):
        """
        Property: Content detection completes within 100ms for small text (10-1000 chars).
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from small text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=medium_text)
    @settings(max_examples=30)
    def test_detect_performance_medium_text(self, text: str):
        """
        Property: Content detection completes within 100ms for medium text (1000-3000 chars).
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from medium text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=large_text)
    @settings(max_examples=20)
    def test_detect_performance_large_text(self, text: str):
        """
        Property: Content detection completes within 100ms for large text (3000-5000 chars).
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from large text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_stack_trace)
    def test_detect_performance_stack_trace(self, text: str):
        """
        Property: Stack trace detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from stack trace text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_log_file)
    def test_detect_performance_log_file(self, text: str):
        """
        Property: Log file detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from log file text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_code_snippet)
    def test_detect_performance_code_snippet(self, text: str):
        """
        Property: Code snippet detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from code snippet text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_csv)
    def test_detect_performance_csv_tabular(self, text: str):
        """
        Property: CSV/tabular detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from CSV/tabular text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_diagram)
    def test_detect_performance_diagram(self, text: str):
        """
        Property: Diagram detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from diagram text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    @given(text=realistic_prose)
    def test_detect_performance_prose(self, text: str):
        """
        Property: Prose detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from prose text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    def test_detect_performance_empty_string(self):
        """
        Property: Empty string detection completes within 100ms.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from empty string
        start_time = time.perf_counter()
        result = detector.detect("")
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return PROSE (default)
        assert result == ContentType.PROSE

    def test_detect_performance_repeated_calls(self):
        """
        Property: Multiple consecutive detections all complete within 100ms each.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # And various test texts
        test_texts = [
            "Traceback (most recent call last):\n  File \"test.py\", line 10",
            "2024-01-15 10:30:45 INFO Starting application",
            "def calculate_sum(a, b):\n    return a + b",
            "name,age,city\nJohn,30,NYC",
            "The quick brown fox jumps over the lazy dog.",
        ]
        
        # When detecting content type multiple times
        for text in test_texts:
            start_time = time.perf_counter()
            result = detector.detect(text)
            end_time = time.perf_counter()
            
            # Then each operation should complete within 100 milliseconds
            elapsed_ms = (end_time - start_time) * 1000
            assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms for text: {text[:50]}..."
            
            # And should return a valid ContentType
            assert isinstance(result, ContentType)

    @given(text=st.text(alphabet=st.characters(blacklist_categories=('Cs',)), min_size=0, max_size=5000))
    @settings(max_examples=100)
    def test_detect_performance_arbitrary_text(self, text: str):
        """
        Property: Content detection completes within 100ms for any arbitrary text up to 5000 chars.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # When detecting content type from arbitrary text
        start_time = time.perf_counter()
        result = detector.detect(text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)

    def test_detect_performance_worst_case_mixed_content(self):
        """
        Property: Detection completes within 100ms even for complex mixed content.
        
        **Validates: Requirements 2.5**
        """
        # Given a ContentDetector instance
        detector = ContentDetector()
        
        # And a complex mixed content text with multiple patterns
        mixed_text = """
        Here is some prose explaining the error.
        
        Traceback (most recent call last):
          File "script.py", line 42, in process_data
            result = data[key]
        KeyError: 'missing_key'
        
        2024-01-15 10:30:45 ERROR Application crashed
        2024-01-15 10:30:46 INFO Attempting recovery
        
        def recover_from_error():
            try:
                reconnect()
            except Exception as e:
                log_error(e)
        
        Data snapshot:
        id,name,status
        1,item1,failed
        2,item2,success
        
        System diagram:
        ┌─────────┐
        │  App    │
        └─────────┘
            │
            ▼
        ┌─────────┐
        │  DB     │
        └─────────┘
        
        This demonstrates a complex failure scenario.
        """
        
        # When detecting content type from complex mixed text
        start_time = time.perf_counter()
        result = detector.detect(mixed_text)
        end_time = time.perf_counter()
        
        # Then the operation should complete within 100 milliseconds
        elapsed_ms = (end_time - start_time) * 1000
        assert elapsed_ms < 100, f"Detection took {elapsed_ms:.2f}ms, expected < 100ms"
        
        # And should return a valid ContentType
        assert isinstance(result, ContentType)
