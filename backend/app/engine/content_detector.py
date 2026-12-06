"""
Content Detector for identifying content types using pattern matching.
"""
import re
from typing import Dict
from app.models import ContentType


class ContentDetector:
    """Detects content type from input text using regex patterns."""
    
    def __init__(self):
        """Initialize with compiled regex patterns for performance."""
        # Stack trace patterns
        self.stack_trace_patterns = [
            re.compile(r'Traceback \(most recent call last\)', re.IGNORECASE),
            re.compile(r'at .+:\d+:\d+', re.MULTILINE),
            re.compile(r'^\s+at\s+\S+', re.MULTILINE),
            re.compile(r'File ".+", line \d+', re.MULTILINE),
            re.compile(r'^\s+File\s+"[^"]+",\s+line\s+\d+', re.MULTILINE),
            re.compile(r'Exception in thread', re.IGNORECASE),
            re.compile(r'\w+Error:\s+.+', re.MULTILINE),
            re.compile(r'\w+Exception:\s+.+', re.MULTILINE),
        ]
        
        # Log file patterns
        self.log_file_patterns = [
            re.compile(r'\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}'),  # ISO timestamp
            re.compile(r'\[\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\]'),  # Bracketed timestamp
            re.compile(r'\b(INFO|DEBUG|WARN|WARNING|ERROR|FATAL|TRACE)\b', re.IGNORECASE),
            re.compile(r'^\d{2}:\d{2}:\d{2}', re.MULTILINE),  # Time at line start
            re.compile(r'\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}'),  # US date format
        ]
        
        # Code snippet patterns
        self.code_snippet_patterns = [
            re.compile(r'\b(def|class|function|const|let|var|import|export|from|public|private|protected)\b'),
            re.compile(r'^\s*(def|class|function|const|let|var)\s+\w+', re.MULTILINE),
            re.compile(r'import\s+\{?.+\}?\s+from\s+["\']', re.MULTILINE),
            re.compile(r'^\s*@\w+', re.MULTILINE),  # Decorators
            re.compile(r'=>\s*\{'),  # Arrow functions
            re.compile(r'\bif\s*\(.+\)\s*\{'),  # Control structures
            re.compile(r'^\s*#include\s+<.+>', re.MULTILINE),  # C/C++ includes
        ]
        
        # CSV/Tabular patterns
        self.csv_tabular_patterns = [
            re.compile(r'^[^,\n]+,[^,\n]+,[^,\n]+', re.MULTILINE),  # At least 3 comma-separated values
            re.compile(r'^[^\t\n]+\t[^\t\n]+\t[^\t\n]+', re.MULTILINE),  # At least 3 tab-separated values
            re.compile(r'^\|[^|\n]+\|[^|\n]+\|', re.MULTILINE),  # Pipe-separated (markdown tables)
            re.compile(r'^[\w\s]+,[\w\s]+,[\w\s]+$', re.MULTILINE),  # Simple CSV header
        ]
        
        # Diagram patterns
        self.diagram_patterns = [
            re.compile(r'[┌┐└┘├┤┬┴┼─│]'),  # Box drawing characters
            re.compile(r'[╔╗╚╝╠╣╦╩╬═║]'),  # Double-line box drawing
            re.compile(r'[\+\-\|]{3,}'),  # ASCII box patterns
            re.compile(r'^\s*[\+\-]{3,}', re.MULTILINE),  # Horizontal lines
            re.compile(r'^\s*\|', re.MULTILINE),  # Vertical lines at start
            re.compile(r'[▲▼◄►→←↑↓]'),  # Arrow characters
            re.compile(r'\*{3,}|\={3,}'),  # Separator lines
        ]
        
        # Prose patterns (natural language)
        self.prose_patterns = [
            re.compile(r'[.!?]\s+[A-Z]'),  # Sentence boundaries
            re.compile(r'\b(the|a|an|is|are|was|were|has|have|had|will|would|should|could)\b', re.IGNORECASE),
            re.compile(r'[.!?]$', re.MULTILINE),  # Sentences ending with punctuation
        ]
        
        # Threshold for mixed content detection
        self.mixed_threshold = 2
    
    def detect(self, text: str) -> ContentType:
        """
        Detect content type from input text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            ContentType enum value
        """
        if not text or not text.strip():
            return ContentType.PROSE
        
        # Count matches for each content type
        scores: Dict[ContentType, int] = {
            ContentType.STACK_TRACE: self._count_matches(text, self.stack_trace_patterns),
            ContentType.LOG_FILE: self._count_matches(text, self.log_file_patterns),
            ContentType.CODE_SNIPPET: self._count_matches(text, self.code_snippet_patterns),
            ContentType.CSV_TABULAR: self._count_matches(text, self.csv_tabular_patterns),
            ContentType.DIAGRAM: self._count_matches(text, self.diagram_patterns),
            ContentType.PROSE: self._count_matches(text, self.prose_patterns),
        }
        
        # Check for mixed content (multiple types detected)
        types_detected = sum(1 for score in scores.values() if score > 0)
        if types_detected >= self.mixed_threshold:
            return ContentType.MIXED
        
        # Return the type with highest score
        max_type = max(scores.items(), key=lambda x: x[1])
        
        # If no patterns matched, default to prose
        if max_type[1] == 0:
            return ContentType.PROSE
        
        return max_type[0]
    
    def _count_matches(self, text: str, patterns: list) -> int:
        """
        Count total matches across all patterns.
        
        Args:
            text: Text to search
            patterns: List of compiled regex patterns
            
        Returns:
            Total number of matches
        """
        count = 0
        for pattern in patterns:
            matches = pattern.findall(text)
            count += len(matches)
        return count
