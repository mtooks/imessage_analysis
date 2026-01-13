"""Utilities for handling Apple Cocoa timestamps."""
from datetime import datetime, timedelta
import pytz

# Apple Cocoa epoch starts at 2001-01-01 00:00:00 UTC
APPLE_COCOA_EPOCH = datetime(2001, 1, 1, tzinfo=pytz.UTC)


def cocoa_to_datetime(cocoa_timestamp: int) -> datetime:
    """
    Convert Apple Cocoa timestamp (nanoseconds since 2001-01-01) to Python datetime.

    Args:
        cocoa_timestamp: Timestamp in nanoseconds since 2001-01-01 00:00:00 UTC

    Returns:
        datetime object in UTC timezone
    """
    if cocoa_timestamp is None or cocoa_timestamp == 0:
        return None

    # Convert nanoseconds to seconds
    seconds = cocoa_timestamp / 1_000_000_000

    # Add to Apple epoch
    return APPLE_COCOA_EPOCH + timedelta(seconds=seconds)


def cocoa_to_local_datetime(cocoa_timestamp: int, local_tz='America/New_York') -> datetime:
    """
    Convert Apple Cocoa timestamp to local timezone datetime.

    Args:
        cocoa_timestamp: Timestamp in nanoseconds since 2001-01-01 00:00:00 UTC
        local_tz: Timezone string (default: America/New_York)

    Returns:
        datetime object in specified local timezone
    """
    utc_dt = cocoa_to_datetime(cocoa_timestamp)
    if utc_dt is None:
        return None

    # Convert to local timezone
    local_timezone = pytz.timezone(local_tz)
    return utc_dt.astimezone(local_timezone)


def get_one_year_ago() -> datetime:
    """
    Get datetime for one year ago from now in UTC.

    Returns:
        datetime object representing one year ago
    """
    return datetime.now(pytz.UTC) - timedelta(days=365)


def get_year_bounds(year: int) -> tuple:
    """
    Get start and end datetime for a specific year.

    Args:
        year: The year (e.g., 2025)

    Returns:
        Tuple of (start_date, end_date) as datetime objects in UTC
    """
    start = datetime(year, 1, 1, 0, 0, 0, tzinfo=pytz.UTC)
    end = datetime(year, 12, 31, 23, 59, 59, tzinfo=pytz.UTC)
    return start, end


def datetime_to_cocoa(dt: datetime) -> int:
    """
    Convert Python datetime to Apple Cocoa timestamp (nanoseconds).

    Args:
        dt: Python datetime object

    Returns:
        Timestamp in nanoseconds since 2001-01-01 00:00:00 UTC
    """
    # Ensure datetime is timezone-aware
    if dt.tzinfo is None:
        dt = pytz.UTC.localize(dt)

    # Calculate difference from Apple epoch
    delta = dt - APPLE_COCOA_EPOCH

    # Convert to nanoseconds
    return int(delta.total_seconds() * 1_000_000_000)
