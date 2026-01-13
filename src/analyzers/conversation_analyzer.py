"""Analyzer for conversation dynamics and balance."""
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
import numpy as np

from src.models import Chat, Message
from src.database import MessageDatabase
from src.utils.text_utils import get_message_length, count_emojis


class ConversationAnalyzer:
    """Analyzes conversation dynamics, balance, and patterns."""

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
        self._conversation_data = None

    def analyze_all_conversations(self) -> pd.DataFrame:
        """
        Analyze conversation dynamics for all chats.

        Returns:
            DataFrame with balance and dynamics metrics
        """
        conv_data = []

        for chat in self.chats:
            messages = self.db.get_all_messages_for_contact(chat.all_chat_ids or [chat.rowid], self.min_date)

            if len(messages) < 2:
                continue

            balance = self._analyze_conversation_balance(messages)
            balance['chat_id'] = chat.rowid
            balance['contact_name'] = chat.contact_name

            conv_data.append(balance)

        df = pd.DataFrame(conv_data)
        self._conversation_data = df
        return df

    def _analyze_conversation_balance(self, messages: List[Message]) -> Dict[str, Any]:
        """
        Analyze balance for a single conversation.

        Args:
            messages: List of messages

        Returns:
            Dictionary with balance metrics
        """
        if not messages:
            return {}

        # Count messages
        sent_count = sum(1 for m in messages if m.is_from_me)
        received_count = len(messages) - sent_count

        # Calculate message ratio (sent/received)
        message_ratio = sent_count / received_count if received_count > 0 else float('inf')

        # Calculate message lengths (word counts)
        sent_lengths = [get_message_length(m.text) for m in messages if m.is_from_me and m.text]
        received_lengths = [get_message_length(m.text) for m in messages if not m.is_from_me and m.text]

        avg_length_sent = np.mean(sent_lengths) if sent_lengths else 0
        avg_length_received = np.mean(received_lengths) if received_lengths else 0

        # Calculate total words sent and received
        total_words_sent = sum(sent_lengths)
        total_words_received = sum(received_lengths)

        # Calculate length ratio (sent/received) and words ratio (received/sent)
        length_ratio = avg_length_sent / avg_length_received if avg_length_received > 0 else float('inf')
        words_ratio = total_words_received / total_words_sent if total_words_sent > 0 else float('inf')

        # Calculate initiation rate (who starts conversations)
        initiations_user = self._count_initiations(messages, is_user=True)
        initiations_contact = self._count_initiations(messages, is_user=False)
        total_initiations = initiations_user + initiations_contact
        initiation_rate = initiations_user / total_initiations if total_initiations > 0 else 0.5

        # Calculate emoji usage
        emoji_sent = sum(count_emojis(m.text) for m in messages if m.is_from_me and m.text)
        emoji_received = sum(count_emojis(m.text) for m in messages if not m.is_from_me and m.text)

        return {
            'sent_count': sent_count,
            'received_count': received_count,
            'message_ratio': message_ratio,
            'avg_length_sent': avg_length_sent,
            'avg_length_received': avg_length_received,
            'length_ratio': length_ratio,
            'total_words_sent': total_words_sent,
            'total_words_received': total_words_received,
            'words_ratio': words_ratio,  # received/sent - >1 means they send more words
            'initiation_rate': initiation_rate,
            'initiations_user': initiations_user,
            'initiations_contact': initiations_contact,
            'emoji_sent': emoji_sent,
            'emoji_received': emoji_received,
            'total_messages': len(messages),
        }

    def _count_initiations(self, messages: List[Message], is_user: bool) -> int:
        """
        Count how many times a person initiates a conversation.

        A person initiates if they send a message after a gap of > 2 hours
        or if they send the first message.

        Args:
            messages: List of messages
            is_user: True to count user initiations, False for contact

        Returns:
            Number of initiations
        """
        if not messages:
            return 0

        sorted_messages = sorted(messages, key=lambda m: m.date)
        initiations = 0
        INITIATION_GAP_SECONDS = 2 * 60 * 60  # 2 hours

        for i, msg in enumerate(sorted_messages):
            if msg.is_from_me != is_user:
                continue

            # First message is always an initiation
            if i == 0:
                initiations += 1
                continue

            # Check gap from previous message
            prev_msg = sorted_messages[i - 1]
            gap = (msg.date - prev_msg.date).total_seconds()

            # If gap > 2 hours and this person is sending, it's an initiation
            if gap > INITIATION_GAP_SECONDS:
                initiations += 1

        return initiations

    def get_balance_scatter_data(self) -> pd.DataFrame:
        """
        Get data for balance scatter plot (message ratio vs length ratio).

        Returns:
            DataFrame with ratio data
        """
        if self._conversation_data is None:
            self.analyze_all_conversations()

        df = self._conversation_data.copy()

        # Filter out extreme outliers for better visualization
        df = df[(df['message_ratio'] < 10) & (df['length_ratio'] < 10)]

        return df[['contact_name', 'message_ratio', 'length_ratio', 'total_messages']]

    def get_words_ratio_data(self, n: int = 10) -> Dict[str, pd.DataFrame]:
        """
        Get top N highest and lowest words received/sent ratios.

        Args:
            n: Number of contacts to show for each category

        Returns:
            Dictionary with 'highest' and 'lowest' DataFrames
        """
        if self._conversation_data is None:
            self.analyze_all_conversations()

        df = self._conversation_data.copy()

        # Filter out infinite ratios and very low message counts
        df = df[(df['words_ratio'] != float('inf')) & (df['total_messages'] >= 20)]

        # Get top N highest (they send more words to you)
        highest = df.nlargest(n, 'words_ratio')[['contact_name', 'words_ratio', 'total_words_sent', 'total_words_received']]

        # Get top N lowest (you send more words to them)
        lowest = df.nsmallest(n, 'words_ratio')[['contact_name', 'words_ratio', 'total_words_sent', 'total_words_received']]

        return {
            'highest': highest,
            'lowest': lowest
        }

    def get_message_length_comparison(self) -> Dict[str, List[float]]:
        """
        Get message length distributions for user vs contacts.

        Returns:
            Dictionary with 'user' and 'contact' length lists
        """
        all_user_lengths = []
        all_contact_lengths = []

        for chat in self.chats:
            messages = self.db.get_all_messages_for_contact(chat.all_chat_ids or [chat.rowid], self.min_date)

            for msg in messages:
                if not msg.text:
                    continue

                length = get_message_length(msg.text)
                if msg.is_from_me:
                    all_user_lengths.append(length)
                else:
                    all_contact_lengths.append(length)

        return {
            'user': all_user_lengths,
            'contact': all_contact_lengths,
        }

    def get_emoji_usage_by_contact(self, n: int = 10) -> pd.DataFrame:
        """
        Get emoji usage statistics by contact.

        Args:
            n: Number of top contacts to return

        Returns:
            DataFrame with emoji counts
        """
        if self._conversation_data is None:
            self.analyze_all_conversations()

        df = self._conversation_data.copy()
        df['total_emojis'] = df['emoji_sent'] + df['emoji_received']

        top_emoji = df.nlargest(n, 'total_emojis')

        return top_emoji[['contact_name', 'emoji_sent', 'emoji_received', 'total_emojis']]

    def get_conversation_initiator_stats(self) -> Dict[str, Any]:
        """
        Get overall statistics about conversation initiation.

        Returns:
            Dictionary with initiation stats
        """
        if self._conversation_data is None:
            self.analyze_all_conversations()

        df = self._conversation_data

        total_user_init = df['initiations_user'].sum()
        total_contact_init = df['initiations_contact'].sum()
        total_init = total_user_init + total_contact_init

        return {
            'user_initiations': int(total_user_init),
            'contact_initiations': int(total_contact_init),
            'user_initiation_rate': total_user_init / total_init if total_init > 0 else 0.5,
            'conversations_where_user_initiates_more': int((df['initiation_rate'] > 0.5).sum()),
            'conversations_where_contact_initiates_more': int((df['initiation_rate'] < 0.5).sum()),
        }
