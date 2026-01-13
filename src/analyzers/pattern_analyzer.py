"""Analyzer for temporal messaging patterns."""
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
import pytz

from src.models import Chat, Message
from src.database import MessageDatabase
from config import Config


class PatternAnalyzer:
    """Analyzes temporal patterns in messaging behavior."""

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
        self._all_messages = None

    def _load_all_messages(self) -> pd.DataFrame:
        """
        Load all messages into a DataFrame for analysis.

        Returns:
            DataFrame with message data
        """
        if self._all_messages is not None:
            return self._all_messages

        all_messages = []

        for chat in self.chats:
            messages = self.db.get_all_messages_for_contact(chat.all_chat_ids or [chat.rowid], self.min_date)

            for msg in messages:
                # Convert to local timezone for pattern analysis
                local_dt = msg.date.astimezone(pytz.timezone('America/New_York'))

                all_messages.append({
                    'chat_id': chat.rowid,
                    'contact_name': chat.contact_name,
                    'is_from_me': msg.is_from_me,
                    'date': msg.date,
                    'local_date': local_dt,
                    'hour': local_dt.hour,
                    'day_of_week': local_dt.weekday(),  # 0=Monday, 6=Sunday
                    'day_name': local_dt.strftime('%A'),
                    'date_only': local_dt.date(),
                })

        self._all_messages = pd.DataFrame(all_messages)
        return self._all_messages

    def analyze_hourly_patterns(self) -> pd.DataFrame:
        """
        Analyze message patterns by hour of day (0-23).

        Returns:
            DataFrame with columns: hour, messages_sent, messages_received, total
        """
        df = self._load_all_messages()

        hourly = df.groupby(['hour', 'is_from_me']).size().unstack(fill_value=0)
        hourly.columns = ['received', 'sent']
        hourly['total'] = hourly['sent'] + hourly['received']

        return hourly.reset_index()

    def analyze_daily_patterns(self) -> pd.DataFrame:
        """
        Analyze message patterns by day of week.

        Returns:
            DataFrame with columns: day_of_week, day_name, messages_sent, messages_received, total
        """
        df = self._load_all_messages()

        daily = df.groupby(['day_of_week', 'day_name', 'is_from_me']).size().unstack(fill_value=0)
        daily.columns = ['received', 'sent']
        daily['total'] = daily['sent'] + daily['received']

        return daily.reset_index()

    def analyze_weekly_patterns(self) -> pd.DataFrame:
        """
        Analyze message patterns by week over the year.

        Returns:
            DataFrame with columns: week_start, messages_sent, messages_received, total
        """
        df = self._load_all_messages()

        # Group by week
        df['week_start'] = df['local_date'].apply(lambda x: x - pd.Timedelta(days=x.weekday()))

        weekly = df.groupby(['week_start', 'is_from_me']).size().unstack(fill_value=0)
        weekly.columns = ['received', 'sent']
        weekly['total'] = weekly['sent'] + weekly['received']

        return weekly.reset_index()

    def analyze_time_of_day_categories(self) -> Dict[str, Dict[str, int]]:
        """
        Categorize messages into time of day buckets.

        Returns:
            Dictionary mapping category names to sent/received/total counts
        """
        df = self._load_all_messages()

        categories = {}

        for category, (start_hour, end_hour) in Config.TIME_OF_DAY.items():
            mask = (df['hour'] >= start_hour) & (df['hour'] < end_hour)
            subset = df[mask]

            sent = len(subset[subset['is_from_me']])
            received = len(subset) - sent

            categories[category] = {
                'sent': sent,
                'received': received,
                'total': len(subset),
            }

        return categories

    def get_peak_hours(self, n: int = 3) -> List[Dict[str, Any]]:
        """
        Get peak messaging hours.

        Args:
            n: Number of peak hours to return

        Returns:
            List of dicts with hour and message count
        """
        hourly = self.analyze_hourly_patterns()
        top_hours = hourly.nlargest(n, 'total')

        return top_hours[['hour', 'total']].to_dict('records')

    def get_peak_days(self) -> List[Dict[str, Any]]:
        """
        Get peak messaging days of week.

        Returns:
            List of dicts with day_name and message count, sorted by count
        """
        daily = self.analyze_daily_patterns()
        sorted_days = daily.sort_values('total', ascending=False)

        return sorted_days[['day_name', 'total']].to_dict('records')

    def analyze_heatmap_data(self) -> pd.DataFrame:
        """
        Generate data for hour × day of week heatmap.

        Returns:
            DataFrame with columns: hour, day_of_week, day_name, count
        """
        df = self._load_all_messages()

        heatmap = df.groupby(['hour', 'day_of_week', 'day_name']).size().reset_index(name='count')

        return heatmap

    def get_messaging_timeline(self) -> pd.DataFrame:
        """
        Get daily message counts over time.

        Returns:
            DataFrame with columns: date, messages_sent, messages_received, total
        """
        df = self._load_all_messages()

        timeline = df.groupby(['date_only', 'is_from_me']).size().unstack(fill_value=0)
        timeline.columns = ['received', 'sent']
        timeline['total'] = timeline['sent'] + timeline['received']

        # Calculate 7-day moving average
        timeline['total_7d_avg'] = timeline['total'].rolling(window=7, min_periods=1).mean()
        timeline['sent_7d_avg'] = timeline['sent'].rolling(window=7, min_periods=1).mean()
        timeline['received_7d_avg'] = timeline['received'].rolling(window=7, min_periods=1).mean()

        return timeline.reset_index()
