"""Utilities for text processing and analysis."""
import emoji
import re


def count_emojis(text: str) -> int:
    """
    Count the number of emojis in a text string.

    Args:
        text: Input text

    Returns:
        Number of emojis found
    """
    if not text:
        return 0

    # Count emojis using the emoji library
    return emoji.emoji_count(text)


def get_message_length(text: str) -> int:
    """
    Get the character length of a message, excluding None/empty strings.

    Args:
        text: Message text

    Returns:
        Length of text, or 0 if None/empty
    """
    if not text:
        return 0
    return len(text)


def extract_emojis(text: str) -> list:
    """
    Extract all emojis from a text string.

    Args:
        text: Input text

    Returns:
        List of emoji characters found
    """
    if not text:
        return []

    return [char for char in text if char in emoji.EMOJI_DATA]


def strip_emojis(text: str) -> str:
    """
    Remove all emojis from a text string.

    Args:
        text: Input text

    Returns:
        Text with emojis removed
    """
    if not text:
        return text

    return emoji.replace_emoji(text, '')


def is_mostly_emoji(text: str, threshold: float = 0.5) -> bool:
    """
    Check if a message is mostly emojis.

    Args:
        text: Message text
        threshold: Ratio of emojis to total characters

    Returns:
        True if emoji ratio exceeds threshold
    """
    if not text:
        return False

    emoji_count = count_emojis(text)
    total_chars = len(text.strip())

    if total_chars == 0:
        return False

    return (emoji_count / total_chars) >= threshold
