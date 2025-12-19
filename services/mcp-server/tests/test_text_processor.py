"""Tests for text processor tool."""

import pytest
from tools.text_processor import TextProcessorTool


@pytest.fixture
def text_processor():
    """Create a text processor tool instance."""
    return TextProcessorTool()


def test_to_uppercase(text_processor):
    """Test text to uppercase."""
    assert text_processor.to_uppercase("hello") == "HELLO"
    assert text_processor.to_uppercase("Hello World") == "HELLO WORLD"


def test_to_lowercase(text_processor):
    """Test text to lowercase."""
    assert text_processor.to_lowercase("HELLO") == "hello"
    assert text_processor.to_lowercase("Hello World") == "hello world"


def test_reverse(text_processor):
    """Test text reversal."""
    assert text_processor.reverse("hello") == "olleh"
    assert text_processor.reverse("Hello World") == "dlroW olleH"


def test_count_words(text_processor):
    """Test word counting."""
    assert text_processor.count_words("hello world") == 2
    assert text_processor.count_words("one two three four five") == 5
    assert text_processor.count_words("") == 0


def test_count_characters(text_processor):
    """Test character counting."""
    assert text_processor.count_characters("hello") == 5
    assert text_processor.count_characters("hello world", include_spaces=True) == 11
    assert text_processor.count_characters("hello world", include_spaces=False) == 10


def test_title_case(text_processor):
    """Test title case conversion."""
    assert text_processor.title_case("hello world") == "Hello World"
    assert text_processor.title_case("the quick brown fox") == "The Quick Brown Fox"


def test_remove_punctuation(text_processor):
    """Test punctuation removal."""
    assert text_processor.remove_punctuation("Hello, World!") == "Hello World"
    assert text_processor.remove_punctuation("Test: 123; yes?") == "Test 123 yes"


def test_extract_words(text_processor):
    """Test word extraction."""
    words = text_processor.extract_words("Hello, World! Test 123.")
    
    assert "hello" in words
    assert "world" in words
    assert "test" in words


def test_extract_words_min_length(text_processor):
    """Test word extraction with minimum length."""
    words = text_processor.extract_words("I am a developer", min_length=3)
    
    assert "developer" in words
    assert "i" not in words
    assert "am" not in words


def test_word_frequency(text_processor):
    """Test word frequency counting."""
    text = "hello world hello test world hello"
    freq = text_processor.word_frequency(text, top_n=2)
    
    assert freq["hello"] == 3
    assert freq["world"] == 2


def test_replace_text(text_processor):
    """Test text replacement."""
    result = text_processor.replace_text("hello world", "world", "universe")
    assert result == "hello universe"


def test_replace_text_case_insensitive(text_processor):
    """Test case-insensitive text replacement."""
    result = text_processor.replace_text("Hello World", "world", "universe", case_sensitive=False)
    assert result == "Hello universe"


def test_truncate(text_processor):
    """Test text truncation."""
    text = "This is a long text that needs to be truncated"
    result = text_processor.truncate(text, 20)
    
    assert len(result) == 20
    assert result.endswith("...")


def test_truncate_short_text(text_processor):
    """Test truncating text shorter than max length."""
    text = "Short"
    result = text_processor.truncate(text, 20)
    
    assert result == text


def test_extract_emails(text_processor):
    """Test email extraction."""
    text = "Contact us at support@example.com or sales@example.com"
    emails = text_processor.extract_emails(text)
    
    assert "support@example.com" in emails
    assert "sales@example.com" in emails


def test_extract_urls(text_processor):
    """Test URL extraction."""
    text = "Visit https://example.com or http://test.org"
    urls = text_processor.extract_urls(text)
    
    assert "https://example.com" in urls
    assert "http://test.org" in urls

