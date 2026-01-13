"""Data models for iMessage analysis."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class Message:
    """Represents a single iMessage or SMS message."""
    rowid: int
    text: Optional[str]
    is_from_me: bool  # True if sent by user, False if received
    date: datetime
    handle_id: int
    service: str  # 'iMessage' or 'SMS'
    is_read: bool = False
    is_delivered: bool = False


@dataclass
class Chat:
    """Represents a conversation thread (may consolidate multiple chat IDs for same contact)."""
    rowid: int  # Primary chat ID
    chat_identifier: str  # Phone number or chat###... for groups
    display_name: Optional[str]  # Non-null for group chats
    style: int  # 45 for iMessage 1-on-1, 43 for group
    service_name: str  # 'iMessage' or 'SMS'
    is_group: bool
    contact_name: str  # Resolved contact identifier
    all_chat_ids: List[int] = field(default_factory=list)  # All chat IDs for this contact (aliases)


@dataclass
class ConversationMetrics:
    """Aggregated metrics for a single conversation."""
    chat_id: int
    contact_name: str
    total_messages: int
    messages_sent: int
    messages_received: int
    avg_message_length_sent: float
    avg_message_length_received: float
    user_reply_times: List[float] = field(default_factory=list)  # in seconds
    contact_reply_times: List[float] = field(default_factory=list)  # in seconds
    emoji_count_sent: int = 0
    emoji_count_received: int = 0
    imessage_count: int = 0
    sms_count: int = 0


@dataclass
class ReplyTimeStats:
    """Statistical summary of reply times."""
    median: float  # in seconds
    mean: float
    percentile_25: float
    percentile_75: float
    min: float
    max: float
    count: int


@dataclass
class OverallStats:
    """Overall statistics across all conversations."""
    total_messages: int
    total_sent: int
    total_received: int
    total_conversations: int
    date_range_start: datetime
    date_range_end: datetime
    most_talked_to_contact: str
    most_talked_to_count: int
    avg_messages_per_day: float
    avg_messages_per_conversation: float
