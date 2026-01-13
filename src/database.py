"""Database access layer for iMessage database."""
import sqlite3
from typing import Iterator, List, Dict, Optional, Tuple
from datetime import datetime
import os

from src.models import Message, Chat
from src.utils.date_utils import cocoa_to_datetime, datetime_to_cocoa
from src.utils.contact_utils import format_contact_display, get_canonical_identifier, is_saved_contact


class MessageDatabase:
    """Wrapper for accessing the iMessage SQLite database."""

    def __init__(self, db_path: str):
        """
        Initialize database connection.

        Args:
            db_path: Path to chat.db file
        """
        self.db_path = os.path.expanduser(db_path)
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"iMessage database not found at {self.db_path}")

        self._connection = None

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection."""
        if self._connection is None:
            # Expand user path and ensure it exists
            expanded_path = os.path.expanduser(self.db_path)

            if not os.path.exists(expanded_path):
                raise FileNotFoundError(f"Database not found at {expanded_path}")

            # Open in read-only mode
            # Note: URI mode with ?mode=ro can be finicky, so we use immutable flag instead
            self._connection = sqlite3.connect(f"file:{expanded_path}?immutable=1", uri=True, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row

        return self._connection

    def close(self):
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def get_one_on_one_chats(self, min_date: datetime, min_messages: int = 10) -> List[Chat]:
        """
        Get all 1-on-1 chats with activity after min_date.

        Filters out:
        - Group chats
        - Chats with fewer than min_messages
        - One-sided conversations (automated texts, notifications)

        Args:
            min_date: Minimum date for message activity
            min_messages: Minimum number of messages required

        Returns:
            List of Chat objects
        """
        conn = self._get_connection()
        min_date_cocoa = datetime_to_cocoa(min_date)

        # Query to get 1-on-1 chats with message counts
        # Filter for style=45 (iMessage 1-on-1), exclude chat identifiers starting with 'chat'
        query = """
        SELECT
            c.ROWID as chat_id,
            c.chat_identifier,
            c.display_name,
            c.style,
            c.service_name,
            COUNT(DISTINCT m.ROWID) as message_count,
            SUM(CASE WHEN m.is_from_me = 1 THEN 1 ELSE 0 END) as sent_count,
            SUM(CASE WHEN m.is_from_me = 0 THEN 1 ELSE 0 END) as received_count
        FROM chat c
        LEFT JOIN chat_message_join cmj ON c.ROWID = cmj.chat_id
        LEFT JOIN message m ON cmj.message_id = m.ROWID AND m.date >= ?
        WHERE
            c.chat_identifier NOT LIKE 'chat%'
        GROUP BY c.ROWID
        HAVING
            message_count >= ?
            AND sent_count > 0
        ORDER BY message_count DESC
        """

        cursor = conn.execute(query, (min_date_cocoa, min_messages))

        # First pass: collect all chats and group by canonical identifier
        raw_chats = []
        for row in cursor:
            # Determine if it's a group chat
            # Note: display_name can be empty string '' (not NULL), so use bool() to check
            is_group = bool(row['display_name']) or row['chat_identifier'].startswith('chat')

            # Skip group chats
            if is_group:
                continue

            raw_chats.append({
                'chat_id': row['chat_id'],
                'chat_identifier': row['chat_identifier'],
                'display_name': row['display_name'],
                'style': row['style'],
                'service_name': row['service_name'],
                'message_count': row['message_count'],
                'sent_count': row['sent_count'],
                'received_count': row['received_count']
            })

        # Group chats by canonical identifier to consolidate aliases
        canonical_groups: Dict[str, List[dict]] = {}
        for chat_data in raw_chats:
            canonical = get_canonical_identifier(chat_data['chat_identifier'])
            if canonical not in canonical_groups:
                canonical_groups[canonical] = []
            canonical_groups[canonical].append(chat_data)

        # Build consolidated Chat objects with total message counts
        chats_with_counts = []
        for canonical, group in canonical_groups.items():
            # Sort by message count descending, use the one with most messages as primary
            group.sort(key=lambda x: x['message_count'], reverse=True)
            primary = group[0]

            # Skip unsaved contacts (phone numbers/emails not in address book)
            if not is_saved_contact(primary['chat_identifier']):
                continue

            # Collect all chat IDs for this contact
            all_chat_ids = [c['chat_id'] for c in group]

            # Resolve contact name
            contact_name = format_contact_display(primary['chat_identifier'])

            # Calculate total message count across all aliases
            total_messages = sum(c['message_count'] for c in group)

            chat = Chat(
                rowid=primary['chat_id'],
                chat_identifier=primary['chat_identifier'],
                display_name=primary['display_name'],
                style=primary['style'],
                service_name=primary['service_name'] or 'iMessage',
                is_group=False,
                contact_name=contact_name,
                all_chat_ids=all_chat_ids
            )
            chats_with_counts.append((chat, total_messages))

        # Sort by total message count
        chats_with_counts.sort(key=lambda x: x[1], reverse=True)

        return [chat for chat, _ in chats_with_counts]

    def get_messages_for_chat(
        self,
        chat_id: int,
        min_date: datetime,
        max_date: datetime = None
    ) -> Iterator[Message]:
        """
        Stream messages for a specific chat.

        Returns an iterator to avoid loading all messages into memory.

        Args:
            chat_id: Chat ROWID
            min_date: Minimum message date
            max_date: Maximum message date (optional)

        Yields:
            Message objects in chronological order
        """
        conn = self._get_connection()
        min_date_cocoa = datetime_to_cocoa(min_date)

        if max_date:
            max_date_cocoa = datetime_to_cocoa(max_date)
            query = """
            SELECT
                m.ROWID,
                m.text,
                m.is_from_me,
                m.date,
                m.handle_id,
                m.service,
                m.is_read,
                m.is_delivered
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            WHERE
                cmj.chat_id = ?
                AND m.date >= ?
                AND m.date <= ?
            ORDER BY m.date ASC
            """
            cursor = conn.execute(query, (chat_id, min_date_cocoa, max_date_cocoa))
        else:
            query = """
            SELECT
                m.ROWID,
                m.text,
                m.is_from_me,
                m.date,
                m.handle_id,
                m.service,
                m.is_read,
                m.is_delivered
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            WHERE
                cmj.chat_id = ?
                AND m.date >= ?
            ORDER BY m.date ASC
            """
            cursor = conn.execute(query, (chat_id, min_date_cocoa))

        for row in cursor:
            # Convert Apple Cocoa timestamp to datetime
            date = cocoa_to_datetime(row['date'])

            message = Message(
                rowid=row['ROWID'],
                text=row['text'],
                is_from_me=bool(row['is_from_me']),
                date=date,
                handle_id=row['handle_id'],
                service=row['service'] or 'iMessage',
                is_read=bool(row['is_read']),
                is_delivered=bool(row['is_delivered'])
            )
            yield message

    def get_all_messages_for_chat(
        self,
        chat_id: int,
        min_date: datetime,
        max_date: datetime = None
    ) -> List[Message]:
        """
        Get all messages for a chat as a list.

        Args:
            chat_id: Chat ROWID
            min_date: Minimum message date
            max_date: Maximum message date (optional)

        Returns:
            List of Message objects
        """
        return list(self.get_messages_for_chat(chat_id, min_date, max_date))

    def get_all_messages_for_contact(
        self,
        chat_ids: List[int],
        min_date: datetime,
        max_date: datetime = None
    ) -> List[Message]:
        """
        Get all messages for a contact across multiple chat IDs (aliases).

        This consolidates messages from multiple chat threads (e.g., phone + email)
        that belong to the same contact.

        Args:
            chat_ids: List of Chat ROWIDs for this contact
            min_date: Minimum message date
            max_date: Maximum message date (optional)

        Returns:
            List of Message objects sorted by date
        """
        all_messages = []
        for chat_id in chat_ids:
            all_messages.extend(self.get_messages_for_chat(chat_id, min_date, max_date))

        # Sort by date
        all_messages.sort(key=lambda m: m.date)
        return all_messages

    def get_message_count_by_chat(self, min_date: datetime) -> Dict[int, int]:
        """
        Get message counts for all chats.

        Args:
            min_date: Minimum message date

        Returns:
            Dictionary mapping chat_id to message count
        """
        conn = self._get_connection()
        min_date_cocoa = datetime_to_cocoa(min_date)

        query = """
        SELECT
            cmj.chat_id,
            COUNT(*) as message_count
        FROM chat_message_join cmj
        JOIN message m ON cmj.message_id = m.ROWID
        WHERE m.date >= ?
        GROUP BY cmj.chat_id
        """

        cursor = conn.execute(query, (min_date_cocoa,))
        return {row['chat_id']: row['message_count'] for row in cursor}

    def has_two_way_conversation(self, chat_id: int, min_date: datetime) -> bool:
        """
        Check if a chat has two-way conversation (user has sent at least one message).

        This filters out automated texts and notifications.

        Args:
            chat_id: Chat ROWID
            min_date: Minimum message date

        Returns:
            True if user has sent at least one message
        """
        conn = self._get_connection()
        min_date_cocoa = datetime_to_cocoa(min_date)

        query = """
        SELECT COUNT(*) as sent_count
        FROM message m
        JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
        WHERE
            cmj.chat_id = ?
            AND m.date >= ?
            AND m.is_from_me = 1
        """

        cursor = conn.execute(query, (chat_id, min_date_cocoa))
        row = cursor.fetchone()

        return row['sent_count'] > 0

    def get_contact_name_for_chat(self, chat_id: int) -> Optional[str]:
        """
        Get contact name/identifier for a chat.

        For 1-on-1 chats, this resolves to the actual contact name if available.

        Args:
            chat_id: Chat ROWID

        Returns:
            Contact name or identifier
        """
        conn = self._get_connection()

        # For 1-on-1 chats, use the chat_identifier directly
        query = """
        SELECT chat_identifier, display_name
        FROM chat
        WHERE ROWID = ?
        """

        cursor = conn.execute(query, (chat_id,))
        row = cursor.fetchone()

        if row:
            # For group chats, use display_name; otherwise resolve contact name
            if row['display_name']:
                return row['display_name']
            else:
                return format_contact_display(row['chat_identifier'])

        return None

    def get_chat_participants(self, chat_id: int) -> List[str]:
        """
        Get all participants (phone numbers/emails) for a chat.

        Args:
            chat_id: Chat ROWID

        Returns:
            List of participant identifiers
        """
        conn = self._get_connection()

        query = """
        SELECT h.id
        FROM handle h
        JOIN chat_handle_join chj ON h.ROWID = chj.handle_id
        WHERE chj.chat_id = ?
        """

        cursor = conn.execute(query, (chat_id,))
        return [row['id'] for row in cursor]

    def get_total_message_count(self, min_date: datetime) -> int:
        """
        Get total message count across all chats.

        Args:
            min_date: Minimum message date

        Returns:
            Total number of messages
        """
        conn = self._get_connection()
        min_date_cocoa = datetime_to_cocoa(min_date)

        query = "SELECT COUNT(*) as total FROM message WHERE date >= ?"
        cursor = conn.execute(query, (min_date_cocoa,))
        row = cursor.fetchone()

        return row['total'] if row else 0

    def get_yearly_contact_rankings(self, year1: int, year2: int) -> List[Dict]:
        """
        Get message counts by contact for two years for comparison.

        Args:
            year1: First year (e.g., 2024)
            year2: Second year (e.g., 2025)

        Returns:
            List of dicts with contact_identifier, count_year1, count_year2
        """
        from datetime import datetime
        import pytz

        conn = self._get_connection()

        # Calculate Cocoa timestamps for year boundaries
        epoch = datetime(2001, 1, 1, tzinfo=pytz.UTC)
        start_y1 = datetime(year1, 1, 1, tzinfo=pytz.UTC)
        start_y2 = datetime(year2, 1, 1, tzinfo=pytz.UTC)
        start_y3 = datetime(year2 + 1, 1, 1, tzinfo=pytz.UTC)

        ts_y1 = int((start_y1 - epoch).total_seconds() * 1_000_000_000)
        ts_y2 = int((start_y2 - epoch).total_seconds() * 1_000_000_000)
        ts_y3 = int((start_y3 - epoch).total_seconds() * 1_000_000_000)

        query = """
        WITH msg_year1 AS (
            SELECT
                c.chat_identifier,
                COUNT(*) as msg_count
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            JOIN chat c ON cmj.chat_id = c.ROWID
            WHERE m.date >= ? AND m.date < ?
            AND c.chat_identifier NOT LIKE 'chat%'
            GROUP BY c.chat_identifier
        ),
        msg_year2 AS (
            SELECT
                c.chat_identifier,
                COUNT(*) as msg_count
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            JOIN chat c ON cmj.chat_id = c.ROWID
            WHERE m.date >= ? AND m.date < ?
            AND c.chat_identifier NOT LIKE 'chat%'
            GROUP BY c.chat_identifier
        )
        SELECT
            COALESCE(a.chat_identifier, b.chat_identifier) as contact,
            COALESCE(a.msg_count, 0) as count_year1,
            COALESCE(b.msg_count, 0) as count_year2
        FROM msg_year1 a
        FULL OUTER JOIN msg_year2 b ON a.chat_identifier = b.chat_identifier
        WHERE COALESCE(a.msg_count, 0) > 0 OR COALESCE(b.msg_count, 0) > 50
        ORDER BY count_year2 DESC
        """

        cursor = conn.execute(query, (ts_y1, ts_y2, ts_y2, ts_y3))

        # Consolidate results by canonical identifier (same as get_one_on_one_chats)
        # This ensures contacts with multiple identifiers (phone + email) are combined
        canonical_counts: Dict[str, Dict[str, int]] = {}
        for row in cursor:
            identifier = row['contact']

            # Skip unsaved contacts
            if not is_saved_contact(identifier):
                continue

            canonical = get_canonical_identifier(identifier)

            if canonical not in canonical_counts:
                canonical_counts[canonical] = {
                    'contact_identifier': canonical,
                    'count_year1': 0,
                    'count_year2': 0
                }

            canonical_counts[canonical]['count_year1'] += row['count_year1']
            canonical_counts[canonical]['count_year2'] += row['count_year2']

        # Convert to list and sort by year2 count descending
        results = list(canonical_counts.values())
        results.sort(key=lambda x: x['count_year2'], reverse=True)

        return results

    def get_half_year_contact_rankings(self, year: int) -> List[Dict]:
        """
        Get message counts by contact for first half vs second half of a year.

        Args:
            year: The year to analyze (e.g., 2025)

        Returns:
            List of dicts with contact_identifier, count_h1, count_h2
        """
        from datetime import datetime
        import pytz

        conn = self._get_connection()

        # Calculate Cocoa timestamps for half-year boundaries
        epoch = datetime(2001, 1, 1, tzinfo=pytz.UTC)
        start_h1 = datetime(year, 1, 1, tzinfo=pytz.UTC)      # Jan 1
        start_h2 = datetime(year, 7, 1, tzinfo=pytz.UTC)      # Jul 1
        end_h2 = datetime(year + 1, 1, 1, tzinfo=pytz.UTC)    # Jan 1 next year

        ts_h1 = int((start_h1 - epoch).total_seconds() * 1_000_000_000)
        ts_h2 = int((start_h2 - epoch).total_seconds() * 1_000_000_000)
        ts_end = int((end_h2 - epoch).total_seconds() * 1_000_000_000)

        query = """
        WITH msg_h1 AS (
            SELECT
                c.chat_identifier,
                COUNT(*) as msg_count
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            JOIN chat c ON cmj.chat_id = c.ROWID
            WHERE m.date >= ? AND m.date < ?
            AND c.chat_identifier NOT LIKE 'chat%'
            GROUP BY c.chat_identifier
        ),
        msg_h2 AS (
            SELECT
                c.chat_identifier,
                COUNT(*) as msg_count
            FROM message m
            JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            JOIN chat c ON cmj.chat_id = c.ROWID
            WHERE m.date >= ? AND m.date < ?
            AND c.chat_identifier NOT LIKE 'chat%'
            GROUP BY c.chat_identifier
        )
        SELECT
            COALESCE(a.chat_identifier, b.chat_identifier) as contact,
            COALESCE(a.msg_count, 0) as count_h1,
            COALESCE(b.msg_count, 0) as count_h2
        FROM msg_h1 a
        FULL OUTER JOIN msg_h2 b ON a.chat_identifier = b.chat_identifier
        WHERE COALESCE(a.msg_count, 0) > 0 OR COALESCE(b.msg_count, 0) > 0
        ORDER BY (COALESCE(a.msg_count, 0) + COALESCE(b.msg_count, 0)) DESC
        """

        cursor = conn.execute(query, (ts_h1, ts_h2, ts_h2, ts_end))

        # Consolidate results by canonical identifier and filter unsaved contacts
        canonical_counts: Dict[str, Dict[str, int]] = {}
        for row in cursor:
            identifier = row['contact']

            # Skip unsaved contacts
            if not is_saved_contact(identifier):
                continue

            canonical = get_canonical_identifier(identifier)

            if canonical not in canonical_counts:
                canonical_counts[canonical] = {
                    'contact_identifier': canonical,
                    'count_h1': 0,
                    'count_h2': 0
                }

            canonical_counts[canonical]['count_h1'] += row['count_h1']
            canonical_counts[canonical]['count_h2'] += row['count_h2']

        # Convert to list and sort by H2 count descending
        results = list(canonical_counts.values())
        results.sort(key=lambda x: x['count_h2'], reverse=True)

        return results
