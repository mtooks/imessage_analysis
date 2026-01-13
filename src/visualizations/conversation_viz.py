"""Visualizations for conversation dynamics and reply times."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, Any, List

from src.visualizations.base_viz import BaseVisualization


class ConversationVisualizations(BaseVisualization):
    """Create conversation dynamics and reply time visualizations."""

    @staticmethod
    def create_reply_distribution_histogram(
        user_reply_times: List[float],
        contact_reply_times: List[float]
    ) -> go.Figure:
        """
        Create histogram showing reply time distribution.

        Args:
            user_reply_times: List of user reply times in seconds
            contact_reply_times: List of contact reply times in seconds

        Returns:
            Plotly Figure
        """
        fig = BaseVisualization.create_figure(
            title="Reply Time Distribution",
            subtitle="How long does it take to reply? (showing both fast and slow patterns)",
            height=500
        )

        # Convert to minutes for better readability
        user_minutes = [t / 60 for t in user_reply_times if t < 86400]  # Cap at 24 hours for viz
        contact_minutes = [t / 60 for t in contact_reply_times if t < 86400]

        # Add user histogram
        fig.add_trace(go.Histogram(
            x=user_minutes,
            name='Your Reply Times',
            marker_color=BaseVisualization.COLOR_SENT,
            opacity=0.7,
            nbinsx=50,
            hovertemplate='Reply time: %{x:.1f} min<br>Count: %{y}<extra></extra>'
        ))

        # Add contact histogram
        fig.add_trace(go.Histogram(
            x=contact_minutes,
            name='Contact Reply Times',
            marker_color=BaseVisualization.COLOR_RECEIVED,
            opacity=0.7,
            nbinsx=50,
            hovertemplate='Reply time: %{x:.1f} min<br>Count: %{y}<extra></extra>'
        ))

        # Add median lines
        if user_minutes:
            user_median = np.median(user_minutes)
            fig.add_vline(
                x=user_median,
                line_dash='dash',
                line_color=BaseVisualization.COLOR_SENT,
                annotation_text=f'Your median: {user_median:.1f} min',
                annotation_position='top'
            )

        if contact_minutes:
            contact_median = np.median(contact_minutes)
            fig.add_vline(
                x=contact_median,
                line_dash='dash',
                line_color=BaseVisualization.COLOR_RECEIVED,
                annotation_text=f'Contact median: {contact_median:.1f} min',
                annotation_position='bottom'
            )

        fig.update_layout(
            barmode='overlay',
            xaxis_title='Reply Time (minutes)',
            yaxis_title='Number of Replies',
            xaxis=dict(type='log'),  # Log scale to show both fast and slow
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
    def create_reply_comparison_boxplot(comparison_df: pd.DataFrame, n: int = 10) -> go.Figure:
        """
        Create box plot comparing user vs contact reply times.

        Args:
            comparison_df: DataFrame with reply time data
            n: Number of conversations to show

        Returns:
            Plotly Figure
        """
        fig = BaseVisualization.create_figure(
            title=f"Reply Speed Comparison - Top {n} Conversations",
            subtitle="Median reply times with quartile ranges",
            height=600,
            width=1000
        )

        # Take top n
        plot_df = comparison_df.head(n)

        # Convert to minutes and plain Python lists
        names = plot_df['contact_name'].tolist()
        user_median_min = (plot_df['user_median_reply'] / 60).tolist()
        contact_median_min = (plot_df['contact_median_reply'] / 60).tolist()

        fig.add_trace(go.Bar(
            name='Your Reply Time',
            x=names,
            y=user_median_min,
            marker_color=BaseVisualization.COLOR_SENT,
            hovertemplate='<b>%{x}</b><br>Your median: %{y:.1f} min<extra></extra>'
        ))

        fig.add_trace(go.Bar(
            name='Contact Reply Time',
            x=names,
            y=contact_median_min,
            marker_color=BaseVisualization.COLOR_RECEIVED,
            hovertemplate='<b>%{x}</b><br>Contact median: %{y:.1f} min<extra></extra>'
        ))

        fig.update_layout(
            barmode='group',
            xaxis_title='Contact',
            yaxis_title='Median Reply Time (minutes)',
            xaxis={'tickangle': -45},
            showlegend=True,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            yaxis=dict(type='log')  # Log scale for better visibility
        )

        return fig

    @staticmethod
    def create_fastest_slowest_chart(
        fastest_df: pd.DataFrame,
        slowest_df: pd.DataFrame
    ) -> go.Figure:
        """
        Create horizontal bar chart showing fastest and slowest conversations.

        Args:
            fastest_df: DataFrame with fastest conversations
            slowest_df: DataFrame with slowest conversations

        Returns:
            Plotly Figure
        """
        fig = BaseVisualization.create_figure(
            title="Fastest vs Slowest Reply Times",
            subtitle="Your median reply times by conversation",
            height=500
        )

        # Combine and format data, convert to plain Python lists
        fastest_names = fastest_df['contact_name'].tolist()
        fastest_minutes = (fastest_df['user_median_reply'] / 60).tolist()
        slowest_names = slowest_df['contact_name'].tolist()
        slowest_minutes = (slowest_df['user_median_reply'] / 60).tolist()

        # Add fastest (green)
        fig.add_trace(go.Bar(
            name='Fastest',
            y=fastest_names,
            x=fastest_minutes,
            orientation='h',
            marker_color='#34C759',
            hovertemplate='<b>%{y}</b><br>Median: %{x:.1f} min<extra></extra>'
        ))

        # Add slowest (orange)
        fig.add_trace(go.Bar(
            name='Slowest',
            y=slowest_names,
            x=slowest_minutes,
            orientation='h',
            marker_color='#FF9500',
            hovertemplate='<b>%{y}</b><br>Median: %{x:.1f} min<extra></extra>'
        ))

        fig.update_layout(
            xaxis_title='Median Reply Time (minutes)',
            yaxis_title='Contact',
            showlegend=True,
            xaxis=dict(type='log'),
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
    def create_reply_speed_scatter(reply_df: pd.DataFrame) -> go.Figure:
        """
        Create scatter plot comparing user vs contact reply speeds.

        Args:
            reply_df: DataFrame with reply time data

        Returns:
            Plotly Figure
        """
        # Filter valid data
        plot_df = reply_df[
            (reply_df['user_median_reply'].notna()) &
            (reply_df['contact_median_reply'].notna())
        ].copy()

        # Convert to minutes
        plot_df['user_min'] = plot_df['user_median_reply'] / 60
        plot_df['contact_min'] = plot_df['contact_median_reply'] / 60
        plot_df['total_replies'] = plot_df['user_reply_count'] + plot_df['contact_reply_count']

        # Convert to plain Python lists
        contact_min = plot_df['contact_min'].tolist()
        user_min = plot_df['user_min'].tolist()
        total_replies = (plot_df['total_replies'] / 10).tolist()
        names = plot_df['contact_name'].tolist()

        fig = BaseVisualization.create_figure(
            title="Reply Speed Comparison",
            subtitle="Your median reply time vs contact median reply time",
            height=600,
            width=800
        )

        fig.add_trace(go.Scatter(
            x=contact_min,
            y=user_min,
            mode='markers',
            marker=dict(
                size=total_replies,  # Scale by reply count
                color=BaseVisualization.COLOR_SENT,
                opacity=0.6,
                line=dict(width=1, color='white')
            ),
            text=names,
            hovertemplate='<b>%{text}</b><br>Contact: %{x:.1f} min<br>You: %{y:.1f} min<extra></extra>'
        ))

        # Add diagonal line (y=x) showing equality
        max_val = max(plot_df['user_min'].max(), plot_df['contact_min'].max())
        fig.add_trace(go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode='lines',
            line=dict(color='gray', dash='dash'),
            name='Equal speed',
            hoverinfo='skip'
        ))

        fig.update_layout(
            xaxis_title='Contact Median Reply Time (minutes)',
            yaxis_title='Your Median Reply Time (minutes)',
            xaxis=dict(type='log'),
            yaxis=dict(type='log'),
            showlegend=True
        )

        return fig

    @staticmethod
    def create_balance_scatter(balance_df: pd.DataFrame) -> go.Figure:
        """
        Create scatter plot showing conversation balance.

        Args:
            balance_df: DataFrame with message_ratio and length_ratio

        Returns:
            Plotly Figure
        """
        # Convert to plain Python lists
        message_ratio = balance_df['message_ratio'].tolist()
        length_ratio = balance_df['length_ratio'].tolist()
        sizes = (balance_df['total_messages'] / 20).tolist()
        names = balance_df['contact_name'].tolist()

        fig = BaseVisualization.create_figure(
            title="Conversation Balance",
            subtitle="Message volume vs message length (who sends more × who writes longer)",
            height=600,
            width=800
        )

        fig.add_trace(go.Scatter(
            x=message_ratio,
            y=length_ratio,
            mode='markers',
            marker=dict(
                size=sizes,
                color=BaseVisualization.COLOR_SENT,
                opacity=0.6,
                line=dict(width=1, color='white')
            ),
            text=names,
            hovertemplate='<b>%{text}</b><br>Message ratio: %{x:.2f}<br>Length ratio: %{y:.2f}<extra></extra>'
        ))

        # Add reference lines at 1.0
        fig.add_hline(y=1.0, line_dash='dash', line_color='gray', annotation_text='Equal length')
        fig.add_vline(x=1.0, line_dash='dash', line_color='gray', annotation_text='Equal volume')

        fig.update_layout(
            xaxis_title='Message Ratio (you/contact)',
            yaxis_title='Length Ratio (you/contact)',
            xaxis=dict(type='log'),
            yaxis=dict(type='log')
        )

        return fig

    @staticmethod
    def create_words_ratio_chart(words_ratio_data: Dict[str, Any]) -> go.Figure:
        """
        Create dual bar chart showing words received/sent ratio.

        Shows top 10 contacts where they send you more words (highest ratio)
        and top 10 contacts where you send them more words (lowest ratio).

        Args:
            words_ratio_data: Dict with 'highest' and 'lowest' DataFrames

        Returns:
            Plotly Figure
        """
        from plotly.subplots import make_subplots

        highest_df = words_ratio_data['highest']
        lowest_df = words_ratio_data['lowest']

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                '📥 They Send More Words To You',
                '📤 You Send More Words To Them'
            ),
            horizontal_spacing=0.15
        )

        # Left chart - highest ratio (they send more to you)
        if not highest_df.empty:
            names_left = [n[:15] for n in highest_df['contact_name'].tolist()]
            ratios_left = highest_df['words_ratio'].tolist()
            words_recv = highest_df['total_words_received'].tolist()
            words_sent = highest_df['total_words_sent'].tolist()

            fig.add_trace(
                go.Bar(
                    x=ratios_left,
                    y=names_left,
                    orientation='h',
                    marker_color='#4ECDC4',
                    customdata=list(zip(words_recv, words_sent)),
                    hovertemplate='<b>%{y}</b><br>Ratio: %{x:.2f}x<br>Words from them: %{customdata[0]:,}<br>Words from you: %{customdata[1]:,}<extra></extra>',
                    showlegend=False
                ),
                row=1, col=1
            )

        # Right chart - lowest ratio (you send more to them)
        if not lowest_df.empty:
            names_right = [n[:15] for n in lowest_df['contact_name'].tolist()]
            # Invert ratio to show "how many more words you send"
            ratios_right = [1/r if r > 0 else 0 for r in lowest_df['words_ratio'].tolist()]
            words_recv = lowest_df['total_words_received'].tolist()
            words_sent = lowest_df['total_words_sent'].tolist()

            fig.add_trace(
                go.Bar(
                    x=ratios_right,
                    y=names_right,
                    orientation='h',
                    marker_color='#FF6B6B',
                    customdata=list(zip(words_recv, words_sent)),
                    hovertemplate='<b>%{y}</b><br>Ratio: %{x:.2f}x more<br>Words from them: %{customdata[0]:,}<br>Words from you: %{customdata[1]:,}<extra></extra>',
                    showlegend=False
                ),
                row=1, col=2
            )

        fig.update_layout(
            title=dict(
                text='Words Balance: Who Writes More?<br><sub>Ratio of words received vs words sent per contact</sub>',
                font=dict(size=18),
                x=0.5,
                xanchor='center'
            ),
            height=500,
            plot_bgcolor='white',
            paper_bgcolor='white',
        )

        # Update axes
        fig.update_xaxes(title_text='Times More Words From Them', row=1, col=1)
        fig.update_xaxes(title_text='Times More Words From You', row=1, col=2)
        fig.update_yaxes(autorange='reversed', row=1, col=1)
        fig.update_yaxes(autorange='reversed', row=1, col=2)

        return fig

    @staticmethod
    def create_length_violin(length_data: Dict[str, List[float]]) -> go.Figure:
        """
        Create violin plot comparing message length distributions.

        Args:
            length_data: Dict with 'user' and 'contact' length lists

        Returns:
            Plotly Figure
        """
        fig = BaseVisualization.create_figure(
            title="Message Length Distribution",
            subtitle="Comparison of message lengths (characters)",
            height=500
        )

        # Cap at reasonable length for visualization
        user_lengths = [min(l, 500) for l in length_data['user']]
        contact_lengths = [min(l, 500) for l in length_data['contact']]

        fig.add_trace(go.Violin(
            y=user_lengths,
            name='Your Messages',
            box_visible=True,
            meanline_visible=True,
            fillcolor=BaseVisualization.COLOR_SENT,
            opacity=0.6,
            line_color=BaseVisualization.COLOR_SENT
        ))

        fig.add_trace(go.Violin(
            y=contact_lengths,
            name='Contact Messages',
            box_visible=True,
            meanline_visible=True,
            fillcolor=BaseVisualization.COLOR_RECEIVED,
            opacity=0.6,
            line_color=BaseVisualization.COLOR_RECEIVED
        ))

        fig.update_layout(
            yaxis_title='Message Length (characters)',
            showlegend=True
        )

        return fig

    @staticmethod
    def create_emoji_chart(emoji_df: pd.DataFrame) -> go.Figure:
        """
        Create bar chart showing emoji usage by contact.

        Args:
            emoji_df: DataFrame with emoji counts

        Returns:
            Plotly Figure
        """
        # Convert to plain Python lists
        names = emoji_df['contact_name'].tolist()
        emoji_sent = emoji_df['emoji_sent'].tolist()
        emoji_received = emoji_df['emoji_received'].tolist()

        fig = BaseVisualization.create_figure(
            title="Emoji Usage by Contact",
            subtitle="Total emojis sent and received",
            height=500
        )

        fig.add_trace(go.Bar(
            name='You Sent',
            x=names,
            y=emoji_sent,
            marker_color=BaseVisualization.COLOR_SENT,
            hovertemplate='<b>%{x}</b><br>You sent: %{y:,}<extra></extra>'
        ))

        fig.add_trace(go.Bar(
            name='Contact Sent',
            x=names,
            y=emoji_received,
            marker_color=BaseVisualization.COLOR_RECEIVED,
            hovertemplate='<b>%{x}</b><br>Contact sent: %{y:,}<extra></extra>'
        ))

        fig.update_layout(
            barmode='group',
            xaxis_title='Contact',
            yaxis_title='Number of Emojis',
            xaxis={'tickangle': -45},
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
    def create_initiator_charts(initiator_stats: Dict[str, Any], n: int = 10) -> go.Figure:
        """
        Create dual bar charts showing who initiates conversations.

        Shows:
        - Top N contacts you chase (you initiate most with them)
        - Top N contacts who chase you (they initiate most with you)

        Args:
            initiator_stats: Dictionary from get_conversation_initiator_stats()
            n: Number of contacts to show

        Returns:
            Plotly Figure with subplots
        """
        from plotly.subplots import make_subplots

        # Get data for both charts
        you_chase = initiator_stats.get('contacts_you_chase', [])[:n]
        chase_you = initiator_stats.get('contacts_who_chase_you', [])[:n]

        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=(
                '🏃 Contacts You Chase',
                '💬 Contacts Who Chase You'
            ),
            horizontal_spacing=0.15
        )

        # Left chart - contacts you chase (you initiate most)
        if you_chase:
            names_left = [c['contact_name'][:15] for c in you_chase]
            pcts_left = [c['user_initiation_pct'] for c in you_chase]

            fig.add_trace(
                go.Bar(
                    x=pcts_left,
                    y=names_left,
                    orientation='h',
                    marker_color='#FF6B6B',
                    hovertemplate='<b>%{y}</b><br>You initiate: %{x:.1f}%<extra></extra>',
                    showlegend=False
                ),
                row=1, col=1
            )

        # Right chart - contacts who chase you (they initiate most)
        if chase_you:
            names_right = [c['contact_name'][:15] for c in chase_you]
            pcts_right = [100 - c['user_initiation_pct'] for c in chase_you]

            fig.add_trace(
                go.Bar(
                    x=pcts_right,
                    y=names_right,
                    orientation='h',
                    marker_color='#4ECDC4',
                    hovertemplate='<b>%{y}</b><br>They initiate: %{x:.1f}%<extra></extra>',
                    showlegend=False
                ),
                row=1, col=2
            )

        fig.update_layout(
            title=dict(
                text='Conversation Initiators<br><sub>Who starts conversations? (% of conversations initiated)</sub>',
                font=dict(size=18),
                x=0.5,
                xanchor='center'
            ),
            height=500,
            plot_bgcolor='white',
            paper_bgcolor='white',
        )

        # Update axes
        fig.update_xaxes(title_text='% You Initiate', range=[50, 100], row=1, col=1)
        fig.update_xaxes(title_text='% They Initiate', range=[50, 100], row=1, col=2)
        fig.update_yaxes(autorange='reversed', row=1, col=1)
        fig.update_yaxes(autorange='reversed', row=1, col=2)

        return fig
