"""Analyzer for fun engagement statistics and shareable insights."""
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re
import pandas as pd

from src.models import Chat, Message
from src.database import MessageDatabase


class EngagementAnalyzer:
    """Analyzes engagement patterns for fun, shareable statistics."""

    # Configuration
    INITIATION_GAP_HOURS = 2  # Hours of silence before a message counts as "initiating"
    LATE_NIGHT_START = 0  # Midnight
    LATE_NIGHT_END = 5  # 5 AM

    # Common profanity words (case-insensitive matching)
    PROFANITY_WORDS = {
        'fuck', 'fucking', 'fucked', 'fucker', 'fucks',
        'shit', 'shitting', 'shitty', 'bullshit',
        'damn', 'damned', 'dammit', 'goddamn',
        'ass', 'asshole', 'asses',
        'bitch', 'bitches', 'bitchy',
        'hell', 'crap', 'piss', 'pissed',
        'dick', 'dicks', 'cock', 'cocks',
        'bastard', 'bastards',
        'wtf', 'stfu', 'lmfao', 'af',
    }

    def __init__(
        self,
        db: MessageDatabase,
        chats: List[Chat],
        min_date: datetime,
        max_date: datetime = None
    ):
        """
        Initialize analyzer.

        Args:
            db: Database connection
            chats: List of chats to analyze
            min_date: Start of analysis period
            max_date: End of analysis period (optional)
        """
        self.db = db
        self.chats = chats
        self.min_date = min_date
        self.max_date = max_date
        self._all_messages_cache: Dict[int, List[Message]] = {}

    def _get_messages_for_chat(self, chat: Chat) -> List[Message]:
        """Get messages for a chat, with caching."""
        if chat.rowid not in self._all_messages_cache:
            self._all_messages_cache[chat.rowid] = self.db.get_all_messages_for_contact(
                chat.all_chat_ids or [chat.rowid],
                self.min_date,
                self.max_date
            )
        return self._all_messages_cache[chat.rowid]

    def get_conversation_initiator_stats(self) -> Dict[str, Any]:
        """
        Analyze who initiates conversations more.

        A conversation is considered "initiated" when someone sends a message
        after a gap of INITIATION_GAP_HOURS hours.

        Returns:
            Dictionary with initiator statistics
        """
        gap_seconds = self.INITIATION_GAP_HOURS * 60 * 60

        contact_stats = []
        total_user_initiations = 0
        total_contact_initiations = 0

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)
            if len(messages) < 2:
                continue

            sorted_msgs = sorted(messages, key=lambda m: m.date)
            user_init = 0
            contact_init = 0

            for i, msg in enumerate(sorted_msgs):
                # First message is always an initiation
                if i == 0:
                    if msg.is_from_me:
                        user_init += 1
                    else:
                        contact_init += 1
                    continue

                # Check gap from previous message
                prev_msg = sorted_msgs[i - 1]
                gap = (msg.date - prev_msg.date).total_seconds()

                if gap > gap_seconds:
                    if msg.is_from_me:
                        user_init += 1
                    else:
                        contact_init += 1

            total_initiations = user_init + contact_init
            if total_initiations > 0:
                contact_stats.append({
                    'contact_name': chat.contact_name,
                    'user_initiations': user_init,
                    'contact_initiations': contact_init,
                    'total_initiations': total_initiations,
                    'user_initiation_pct': user_init / total_initiations * 100
                })
                total_user_initiations += user_init
                total_contact_initiations += contact_init

        # Sort by who you initiate with most
        contact_stats.sort(key=lambda x: x['user_initiation_pct'], reverse=True)

        total = total_user_initiations + total_contact_initiations
        return {
            'total_user_initiations': total_user_initiations,
            'total_contact_initiations': total_contact_initiations,
            'user_initiation_pct': total_user_initiations / total * 100 if total > 0 else 50,
            'gap_hours': self.INITIATION_GAP_HOURS,
            'contacts_you_chase': contact_stats[:5],  # Top 5 you initiate most with
            'contacts_who_chase_you': sorted(contact_stats, key=lambda x: x['user_initiation_pct'])[:5],  # Top 5 who initiate with you
            'all_contacts': contact_stats
        }

    def get_dry_spells(self) -> Dict[str, Any]:
        """
        Find the longest gaps (dry spells) in conversations.

        Returns:
            Dictionary with dry spell statistics per contact
        """
        dry_spells = []

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)
            if len(messages) < 2:
                continue

            sorted_msgs = sorted(messages, key=lambda m: m.date)
            max_gap_seconds = 0
            gap_start = None
            gap_end = None

            for i in range(1, len(sorted_msgs)):
                prev_msg = sorted_msgs[i - 1]
                curr_msg = sorted_msgs[i]
                gap = (curr_msg.date - prev_msg.date).total_seconds()

                if gap > max_gap_seconds:
                    max_gap_seconds = gap
                    gap_start = prev_msg.date
                    gap_end = curr_msg.date

            if max_gap_seconds > 0:
                dry_spells.append({
                    'contact_name': chat.contact_name,
                    'gap_seconds': max_gap_seconds,
                    'gap_days': max_gap_seconds / (60 * 60 * 24),
                    'gap_start': gap_start,
                    'gap_end': gap_end
                })

        # Sort by longest gap
        dry_spells.sort(key=lambda x: x['gap_seconds'], reverse=True)

        # Find overall longest
        longest = dry_spells[0] if dry_spells else None

        return {
            'longest_overall': longest,
            'top_5_dry_spells': dry_spells[:5],
            'all_dry_spells': dry_spells
        }

    def get_late_night_friends(self) -> Dict[str, Any]:
        """
        Find friends you text most during late night hours (midnight to 5am).

        Returns two friends:
        - Highest count of late night messages
        - Highest percentage of messages that are late night

        Returns:
            Dictionary with late night friend statistics
        """
        late_night_stats = []

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)
            if not messages:
                continue

            total_count = len(messages)
            late_night_count = 0

            for msg in messages:
                hour = msg.date.hour
                if self.LATE_NIGHT_START <= hour < self.LATE_NIGHT_END:
                    late_night_count += 1

            if late_night_count > 0:
                late_night_stats.append({
                    'contact_name': chat.contact_name,
                    'late_night_count': late_night_count,
                    'total_messages': total_count,
                    'late_night_pct': late_night_count / total_count * 100
                })

        # Sort by count for highest count friend
        by_count = sorted(late_night_stats, key=lambda x: x['late_night_count'], reverse=True)

        # Sort by percentage for highest percentage friend (min 20 messages to qualify)
        qualified = [s for s in late_night_stats if s['total_messages'] >= 20]
        by_pct = sorted(qualified, key=lambda x: x['late_night_pct'], reverse=True)

        return {
            'highest_count_friend': by_count[0] if by_count else None,
            'highest_pct_friend': by_pct[0] if by_pct else None,
            'late_night_hours': f"{self.LATE_NIGHT_START}:00 - {self.LATE_NIGHT_END}:00",
            'top_5_by_count': by_count[:5],
            'top_5_by_pct': by_pct[:5]
        }

    def get_longest_conversation_day(self) -> Dict[str, Any]:
        """
        Find the single day with the most messages exchanged with one friend.

        Returns:
            Dictionary with conversation marathon statistics
        """
        # Group messages by contact and date
        contact_daily_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        contact_daily_messages: Dict[str, Dict[str, List[Message]]] = defaultdict(lambda: defaultdict(list))

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)
            for msg in messages:
                date_key = msg.date.strftime('%Y-%m-%d')
                contact_daily_counts[chat.contact_name][date_key] += 1
                contact_daily_messages[chat.contact_name][date_key].append(msg)

        # Find the maximum
        max_count = 0
        max_contact = None
        max_date = None
        max_messages = []

        for contact_name, daily_counts in contact_daily_counts.items():
            for date_key, count in daily_counts.items():
                if count > max_count:
                    max_count = count
                    max_contact = contact_name
                    max_date = date_key
                    max_messages = contact_daily_messages[contact_name][date_key]

        # Calculate sent vs received for that day
        sent = sum(1 for m in max_messages if m.is_from_me)
        received = max_count - sent

        # Get first and last message times
        if max_messages:
            sorted_msgs = sorted(max_messages, key=lambda m: m.date)
            first_msg_time = sorted_msgs[0].date.strftime('%H:%M')
            last_msg_time = sorted_msgs[-1].date.strftime('%H:%M')
            duration_hours = (sorted_msgs[-1].date - sorted_msgs[0].date).total_seconds() / 3600
        else:
            first_msg_time = None
            last_msg_time = None
            duration_hours = 0

        # Also find top 5 conversation days
        all_days = []
        for contact_name, daily_counts in contact_daily_counts.items():
            for date_key, count in daily_counts.items():
                all_days.append({
                    'contact_name': contact_name,
                    'date': date_key,
                    'message_count': count
                })
        all_days.sort(key=lambda x: x['message_count'], reverse=True)

        return {
            'contact_name': max_contact,
            'date': max_date,
            'message_count': max_count,
            'sent': sent,
            'received': received,
            'first_message_time': first_msg_time,
            'last_message_time': last_msg_time,
            'duration_hours': duration_hours,
            'top_5_days': all_days[:5]
        }

    def get_longest_messages(self) -> Dict[str, Any]:
        """
        Find the longest single messages sent and received.

        Returns:
            Dictionary with longest message statistics
        """
        longest_sent = None
        longest_sent_length = 0
        longest_sent_contact = None

        longest_received = None
        longest_received_length = 0
        longest_received_contact = None

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)
            for msg in messages:
                if not msg.text:
                    continue

                length = len(msg.text)

                if msg.is_from_me and length > longest_sent_length:
                    longest_sent_length = length
                    longest_sent = msg
                    longest_sent_contact = chat.contact_name
                elif not msg.is_from_me and length > longest_received_length:
                    longest_received_length = length
                    longest_received = msg
                    longest_received_contact = chat.contact_name

        def format_message_preview(msg: Optional[Message], max_preview: int = 200) -> Optional[str]:
            if not msg or not msg.text:
                return None
            text = msg.text
            if len(text) > max_preview:
                return text[:max_preview] + "..."
            return text

        return {
            'longest_sent': {
                'contact_name': longest_sent_contact,
                'length': longest_sent_length,
                'date': longest_sent.date if longest_sent else None,
                'preview': format_message_preview(longest_sent),
                'full_text': longest_sent.text if longest_sent else None
            } if longest_sent else None,
            'longest_received': {
                'contact_name': longest_received_contact,
                'length': longest_received_length,
                'date': longest_received.date if longest_received else None,
                'preview': format_message_preview(longest_received),
                'full_text': longest_received.text if longest_received else None
            } if longest_received else None
        }

    def _count_profanity(self, text: str) -> int:
        """Count profanity words in a text string."""
        if not text:
            return 0
        # Split on word boundaries and count matches
        words = re.findall(r'\b\w+\b', text.lower())
        return sum(1 for word in words if word in self.PROFANITY_WORDS)

    def get_most_profane_contact(self) -> Dict[str, Any]:
        """
        Find the contact who uses the most profanity.

        Returns:
            Dictionary with profanity statistics
        """
        contact_profanity = []

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)

            # Only count profanity in messages received (from the contact)
            total_profanity = 0
            total_messages = 0
            example_messages = []

            for msg in messages:
                if not msg.is_from_me and msg.text:
                    count = self._count_profanity(msg.text)
                    total_profanity += count
                    total_messages += 1
                    if count > 0 and len(example_messages) < 3:
                        example_messages.append(msg.text[:100] + ('...' if len(msg.text) > 100 else ''))

            if total_profanity > 0:
                contact_profanity.append({
                    'contact_name': chat.contact_name,
                    'profanity_count': total_profanity,
                    'message_count': total_messages,
                    'profanity_rate': total_profanity / total_messages if total_messages > 0 else 0,
                    'example_messages': example_messages
                })

        # Sort by total profanity count
        contact_profanity.sort(key=lambda x: x['profanity_count'], reverse=True)

        return {
            'most_profane': contact_profanity[0] if contact_profanity else None,
            'top_5_profane': contact_profanity[:5],
            'all_contacts': contact_profanity
        }

    def get_disliked_messages(self) -> Dict[str, Any]:
        """
        Find messages that start with 'Disliked' or 'Liked' (reactions to long messages).

        In iMessage, reactions to messages show as "Liked [message]" or "Disliked [message]"
        when the original message is long.

        Returns:
            Dictionary with reaction message statistics
        """
        disliked_sent = []  # Messages you sent that got disliked
        disliked_received = []  # Dislikes you sent to their messages

        for chat in self.chats:
            messages = self._get_messages_for_chat(chat)

            for msg in messages:
                if not msg.text:
                    continue

                text = msg.text.strip()

                # Check for "Disliked" reactions
                if text.startswith('Disliked "') or text.startswith('Disliked "'):
                    # Extract the original message content
                    # Format is: Disliked "original message content"
                    match = re.match(r'Disliked ["""](.+)["""]$', text, re.DOTALL)
                    original_content = match.group(1) if match else text[10:]

                    entry = {
                        'contact_name': chat.contact_name,
                        'original_message': original_content,
                        'original_length': len(original_content),
                        'date': msg.date,
                        'preview': original_content[:150] + ('...' if len(original_content) > 150 else '')
                    }

                    if msg.is_from_me:
                        # You disliked their message
                        disliked_received.append(entry)
                    else:
                        # They disliked your message
                        disliked_sent.append(entry)

        # Sort by original message length (longest first)
        disliked_sent.sort(key=lambda x: x['original_length'], reverse=True)
        disliked_received.sort(key=lambda x: x['original_length'], reverse=True)

        return {
            'longest_disliked_sent': disliked_sent[0] if disliked_sent else None,
            'longest_disliked_received': disliked_received[0] if disliked_received else None,
            'all_disliked_sent': disliked_sent[:10],
            'all_disliked_received': disliked_received[:10],
            'total_dislikes_received': len(disliked_sent),  # Others disliked your messages
            'total_dislikes_sent': len(disliked_received),  # You disliked others' messages
        }

    def get_all_engagement_stats(self) -> Dict[str, Any]:
        """
        Get all engagement statistics in one call.

        Returns:
            Dictionary with all engagement statistics
        """
        return {
            'initiator_stats': self.get_conversation_initiator_stats(),
            'dry_spells': self.get_dry_spells(),
            'late_night_friends': self.get_late_night_friends(),
            'conversation_marathon': self.get_longest_conversation_day(),
            'longest_messages': self.get_longest_messages(),
            'profanity': self.get_most_profane_contact(),
            'disliked_messages': self.get_disliked_messages()
        }
