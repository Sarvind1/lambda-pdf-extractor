# Pattern Definition Guide

## Understanding Your Document Format

Based on typical shipping/logistics documents, here's how to define patterns for INBSHIP# and Batch#.

## Common Formats

### INBSHIP# (Inbound Shipment Number)
Typical formats seen in logistics documents:
- `INBSHIP#: 12345`
- `INBSHIP #12345`
- `INBOUND SHIP: INB-2025-001`
- `INB SHIP# ABC123`

### Batch# (Batch Number)
Typical formats:
- `BATCH#: 2025-001`
- `BATCH #12345`
- `Batch Number: BTH-001`
- `BATCH NO: B123`

## Regex Pattern Explanation

### Basic Pattern Structure
```python
re.compile(r'KEYWORD[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE)
```

Breaking it down:
- `KEYWORD` - The text to look for (INBSHIP, BATCH, etc.)
- `[#\s]*` - Optional # or spaces (zero or more)
- `:?` - Optional colon
- `\s*` - Optional spaces
- `([A-Z0-9\-]+)` - **Capture group** for the actual value
  - `A-Z` - uppercase letters
  - `0-9` - digits
  - `\-` - hyphens
  - `+` - one or more characters

### Example Patterns for Your Documents

```python
import re

# INBSHIP# patterns
inbship_patterns = [
    # Matches: "INBSHIP#: 12345", "INBSHIP #12345", "inbship: ABC123"
    re.compile(r'INBSHIP[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches: "INBOUND SHIP: INB-001", "Inbound Ship #123"
    re.compile(r'INBOUND\s*SHIP(?:MENT)?[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches: "INB SHIP#12345", "INB#ABC"
    re.compile(r'INB\s*(?:SHIP)?[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches values after "Shipment ID:", "Ship ID:"
    re.compile(r'SHIP(?:MENT)?\s*ID[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
]

# Batch# patterns
batch_patterns = [
    # Matches: "BATCH#: 123", "BATCH #ABC", "batch: B-001"
    re.compile(r'BATCH[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches: "BATCH NUMBER: 123", "Batch No: B001"
    re.compile(r'BATCH\s*(?:NUMBER|NO|NUM)[#\s\.]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches: "BTH#123", "BTH-001"
    re.compile(r'BTH[#\s\-]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
    
    # Matches: "Lot#: 123", "LOT NUMBER: ABC"
    re.compile(r'LOT[#\s]*(?:NUMBER|NO)?[#\s]*:?\s*([A-Z0-9\-]+)', re.IGNORECASE),
]

# Testing patterns
def test_patterns(text, patterns, label):
    print(f"\n{label}:")
    print(f"Text: {text}")
    for i, pattern in enumerate(patterns):
        match = pattern.search(text)
        if match:
            print(f"  Pattern {i+1} matched: {match.group(1)}")
            return match.group(1)
    print("  No match found")
    return None

# Test examples
test_cases = [
    "INBSHIP#: INB-2025-001",
    "Inbound Shipment: 12345ABC",
    "INB SHIP #789",
    "BATCH#: BTH-001",
    "Batch Number: 2025-Q1-001",
    "LOT: L123456"
]

for test in test_cases:
    test_patterns(test, inbship_patterns, "INBSHIP Test")
    test_patterns(test, batch_patterns, "BATCH Test")
```

## Custom Pattern Builder

Use this function to build patterns based on your specific needs:

```python
def build_custom_pattern(
    keyword: str,
    value_format: str = r'[A-Z0-9\-]+',
    allow_spaces: bool = True,
    require_colon: bool = False,
    case_sensitive: bool = False
):
    """
    Build custom regex pattern
    
    Args:
        keyword: The text to search for (e.g., "INBSHIP", "BATCH")
        value_format: Regex for the value format (default: alphanumeric with hyphens)
        allow_spaces: Allow spaces between keyword and value
        require_colon: Must have colon after keyword
        case_sensitive: Case sensitive matching
    
    Returns:
        Compiled regex pattern
    """
    pattern = keyword
    
    # Optional # and spaces after keyword
    pattern += r'[#\s]*'
    
    # Colon
    if require_colon:
        pattern += r':'
    else:
        pattern += r':?'
    
    # Spaces before value
    if allow_spaces:
        pattern += r'\s*'
    
    # Capture group for value
    pattern += f'({value_format})'
    
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)

# Examples:
# Simple alphanumeric with hyphens
pattern1 = build_custom_pattern('INBSHIP')

# Must have colon, only numbers
pattern2 = build_custom_pattern('BATCH', value_format=r'\d+', require_colon=True)

# Include underscores and dots
pattern3 = build_custom_pattern('TRACKING', value_format=r'[A-Z0-9\-_.]+')
```

## Advanced: Multi-line Patterns

If your values span multiple lines or have specific structures:

```python
# Match values that might have newlines
multiline_pattern = re.compile(
    r'INBSHIP[#\s]*:?\s*([A-Z0-9\-\s]+?)(?:\n|$)',
    re.IGNORECASE | re.MULTILINE
)

# Match values in tables or structured formats
table_pattern = re.compile(
    r'INBSHIP.*?([A-Z0-9\-]{5,})',  # At least 5 characters
    re.IGNORECASE | re.DOTALL
)
```

## Position-Based Extraction

If numbers appear in consistent positions:

```python
def extract_by_position(text, keyword, word_offset=0, line_offset=0):
    """
    Extract value based on position relative to keyword
    
    Args:
        text: Full text
        keyword: Keyword to find
        word_offset: Number of words after keyword (0 = next word)
        line_offset: Number of lines after keyword
    """
    lines = text.split('\n')
    
    for i, line in enumerate(lines):
        if keyword.lower() in line.lower():
            target_line_idx = min(i + line_offset, len(lines) - 1)
            target_line = lines[target_line_idx]
            
            words = target_line.split()
            keyword_idx = next(
                (j for j, word in enumerate(words) 
                 if keyword.lower() in word.lower()),
                -1
            )
            
            if keyword_idx >= 0:
                value_idx = keyword_idx + word_offset + 1
                if value_idx < len(words):
                    return words[value_idx]
    
    return None

# Example usage
text = """
INBSHIP#:
INB-2025-001
BATCH: BTH-123
"""

inbship = extract_by_position(text, "INBSHIP", line_offset=1)
batch = extract_by_position(text, "BATCH", word_offset=1)
```

## Validation and Cleanup

After extraction, validate and clean the values:

```python
def validate_and_clean(value: str, expected_format: dict) -> str:
    """
    Validate and clean extracted value
    
    Args:
        value: Extracted string
        expected_format: Dict with validation rules
            - 'min_length': Minimum length
            - 'max_length': Maximum length
            - 'pattern': Additional validation pattern
            - 'prefix': Expected prefix
    """
    if not value:
        return None
    
    # Remove extra whitespace
    value = value.strip()
    
    # Check length
    if expected_format.get('min_length') and len(value) < expected_format['min_length']:
        return None
    if expected_format.get('max_length') and len(value) > expected_format['max_length']:
        value = value[:expected_format['max_length']]
    
    # Check pattern
    if expected_format.get('pattern'):
        if not re.match(expected_format['pattern'], value):
            return None
    
    # Check prefix
    if expected_format.get('prefix'):
        if not value.startswith(expected_format['prefix']):
            return None
    
    return value

# Example validation rules
inbship_format = {
    'min_length': 5,
    'max_length': 20,
    'pattern': r'^[A-Z0-9\-]+$',
    'prefix': None  # Or 'INB' if all start with INB
}

batch_format = {
    'min_length': 3,
    'max_length': 15,
    'pattern': r'^[A-Z0-9\-]+$'
}

# Use in extraction
extracted_inbship = extract_with_patterns(text, 'inbship')
validated_inbship = validate_and_clean(extracted_inbship, inbship_format)
```

## Testing Your Patterns

Create test suite for your specific documents:

```python
# test_patterns.py
import unittest

class TestPatternExtraction(unittest.TestCase):
    
    def setUp(self):
        self.processor = EnhancedDocumentProcessor()
    
    def test_inbship_basic(self):
        text = "INBSHIP#: INB-2025-001"
        result = self.processor._extract_with_patterns(text, 'inbship')
        self.assertEqual(result, "INB-2025-001")
    
    def test_inbship_no_colon(self):
        text = "INBSHIP #12345"
        result = self.processor._extract_with_patterns(text, 'inbship')
        self.assertEqual(result, "12345")
    
    def test_batch_with_spaces(self):
        text = "Batch Number : BTH-001"
        result = self.processor._extract_with_patterns(text, 'batch')
        self.assertEqual(result, "BTH-001")
    
    def test_no_match(self):
        text = "Some random text without patterns"
        result = self.processor._extract_with_patterns(text, 'inbship')
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
```

## Quick Pattern Tester

Use this script to test patterns against your actual PDF text:

```python
# pattern_tester.py
import re

def test_pattern_interactively():
    print("Pattern Tester - Enter 'quit' to exit\n")
    
    while True:
        # Get pattern
        pattern_str = input("Enter regex pattern (or 'quit'): ")
        if pattern_str.lower() == 'quit':
            break
        
        try:
            pattern = re.compile(pattern_str, re.IGNORECASE)
        except re.error as e:
            print(f"Invalid pattern: {e}\n")
            continue
        
        # Get test text
        print("Enter test text (press Enter twice when done):")
        lines = []
        while True:
            line = input()
            if not line:
                break
            lines.append(line)
        
        text = '\n'.join(lines)
        
        # Test pattern
        matches = pattern.finditer(text)
        found = False
        for match in matches:
            found = True
            print(f"\n✓ Match found: {match.group(0)}")
            if match.groups():
                print(f"  Captured value: {match.group(1)}")
        
        if not found:
            print("\n✗ No matches found")
        
        print("\n" + "="*50 + "\n")

if __name__ == '__main__':
    test_pattern_interactively()
```

## Recommendations for Your Use Case

1. **Start Simple**: Begin with basic patterns and refine based on actual results
2. **Test Extensively**: Use real PDFs from your use case
3. **Multiple Patterns**: Have 3-5 pattern variations per field
4. **Fallback Logic**: Implement position-based extraction as fallback
5. **Log Misses**: Log when patterns don't match to improve them
6. **Validate Output**: Always validate extracted values

## Pattern Performance

Order patterns from most specific to most general:
```python
patterns = [
    re.compile(r'INBSHIP#:\s*([A-Z0-9\-]+)'),  # Most specific
    re.compile(r'INBSHIP\s*([A-Z0-9\-]+)'),    # Less specific
    re.compile(r'INB\s*([A-Z0-9\-]+)'),        # More general
]
```

This ensures the most accurate pattern matches first.
