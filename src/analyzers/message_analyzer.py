"""Analyzer for message volume and basic statistics."""
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd

from src.models import Chat, Message, ConversationMetrics, OverallStats
from src.database import MessageDatabase
from src.utils.text_utils import get_message_length, count_emojis


class MessageAnalyzer:
    """Analyzes message volume, counts, and basic statistics."""

    def __init__(self, db: MessageDatabase, chats: List[Chat], min_date: datetime):
        """
        Initialize analyzer.

        Args:
            db: Database connection
            chats: List of chats to analyze
            min_date: Minimum message date
        """
        self.db = db
        self.chats = chats
        self.min_date = min_date
        self._conversation_metrics = None

    def analyze_all_conversations(self) -> pd.DataFrame:
        """
        Analyze all conversations and return per-chat metrics.

        Returns:
            DataFrame with columns: chat_id, contact_name, total_messages,
            messages_sent, messages_received, avg_length_sent, avg_length_received
        """
        metrics_list = []

        for chat in self.chats:
            metrics = self._analyze_conversation(chat)
            metrics_list.append({
                'chat_id': metrics.chat_id,
                'contact_name': metrics.contact_name,
                'total_messages': metrics.total_messages,
                'messages_sent': metrics.messages_sent,
                'messages_received': metrics.messages_received,
                'avg_message_length_sent': metrics.avg_message_length_sent,
                'avg_message_length_received': metrics.avg_message_length_received,
                'emoji_count_sent': metrics.emoji_count_sent,
                'emoji_count_received': metrics.emoji_count_received,
                'imessage_count': metrics.imessage_count,
                'sms_count': metrics.sms_count,
            })

        df = pd.DataFrame(metrics_list)
        self._conversation_metrics = df
        return df

    def _analyze_conversation(self, chat: Chat) -> ConversationMetrics:
        """
        Analyze a single conversation.

        Args:
            chat: Chat to analyze

        Returns:
            ConversationMetrics object
        """
        messages = self.db.get_all_messages_for_contact(chat.all_chat_ids or [chat.rowid], self.min_date)

        # Count messages
        messages_sent = sum(1 for m in messages if m.is_from_me)
        messages_received = len(messages) - messages_sent

        # Calculate average message lengths
        sent_lengths = [get_message_length(m.text) for m in messages if m.is_from_me and m.text]
        received_lengths = [get_message_length(m.text) for m in messages if not m.is_from_me and m.text]

        avg_length_sent = sum(sent_lengths) / len(sent_lengths) if sent_lengths else 0
        avg_length_received = sum(received_lengths) / len(received_lengths) if received_lengths else 0

        # Count emojis
        emoji_sent = sum(count_emojis(m.text) for m in messages if m.is_from_me and m.text)
        emoji_received = sum(count_emojis(m.text) for m in messages if not m.is_from_me and m.text)

        # Count by service type
        imessage_count = sum(1 for m in messages if m.service == 'iMessage')
        sms_count = len(messages) - imessage_count

        return ConversationMetrics(
            chat_id=chat.rowid,
            contact_name=chat.contact_name,
            total_messages=len(messages),
            messages_sent=messages_sent,
            messages_received=messages_received,
            avg_message_length_sent=avg_length_sent,
            avg_message_length_received=avg_length_received,
            emoji_count_sent=emoji_sent,
            emoji_count_received=emoji_received,
            imessage_count=imessage_count,
            sms_count=sms_count,
        )

    def get_top_contacts(self, n: int = 10) -> pd.DataFrame:
        """
        Get top N contacts by message volume.

        Args:
            n: Number of top contacts to return

        Returns:
            DataFrame sorted by total_messages descending
        """
        if self._conversation_metrics is None:
            self.analyze_all_conversations()

        return self._conversation_metrics.nlargest(n, 'total_messages')

    def get_overall_stats(self) -> OverallStats:
        """
        Calculate overall statistics across all conversations.

        Returns:
            OverallStats object
        """
        if self._conversation_metrics is None:
            self.analyze_all_conversations()

        df = self._conversation_metrics

        # Find most talked to contact
        top_contact_idx = df['total_messages'].idxmax()
        top_contact = df.loc[top_contact_idx]

        # Calculate date range
        import pytz
        date_range_end = datetime.now(pytz.UTC)
        days_in_range = (date_range_end - self.min_date).days

        return OverallStats(
            total_messages=int(df['total_messages'].sum()),
            total_sent=int(df['messages_sent'].sum()),
            total_received=int(df['messages_received'].sum()),
            total_conversations=len(self.chats),
            date_range_start=self.min_date,
            date_range_end=date_range_end,
            most_talked_to_contact=top_contact['contact_name'],
            most_talked_to_count=int(top_contact['total_messages']),
            avg_messages_per_day=df['total_messages'].sum() / max(days_in_range, 1),
            avg_messages_per_conversation=df['total_messages'].mean(),
        )

    def get_message_distribution_by_service(self) -> Dict[str, int]:
        """
        Get breakdown of messages by service type (iMessage vs SMS).

        Returns:
            Dictionary with 'iMessage' and 'SMS' counts
        """
        if self._conversation_metrics is None:
            self.analyze_all_conversations()

        df = self._conversation_metrics
        return {
            'iMessage': int(df['imessage_count'].sum()),
            'SMS': int(df['sms_count'].sum()),
        }

    def get_emoji_stats(self) -> Dict[str, Any]:
        """
        Get emoji usage statistics.

        Returns:
            Dictionary with emoji stats
        """
        if self._conversation_metrics is None:
            self.analyze_all_conversations()

        df = self._conversation_metrics

        return {
            'total_emojis_sent': int(df['emoji_count_sent'].sum()),
            'total_emojis_received': int(df['emoji_count_received'].sum()),
            'avg_emojis_per_message_sent': df['emoji_count_sent'].sum() / df['messages_sent'].sum(),
            'avg_emojis_per_message_received': df['emoji_count_received'].sum() / df['messages_received'].sum(),
            'top_emoji_users': df.nlargest(5, 'emoji_count_received')[['contact_name', 'emoji_count_received']].to_dict('records'),
        }
