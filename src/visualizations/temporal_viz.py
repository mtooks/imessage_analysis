"""Visualizations for temporal patterns."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Any

from src.visualizations.base_viz import BaseVisualization


class TemporalVisualizations(BaseVisualization):
    """Create temporal pattern visualizations."""

    @staticmethod
    def create_timeline_chart(timeline_df: pd.DataFrame) -> go.Figure:
        """
        Create line chart showing messages over time with moving average.

        Args:
            timeline_df: DataFrame with date, sent, received, total columns

        Returns:
            Plotly Figure
        """
        # Convert to plain Python lists
        dates = timeline_df['date_only'].tolist()
        sent = timeline_df['sent'].tolist()
        received = timeline_df['received'].tolist()
        sent_avg = timeline_df['sent_7d_avg'].tolist()
        received_avg = timeline_df['received_7d_avg'].tolist()

        fig = BaseVisualization.create_figure(
            title="Messages Over Time",
            subtitle="Daily message count with 7-day moving average",
            height=500
        )

        # Add sent messages line
        fig.add_trace(go.Scatter(
            x=dates,
            y=sent,
            name='Sent',
            line=dict(color=BaseVisualization.COLOR_SENT, width=1),
            mode='lines',
            opacity=0.3,
            hovertemplate='%{x}<br>Sent: %{y}<extra></extra>'
        ))

        # Add received messages line
        fig.add_trace(go.Scatter(
            x=dates,
            y=received,
            name='Received',
            line=dict(color=BaseVisualization.COLOR_RECEIVED, width=1),
            mode='lines',
            opacity=0.3,
            hovertemplate='%{x}<br>Received: %{y}<extra></extra>'
        ))

        # Add 7-day moving average for sent
        fig.add_trace(go.Scatter(
            x=dates,
            y=sent_avg,
            name='Sent (7-day avg)',
            line=dict(color=BaseVisualization.COLOR_SENT, width=3),
            mode='lines',
            hovertemplate='%{x}<br>7-day avg sent: %{y:.1f}<extra></extra>'
        ))

        # Add 7-day moving average for received
        fig.add_trace(go.Scatter(
            x=dates,
            y=received_avg,
            name='Received (7-day avg)',
            line=dict(color=BaseVisualization.COLOR_RECEIVED, width=3),
            mode='lines',
            hovertemplate='%{x}<br>7-day avg received: %{y:.1f}<extra></extra>'
        ))

        fig.update_layout(
            xaxis_title='Date',
            yaxis_title='Number of Messages',
            showlegend=True,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            xaxis=dict(
                rangeslider=dict(visible=True),
                type='date'
            )
        )

        return fig

    @staticmethod
    def create_hourly_heatmap(heatmap_df: pd.DataFrame) -> go.Figure:
        """
        Create heatmap of message activity by hour and day of week.

        Args:
            heatmap_df: DataFrame with hour, day_of_week, day_name, count columns

        Returns:
            Plotly Figure
        """
        # Pivot data for heatmap
        pivot = heatmap_df.pivot_table(
            values='count',
            index='hour',
            columns='day_name',
            aggfunc='sum',
            fill_value=0
        )

        # Reorder columns to Mon-Sun
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        pivot = pivot[[col for col in day_order if col in pivot.columns]]

        fig = BaseVisualization.create_figure(
            title="Message Activity Heatmap",
            subtitle="Messages by hour of day and day of week",
            height=600
        )

        # Convert to plain Python lists
        fig.add_trace(go.Heatmap(
            z=pivot.values.tolist(),
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale='Blues',
            hovertemplate='%{x}<br>%{y}:00<br>Messages: %{z}<extra></extra>',
            colorbar=dict(title='Messages')
        ))

        fig.update_layout(
            xaxis_title='Day of Week',
            yaxis_title='Hour of Day',
            yaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=1
            )
        )

        return fig

    @staticmethod
    def create_day_of_week_chart(daily_df: pd.DataFrame) -> go.Figure:
        """
        Create bar chart showing messages by day of week.

        Args:
            daily_df: DataFrame with day_name, sent, received columns

        Returns:
            Plotly Figure
        """
        # Reorder to start with Monday
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        daily_df = daily_df.set_index('day_name').reindex(day_order).reset_index()

        # Convert to plain Python lists
        days = daily_df['day_name'].tolist()
        sent = daily_df['sent'].tolist()
        received = daily_df['received'].tolist()

        fig = BaseVisualization.create_figure(
            title="Messages by Day of Week",
            subtitle="Total messages sent and received",
            height=450
        )

        # Add sent bar
        fig.add_trace(go.Bar(
            name='Sent',
            x=days,
            y=sent,
            marker_color=BaseVisualization.COLOR_SENT,
            hovertemplate='%{x}<br>Sent: %{y:,}<extra></extra>'
        ))

        # Add received bar
        fig.add_trace(go.Bar(
            name='Received',
            x=days,
            y=received,
            marker_color=BaseVisualization.COLOR_RECEIVED,
            hovertemplate='%{x}<br>Received: %{y:,}<extra></extra>'
        ))

        fig.update_layout(
            barmode='stack',
            xaxis_title='Day of Week',
            yaxis_title='Number of Messages',
            showlegend=True,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )

        return fig

    @staticmethod
    def create_time_of_day_pie(time_categories: Dict[str, Dict[str, int]]) -> go.Figure:
        """
        Create pie chart for time of day distribution.

        Args:
            time_categories: Dict mapping category names to counts

        Returns:
            Plotly Figure
        """
        labels = list(time_categories.keys())
        values = [cat['total'] for cat in time_categories.values()]

        fig = BaseVisualization.create_figure(
            title="Messages by Time of Day",
            subtitle="Distribution across morning, afternoon, evening, and night",
            height=450
        )

        # Custom colors for time of day
        colors = {
            'Morning': '#FFCC00',    # Yellow
            'Afternoon': '#FF9500',  # Orange
            'Evening': '#007AFF',    # Blue
            'Night': '#5856D6',      # Indigo
        }
        color_list = [colors.get(label, '#8E8E93') for label in labels]

        fig.add_trace(go.Pie(
            labels=labels,
            values=values,
            marker=dict(colors=color_list),
            textinfo='label+percent',
            hovertemplate='<b>%{label}</b><br>Messages: %{value}<br>Percentage: %{percent}<extra></extra>'
        ))

        return fig

    @staticmethod
    def create_hourly_bar_chart(hourly_df: pd.DataFrame) -> go.Figure:
        """
        Create bar chart showing messages by hour.

        Args:
            hourly_df: DataFrame with hour, sent, received columns

        Returns:
            Plotly Figure
        """
        # Convert to plain Python lists
        hours = hourly_df['hour'].tolist()
        sent = hourly_df['sent'].tolist()
        received = hourly_df['received'].tolist()

        fig = BaseVisualization.create_figure(
            title="Messages by Hour of Day",
            subtitle="24-hour distribution",
            height=450
        )

        fig.add_trace(go.Bar(
            name='Sent',
            x=hours,
            y=sent,
            marker_color=BaseVisualization.COLOR_SENT,
            hovertemplate='Hour %{x}:00<br>Sent: %{y:,}<extra></extra>'
        ))

        fig.add_trace(go.Bar(
            name='Received',
            x=hours,
            y=received,
            marker_color=BaseVisualization.COLOR_RECEIVED,
            hovertemplate='Hour %{x}:00<br>Received: %{y:,}<extra></extra>'
        ))

        fig.update_layout(
            barmode='stack',
            xaxis_title='Hour of Day',
            yaxis_title='Number of Messages',
            xaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=2
            ),
            showlegend=True,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )

        return fig
