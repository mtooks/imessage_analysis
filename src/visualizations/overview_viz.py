"""Visualizations for overview and summary statistics."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Any, List

from src.visualizations.base_viz import BaseVisualization
from src.models import OverallStats
from src.utils.contact_utils import format_contact_display


class OverviewVisualizations(BaseVisualization):
    """Create overview and summary visualizations."""

    @staticmethod
    def create_top_contacts_chart(conversation_df: pd.DataFrame, n: int = 10) -> go.Figure:
        """
        Create horizontal stacked bar chart of top N contacts by message volume.

        Args:
            conversation_df: DataFrame with conversation metrics
            n: Number of top contacts to show

        Returns:
            Plotly Figure
        """
        # Get top N contacts, sorted ascending so highest appears at top
        top_n = conversation_df.nlargest(n, 'total_messages').sort_values('total_messages', ascending=True)

        # Convert to plain Python lists to avoid binary encoding issues
        names = top_n['contact_name'].tolist()
        sent = top_n['messages_sent'].tolist()
        received = top_n['messages_received'].tolist()

        fig = BaseVisualization.create_figure(
            title=f"Top {n} Contacts by Message Volume",
            subtitle="Total messages sent and received"
        )

        # Add sent messages bar (horizontal)
        fig.add_trace(go.Bar(
            name='Sent',
            y=names,
            x=sent,
            orientation='h',
            marker_color=BaseVisualization.COLOR_SENT,
            hovertemplate='<b>%{y}</b><br>Sent: %{x:,}<extra></extra>'
        ))

        # Add received messages bar (horizontal)
        fig.add_trace(go.Bar(
            name='Received',
            y=names,
            x=received,
            orientation='h',
            marker_color=BaseVisualization.COLOR_RECEIVED,
            hovertemplate='<b>%{y}</b><br>Received: %{x:,}<extra></extra>'
        ))

        fig.update_layout(
            barmode='stack',
            xaxis_title='Number of Messages',
            yaxis_title='',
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
    def create_stats_cards_html(overall_stats: OverallStats) -> str:
        """
        Create HTML for stats cards.

        Args:
            overall_stats: Overall statistics

        Returns:
            HTML string
        """
        cards_html = f"""
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0;">
            <div style="background: linear-gradient(135deg, #007AFF 0%, #0051D5 100%); color: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Total Messages</div>
                <div style="font-size: 32px; font-weight: bold;">{overall_stats.total_messages:,}</div>
                <div style="font-size: 12px; opacity: 0.8; margin-top: 8px;">Sent: {overall_stats.total_sent:,} | Received: {overall_stats.total_received:,}</div>
            </div>

            <div style="background: linear-gradient(135deg, #34C759 0%, #248A3D 100%); color: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Conversations</div>
                <div style="font-size: 32px; font-weight: bold;">{overall_stats.total_conversations}</div>
                <div style="font-size: 12px; opacity: 0.8; margin-top: 8px;">1-on-1 chats analyzed</div>
            </div>

            <div style="background: linear-gradient(135deg, #FF9500 0%, #C93400 100%); color: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Most Talked To</div>
                <div style="font-size: 20px; font-weight: bold; margin-top: 8px;">{overall_stats.most_talked_to_contact[:30]}</div>
                <div style="font-size: 12px; opacity: 0.8; margin-top: 8px;">{overall_stats.most_talked_to_count:,} messages</div>
            </div>

            <div style="background: linear-gradient(135deg, #AF52DE 0%, #8944AB 100%); color: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Daily Average</div>
                <div style="font-size: 32px; font-weight: bold;">{overall_stats.avg_messages_per_day:.1f}</div>
                <div style="font-size: 12px; opacity: 0.8; margin-top: 8px;">messages per day</div>
            </div>

            <div style="background: linear-gradient(135deg, #5AC8FA 0%, #007AFF 100%); color: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                <div style="font-size: 14px; opacity: 0.9; margin-bottom: 8px;">Date Range</div>
                <div style="font-size: 16px; font-weight: bold; margin-top: 8px;">{overall_stats.date_range_start.strftime('%Y-%m-%d')}</div>
                <div style="font-size: 14px; margin-top: 4px;">to</div>
                <div style="font-size: 16px; font-weight: bold;">{overall_stats.date_range_end.strftime('%Y-%m-%d')}</div>
            </div>
        </div>
        """
        return cards_html

    @staticmethod
    def create_message_distribution_pie(conversation_df: pd.DataFrame, n: int = 10) -> go.Figure:
        """
        Create pie chart showing message distribution across top contacts.

        Args:
            conversation_df: DataFrame with conversation metrics
            n: Number of top contacts to show individually

        Returns:
            Plotly Figure
        """
        # Get top N and group the rest as "Others"
        top_n = conversation_df.nlargest(n, 'total_messages')
        others_count = int(conversation_df[~conversation_df.index.isin(top_n.index)]['total_messages'].sum())

        # Convert to plain Python lists
        labels = top_n['contact_name'].tolist() + (['Others'] if others_count > 0 else [])
        values = top_n['total_messages'].tolist() + ([others_count] if others_count > 0 else [])

        fig = BaseVisualization.create_figure(
            title="Message Distribution by Contact",
            subtitle="Percentage of total messages"
        )

        fig.add_trace(go.Pie(
            labels=labels,
            values=values,
            marker=dict(colors=BaseVisualization.COLORS_PALETTE),
            textinfo='label+percent',
            hovertemplate='<b>%{label}</b><br>Messages: %{value}<br>Percentage: %{percent}<extra></extra>'
        ))

        return fig

    @staticmethod
    def create_service_breakdown_pie(service_counts: Dict[str, int]) -> go.Figure:
        """
        Create pie chart for iMessage vs SMS breakdown.

        Args:
            service_counts: Dictionary with 'iMessage' and 'SMS' counts

        Returns:
            Plotly Figure
        """
        fig = BaseVisualization.create_figure(
            title="iMessage vs SMS",
            subtitle="Message distribution by service type",
            height=400
        )

        fig.add_trace(go.Pie(
            labels=list(service_counts.keys()),
            values=list(service_counts.values()),
            marker=dict(colors=[BaseVisualization.COLOR_IMESSAGE, BaseVisualization.COLOR_SMS]),
            textinfo='label+percent',
            hovertemplate='<b>%{label}</b><br>Messages: %{value}<br>Percentage: %{percent}<extra></extra>'
        ))

        return fig

    @staticmethod
    def create_year_over_year_rankings(
        yearly_data: List[Dict],
        year1: int,
        year2: int,
        n: int = 15
    ) -> go.Figure:
        """
        Create F1-style bump chart showing contact ranking changes year over year.

        Args:
            yearly_data: List of dicts with contact_identifier, count_year1, count_year2
            year1: First year
            year2: Second year
            n: Number of contacts to show

        Returns:
            Plotly Figure
        """
        # Resolve contact names
        contacts = []
        for item in yearly_data:
            name = format_contact_display(item['contact_identifier'])
            # Truncate long names
            if len(name) > 15:
                name = name[:12] + '...'
            contacts.append({
                'name': name,
                'count_year1': item['count_year1'],
                'count_year2': item['count_year2']
            })

        # Calculate rankings for each year
        by_year1 = sorted([c for c in contacts if c['count_year1'] > 0], key=lambda x: -x['count_year1'])
        by_year2 = sorted([c for c in contacts if c['count_year2'] > 0], key=lambda x: -x['count_year2'])

        rank_year1 = {c['name']: i + 1 for i, c in enumerate(by_year1[:20])}
        rank_year2 = {c['name']: i + 1 for i, c in enumerate(by_year2[:n])}

        # Get top contacts from year2
        top_contacts = [c['name'] for c in by_year2[:n]]

        # Build chart data
        chart_data = []
        for name in top_contacts:
            r1 = rank_year1.get(name, 20)  # Default to 20 if not in top 20
            r2 = rank_year2.get(name, 20)
            change = r1 - r2  # Positive = gained places
            chart_data.append({
                'name': name,
                'rank_year1': r1,
                'rank_year2': r2,
                'change': change
            })

        # Create figure with dark theme like F1 graphics
        fig = go.Figure()

        # Draw lines for each contact
        for d in chart_data:
            # Color based on position change
            if d['change'] > 0:
                color = '#00D000'  # Green - gained
            elif d['change'] < 0:
                color = '#FF4444'  # Red - lost
            else:
                color = '#888888'  # Gray - same

            change_str = f"+{d['change']}" if d['change'] > 0 else str(d['change'])

            fig.add_trace(go.Scatter(
                x=[str(year1), str(year2)],
                y=[d['rank_year1'], d['rank_year2']],
                mode='lines+markers+text',
                line=dict(color=color, width=3),
                marker=dict(size=12, color=color),
                text=[d['name'], f"{d['name']} ({change_str})"],
                textposition=['middle left', 'middle right'],
                textfont=dict(size=10, color=color),
                hovertemplate=(
                    f"<b>{d['name']}</b><br>"
                    f"{year1}: P{d['rank_year1']}<br>"
                    f"{year2}: P{d['rank_year2']}<br>"
                    f"Change: {change_str}<extra></extra>"
                ),
                showlegend=False
            ))

        fig.update_layout(
            title=dict(
                text=f"Contact Rankings: {year1} vs {year2}<br><sub>Position changes in your most messaged contacts (F1 style)</sub>",
                font=dict(size=20, color='white'),
                x=0.5,
                xanchor='center'
            ),
            xaxis=dict(
                tickfont=dict(size=14, color='white'),
                tickvals=[str(year1), str(year2)],
                range=[-0.5, 1.5],
                showgrid=False
            ),
            yaxis=dict(
                title=dict(text='Position', font=dict(color='white')),
                autorange='reversed',  # P1 at top
                tickmode='linear',
                tick0=1,
                dtick=1,
                range=[0.5, n + 1],
                showgrid=True,
                gridcolor='rgba(128,128,128,0.3)',
                tickfont=dict(color='white')
            ),
            plot_bgcolor='#1a1a2e',
            paper_bgcolor='#1a1a2e',
            font=dict(color='white'),
            height=700,
            width=1000,
            margin=dict(l=180, r=220, t=100, b=60)
        )

        return fig

    @staticmethod
    def create_half_year_rankings(
        half_year_data: List[Dict],
        year: int,
        n: int = 15
    ) -> go.Figure:
        """
        Create F1-style bump chart showing contact ranking changes H1 vs H2.

        Args:
            half_year_data: List of dicts with contact_identifier, count_h1, count_h2
            year: The year being analyzed
            n: Number of contacts to show

        Returns:
            Plotly Figure
        """
        label1 = f"H1 {year}"
        label2 = f"H2 {year}"

        # Resolve contact names
        contacts = []
        for item in half_year_data:
            name = format_contact_display(item['contact_identifier'])
            # Truncate long names
            if len(name) > 15:
                name = name[:12] + '...'
            contacts.append({
                'name': name,
                'count_h1': item['count_h1'],
                'count_h2': item['count_h2']
            })

        # Calculate rankings for each half
        by_h1 = sorted([c for c in contacts if c['count_h1'] > 0], key=lambda x: -x['count_h1'])
        by_h2 = sorted([c for c in contacts if c['count_h2'] > 0], key=lambda x: -x['count_h2'])

        rank_h1 = {c['name']: i + 1 for i, c in enumerate(by_h1[:20])}
        rank_h2 = {c['name']: i + 1 for i, c in enumerate(by_h2[:n])}

        # Get top contacts from H2
        top_contacts = [c['name'] for c in by_h2[:n]]

        # Build chart data
        chart_data = []
        for name in top_contacts:
            r1 = rank_h1.get(name, 20)  # Default to 20 if not in top 20
            r2 = rank_h2.get(name, 20)
            change = r1 - r2  # Positive = gained places
            chart_data.append({
                'name': name,
                'rank_h1': r1,
                'rank_h2': r2,
                'change': change
            })

        # Create figure with dark theme like F1 graphics
        fig = go.Figure()

        # Draw lines for each contact
        for d in chart_data:
            # Color based on position change
            if d['change'] > 0:
                color = '#00D000'  # Green - gained
            elif d['change'] < 0:
                color = '#FF4444'  # Red - lost
            else:
                color = '#888888'  # Gray - same

            change_str = f"+{d['change']}" if d['change'] > 0 else str(d['change'])

            fig.add_trace(go.Scatter(
                x=[label1, label2],
                y=[d['rank_h1'], d['rank_h2']],
                mode='lines+markers+text',
                line=dict(color=color, width=3),
                marker=dict(size=12, color=color),
                text=[d['name'], f"{d['name']} ({change_str})"],
                textposition=['middle left', 'middle right'],
                textfont=dict(size=10, color=color),
                hovertemplate=(
                    f"<b>{d['name']}</b><br>"
                    f"{label1}: P{d['rank_h1']}<br>"
                    f"{label2}: P{d['rank_h2']}<br>"
                    f"Change: {change_str}<extra></extra>"
                ),
                showlegend=False
            ))

        fig.update_layout(
            title=dict(
                text=f"Contact Rankings: {label1} vs {label2}<br><sub>Position changes in your most messaged contacts (F1 style)</sub>",
                font=dict(size=20, color='white'),
                x=0.5,
                xanchor='center'
            ),
            xaxis=dict(
                tickfont=dict(size=14, color='white'),
                tickvals=[label1, label2],
                range=[-0.5, 1.5],
                showgrid=False
            ),
            yaxis=dict(
                title=dict(text='Position', font=dict(color='white')),
                autorange='reversed',  # P1 at top
                tickmode='linear',
                tick0=1,
                dtick=1,
                range=[0.5, n + 1],
                showgrid=True,
                gridcolor='rgba(128,128,128,0.3)',
                tickfont=dict(color='white')
            ),
            plot_bgcolor='#1a1a2e',
            paper_bgcolor='#1a1a2e',
            font=dict(color='white'),
            height=700,
            width=1000,
            margin=dict(l=180, r=220, t=100, b=60)
        )

        return fig
