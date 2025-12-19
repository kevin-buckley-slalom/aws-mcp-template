"""Text processor tool for text manipulation operations."""

import logging
import re
from typing import List, Dict, Any
from collections import Counter

logger = logging.getLogger(__name__)


class TextProcessorTool:
    """Process and manipulate text data."""

    def __init__(self):
        self.name = "text_processor"
        self.description = "Process and manipulate text in various ways"
        logger.info("Text processor tool initialized")

    def to_uppercase(self, text: str) -> str:
        """Convert text to uppercase.
        
        Args:
            text: Input text
            
        Returns:
            Text in uppercase
        """
        result = text.upper()
        logger.debug(f"Converted text to uppercase (length: {len(text)})")
        return result

    def to_lowercase(self, text: str) -> str:
        """Convert text to lowercase.
        
        Args:
            text: Input text
            
        Returns:
            Text in lowercase
        """
        result = text.lower()
        logger.debug(f"Converted text to lowercase (length: {len(text)})")
        return result

    def reverse(self, text: str) -> str:
        """Reverse the text.
        
        Args:
            text: Input text
            
        Returns:
            Reversed text
        """
        result = text[::-1]
        logger.debug(f"Reversed text (length: {len(text)})")
        return result

    def count_words(self, text: str) -> int:
        """Count the number of words in text.
        
        Args:
            text: Input text
            
        Returns:
            Number of words
        """
        words = text.split()
        count = len(words)
        logger.debug(f"Counted {count} words in text")
        return count

    def count_characters(self, text: str, include_spaces: bool = True) -> int:
        """Count the number of characters in text.
        
        Args:
            text: Input text
            include_spaces: Whether to include spaces in the count
            
        Returns:
            Number of characters
        """
        if include_spaces:
            count = len(text)
        else:
            count = len(text.replace(" ", ""))
        
        logger.debug(f"Counted {count} characters (include_spaces={include_spaces})")
        return count

    def title_case(self, text: str) -> str:
        """Convert text to title case.
        
        Args:
            text: Input text
            
        Returns:
            Text in title case
        """
        result = text.title()
        logger.debug(f"Converted text to title case (length: {len(text)})")
        return result

    def remove_punctuation(self, text: str) -> str:
        """Remove punctuation from text.
        
        Args:
            text: Input text
            
        Returns:
            Text without punctuation
        """
        result = re.sub(r'[^\w\s]', '', text)
        logger.debug(f"Removed punctuation from text")
        return result

    def extract_words(self, text: str, min_length: int = 1) -> List[str]:
        """Extract words from text.
        
        Args:
            text: Input text
            min_length: Minimum word length to include
            
        Returns:
            List of words
        """
        words = re.findall(r'\b\w+\b', text.lower())
        words = [w for w in words if len(w) >= min_length]
        logger.debug(f"Extracted {len(words)} words (min_length={min_length})")
        return words

    def word_frequency(self, text: str, top_n: int = 10) -> Dict[str, int]:
        """Calculate word frequency in text.
        
        Args:
            text: Input text
            top_n: Number of top frequent words to return
            
        Returns:
            Dictionary of word frequencies
        """
        words = self.extract_words(text)
        counter = Counter(words)
        top_words = dict(counter.most_common(top_n))
        
        logger.debug(f"Calculated word frequency for top {top_n} words")
        return top_words

    def replace_text(self, text: str, old: str, new: str, case_sensitive: bool = True) -> str:
        """Replace occurrences of text.
        
        Args:
            text: Input text
            old: Text to replace
            new: Replacement text
            case_sensitive: Whether replacement is case sensitive
            
        Returns:
            Text with replacements
        """
        if case_sensitive:
            result = text.replace(old, new)
        else:
            pattern = re.compile(re.escape(old), re.IGNORECASE)
            result = pattern.sub(new, text)
        
        logger.debug(f"Replaced '{old}' with '{new}' (case_sensitive={case_sensitive})")
        return result

    def truncate(self, text: str, max_length: int, suffix: str = "...") -> str:
        """Truncate text to maximum length.
        
        Args:
            text: Input text
            max_length: Maximum length
            suffix: Suffix to add if truncated
            
        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        
        truncate_at = max_length - len(suffix)
        result = text[:truncate_at] + suffix
        
        logger.debug(f"Truncated text from {len(text)} to {len(result)} characters")
        return result

    def extract_emails(self, text: str) -> List[str]:
        """Extract email addresses from text.
        
        Args:
            text: Input text
            
        Returns:
            List of email addresses
        """
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        
        logger.debug(f"Extracted {len(emails)} email addresses")
        return emails

    def extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text.
        
        Args:
            text: Input text
            
        Returns:
            List of URLs
        """
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        
        logger.debug(f"Extracted {len(urls)} URLs")
        return urls

