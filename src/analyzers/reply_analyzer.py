"""Analyzer for reply time calculations."""
from typing import List, Tuple, Dict, Any
from datetime import datetime
import pandas as pd
import numpy as np

from src.models import Chat, Message, ReplyTimeStats
from src.database import MessageDatabase
from config import Config


class ReplyAnalyzer:
    """Analyzes reply times and response patterns."""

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
        self._reply_data = None

    def calculate_reply_times(self, messages: List[Message]) -> Tuple[List[float], List[float]]:
        """
        Calculate reply times from a list of messages.

        Logic:
        - Iterate through messages chronologically
        - When sender changes, record time difference as a reply time
        - Separate user reply times from contact reply times

        Args:
            messages: List of Message objects in any order

        Returns:
            Tuple of (user_reply_times, contact_reply_times) in seconds
        """
        if not messages or len(messages) < 2:
            return [], []

        # Sort messages by date
        sorted_messages = sorted(messages, key=lambda m: m.date)

        user_reply_times = []
        contact_reply_times = []
        last_sender = None
        last_timestamp = None

        for msg in sorted_messages:
            # Check if sender has changed (indicating a reply)
            if last_sender is not None and last_sender != msg.is_from_me:
                # Calculate time difference in seconds
                reply_time = (msg.date - last_timestamp).total_seconds()

                # Only count positive reply times (ignore clock issues)
                if reply_time > 0:
                    if msg.is_from_me:
                        # User replied to contact
                        user_reply_times.append(reply_time)
                    else:
                        # Contact replied to user
                        contact_reply_times.append(reply_time)

            # Update last sender and timestamp
            last_sender = msg.is_from_me
            last_timestamp = msg.date

        return user_reply_times, contact_reply_times

    def analyze_all_conversations(self) -> pd.DataFrame:
        """
        Analyze reply times for all conversations.

        Returns:
            DataFrame with columns: chat_id, contact_name, user_median_reply,
            contact_median_reply, user_reply_count, contact_reply_count
        """
        reply_data = []

        for chat in self.chats:
            messages = self.db.get_all_messages_for_contact(chat.all_chat_ids or [chat.rowid], self.min_date)

            if len(messages) < 2:
                continue

            user_times, contact_times = self.calculate_reply_times(messages)

            # Calculate statistics if we have data
            user_stats = self._calculate_stats(user_times) if user_times else None
            contact_stats = self._calculate_stats(contact_times) if contact_times else None

            reply_data.append({
                'chat_id': chat.rowid,
                'contact_name': chat.contact_name,
                'user_reply_times': user_times,
                'contact_reply_times': contact_times,
                'user_median_reply': user_stats.median if user_stats else None,
                'user_mean_reply': user_stats.mean if user_stats else None,
                'user_p25_reply': user_stats.percentile_25 if user_stats else None,
                'user_p75_reply': user_stats.percentile_75 if user_stats else None,
                'user_reply_count': len(user_times),
                'contact_median_reply': contact_stats.median if contact_stats else None,
                'contact_mean_reply': contact_stats.mean if contact_stats else None,
                'contact_p25_reply': contact_stats.percentile_25 if contact_stats else None,
                'contact_p75_reply': contact_stats.percentile_75 if contact_stats else None,
                'contact_reply_count': len(contact_times),
            })

        df = pd.DataFrame(reply_data)
        self._reply_data = df
        return df

    def _calculate_stats(self, reply_times: List[float]) -> ReplyTimeStats:
        """
        Calculate statistical summary of reply times.

        Args:
            reply_times: List of reply times in seconds

        Returns:
            ReplyTimeStats object
        """
        if not reply_times:
            return ReplyTimeStats(
                median=0, mean=0, percentile_25=0, percentile_75=0,
                min=0, max=0, count=0
            )

        arr = np.array(reply_times)

        return ReplyTimeStats(
            median=float(np.median(arr)),
            mean=float(np.mean(arr)),
            percentile_25=float(np.percentile(arr, 25)),
            percentile_75=float(np.percentile(arr, 75)),
            min=float(np.min(arr)),
            max=float(np.max(arr)),
            count=len(reply_times)
        )

    def get_overall_reply_stats(self) -> Dict[str, Any]:
        """
        Get overall reply time statistics across all conversations.

        Returns:
            Dictionary with aggregated reply time stats
        """
        if self._reply_data is None:
            self.analyze_all_conversations()

        # Aggregate all reply times
        all_user_times = []
        all_contact_times = []

        for _, row in self._reply_data.iterrows():
            all_user_times.extend(row['user_reply_times'])
            all_contact_times.extend(row['contact_reply_times'])

        user_stats = self._calculate_stats(all_user_times) if all_user_times else None
        contact_stats = self._calculate_stats(all_contact_times) if all_contact_times else None

        return {
            'user': {
                'median_seconds': user_stats.median if user_stats else 0,
                'median_minutes': user_stats.median / 60 if user_stats else 0,
                'mean_seconds': user_stats.mean if user_stats else 0,
                'mean_minutes': user_stats.mean / 60 if user_stats else 0,
                'p25_minutes': user_stats.percentile_25 / 60 if user_stats else 0,
                'p75_minutes': user_stats.percentile_75 / 60 if user_stats else 0,
                'total_replies': user_stats.count if user_stats else 0,
            },
            'contact': {
                'median_seconds': contact_stats.median if contact_stats else 0,
                'median_minutes': contact_stats.median / 60 if contact_stats else 0,
                'mean_seconds': contact_stats.mean if contact_stats else 0,
                'mean_minutes': contact_stats.mean / 60 if contact_stats else 0,
                'p25_minutes': contact_stats.percentile_25 / 60 if contact_stats else 0,
                'p75_minutes': contact_stats.percentile_75 / 60 if contact_stats else 0,
                'total_replies': contact_stats.count if contact_stats else 0,
            }
        }

    def categorize_reply_speeds(self) -> Dict[str, int]:
        """
        Categorize all user reply times into buckets.

        Returns:
            Dictionary mapping category names to counts
        """
        if self._reply_data is None:
            self.analyze_all_conversations()

        # Aggregate all user reply times
        all_user_times = []
        for _, row in self._reply_data.iterrows():
            all_user_times.extend(row['user_reply_times'])

        # Categorize into buckets
        categories = {cat: 0 for cat in Config.REPLY_BUCKETS.keys()}

        for reply_time in all_user_times:
            for category, threshold in Config.REPLY_BUCKETS.items():
                if reply_time <= threshold:
                    categories[category] += 1
                    break

        return categories

    def get_fastest_slowest_conversations(self, n: int = 5) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Get fastest and slowest conversations by user median reply time.

        Args:
            n: Number of conversations to return for each

        Returns:
            Tuple of (fastest_df, slowest_df)
        """
        if self._reply_data is None:
            self.analyze_all_conversations()

        # Filter to conversations with enough replies
        df = self._reply_data[self._reply_data['user_reply_count'] >= 3].copy()

        if df.empty:
            return pd.DataFrame(), pd.DataFrame()

        # Sort by user median reply time
        fastest = df.nsmallest(n, 'user_median_reply')[['contact_name', 'user_median_reply', 'user_reply_count']]
        slowest = df.nlargest(n, 'user_median_reply')[['contact_name', 'user_median_reply', 'user_reply_count']]

        return fastest, slowest

    def get_reply_comparison_data(self, n: int = 10) -> pd.DataFrame:
        """
        Get reply time comparison data for top N conversations.

        Args:
            n: Number of top conversations to return

        Returns:
            DataFrame with user and contact reply stats
        """
        if self._reply_data is None:
            self.analyze_all_conversations()

        # Get top N by total reply count
        df = self._reply_data.copy()
        df['total_replies'] = df['user_reply_count'] + df['contact_reply_count']
        df = df.nlargest(n, 'total_replies')

        return df[['contact_name', 'user_median_reply', 'contact_median_reply',
                   'user_p25_reply', 'user_p75_reply', 'contact_p25_reply', 'contact_p75_reply',
                   'user_reply_count', 'contact_reply_count']]
