"""Configuration settings for iMessage analysis."""
from pathlib import Path
import os

class Config:
    """Configuration constants for iMessage analysis."""

    # Database
    DB_PATH = os.path.expanduser("~/Library/Messages/chat.db")

    # Contact name resolution (can be slow for many contacts)
    RESOLVE_CONTACT_NAMES = True  # Set to True to lookup names from Contacts app

    # Analysis parameters
    MIN_MESSAGES_PER_CHAT = 10
    ANALYSIS_DAYS = 365

    # Reply time buckets (in seconds)
    REPLY_BUCKETS = {
        'Instant (<1min)': 60,
        'Quick (1-5min)': 300,
        'Normal (5-30min)': 1800,
        'Delayed (30min-2hr)': 7200,
        'Late (2-12hr)': 43200,
        'Very Late (12hr+)': float('inf')
    }

    # Time of day categories (hour ranges)
    TIME_OF_DAY = {
        'Night': (0, 6),
        'Morning': (6, 12),
        'Afternoon': (12, 18),
        'Evening': (18, 24)
    }

    # Output
    OUTPUT_DIR = Path("output")

    # Visualization
    TOP_N_CONTACTS = 10
    CHART_HEIGHT = 500
    CHART_WIDTH = 1200

    # Colors (iOS style)
    COLOR_SENT = '#007AFF'      # iOS blue
    COLOR_RECEIVED = '#8E8E93'  # iOS gray
    COLOR_IMESSAGE = '#007AFF'
    COLOR_SMS = '#34C759'       # iOS green
