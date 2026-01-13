"""Base visualization class with common styling."""
import plotly.graph_objects as go
from typing import Optional

from config import Config


class BaseVisualization:
    """Base class for all Plotly visualizations with consistent styling."""

    # Theme configuration
    TEMPLATE = 'plotly_white'
    FONT_FAMILY = 'SF Pro Display, -apple-system, BlinkMacSystemFont, sans-serif'

    # Color scheme (iOS style)
    COLOR_SENT = Config.COLOR_SENT
    COLOR_RECEIVED = Config.COLOR_RECEIVED
    COLOR_IMESSAGE = Config.COLOR_IMESSAGE
    COLOR_SMS = Config.COLOR_SMS

    # Additional colors for variety
    COLORS_PALETTE = [
        '#007AFF',  # Blue
        '#34C759',  # Green
        '#FF9500',  # Orange
        '#AF52DE',  # Purple
        '#FF2D55',  # Pink
        '#5AC8FA',  # Light Blue
        '#FFCC00',  # Yellow
        '#FF3B30',  # Red
    ]

    @staticmethod
    def create_figure(
        title: str,
        subtitle: Optional[str] = None,
        height: int = Config.CHART_HEIGHT,
        width: int = Config.CHART_WIDTH
    ) -> go.Figure:
        """
        Create a base Plotly figure with consistent styling.

        Args:
            title: Chart title
            subtitle: Optional subtitle/description
            height: Chart height in pixels
            width: Chart width in pixels

        Returns:
            Configured Plotly Figure
        """
        # Combine title and subtitle
        full_title = title
        if subtitle:
            full_title = f"{title}<br><sub>{subtitle}</sub>"

        fig = go.Figure()

        fig.update_layout(
            template=BaseVisualization.TEMPLATE,
            title={
                'text': full_title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {
                    'family': BaseVisualization.FONT_FAMILY,
                    'size': 24,
                    'color': '#1C1C1E'
                }
            },
            font={
                'family': BaseVisualization.FONT_FAMILY,
                'size': 12,
                'color': '#1C1C1E'
            },
            height=height,
            width=width,
            plot_bgcolor='white',
            paper_bgcolor='white',
            hovermode='closest',
            hoverlabel=dict(
                bgcolor='white',
                font_size=12,
                font_family=BaseVisualization.FONT_FAMILY
            ),
            margin=dict(t=80, b=60, l=60, r=60),
        )

        return fig

    @staticmethod
    def format_seconds_to_human(seconds: float) -> str:
        """
        Format seconds into human-readable time string.

        Args:
            seconds: Time in seconds

        Returns:
            Formatted string (e.g., "5.3 minutes", "2.1 hours")
        """
        if seconds < 60:
            return f"{seconds:.1f} seconds"
        elif seconds < 3600:
            return f"{seconds / 60:.1f} minutes"
        elif seconds < 86400:
            return f"{seconds / 3600:.1f} hours"
        else:
            return f"{seconds / 86400:.1f} days"

    @staticmethod
    def add_source_annotation(fig: go.Figure, source_text: str = "Data: iMessage Archive"):
        """
        Add source annotation to bottom of chart.

        Args:
            fig: Plotly figure
            source_text: Source annotation text
        """
        fig.add_annotation(
            text=source_text,
            xref='paper',
            yref='paper',
            x=1,
            y=-0.15,
            showarrow=False,
            font=dict(size=10, color='gray'),
            xanchor='right'
        )
