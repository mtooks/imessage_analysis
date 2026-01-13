"""Main entry point for iMessage analysis."""
import sys
from datetime import datetime

from config import Config
from src.database import MessageDatabase
from src.utils.date_utils import get_year_bounds
from src.analyzers.message_analyzer import MessageAnalyzer
from src.analyzers.reply_analyzer import ReplyAnalyzer
from src.analyzers.pattern_analyzer import PatternAnalyzer
from src.analyzers.conversation_analyzer import ConversationAnalyzer
from src.analyzers.engagement_analyzer import EngagementAnalyzer
from src.visualizations.overview_viz import OverviewVisualizations
from src.visualizations.temporal_viz import TemporalVisualizations
from src.visualizations.conversation_viz import ConversationVisualizations
from src.visualizations.dashboard import DashboardBuilder


def main():
    """Run the iMessage analysis pipeline."""
    print("=" * 70)
    print(" " * 20 + "iMessage Analysis Dashboard")
    print("=" * 70)
    print()

    # ========================================================================
    # CONFIGURATION
    # ========================================================================
    ANALYSIS_YEAR = 2025
    min_date, max_date = get_year_bounds(ANALYSIS_YEAR)
    print(f"📅 Analysis Period: {ANALYSIS_YEAR} ({min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')})")
    print(f"📊 Minimum messages per chat: {Config.MIN_MESSAGES_PER_CHAT}")
    print()

    # ========================================================================
    # DATABASE CONNECTION
    # ========================================================================
    try:
        print(f"🔌 Connecting to database: {Config.DB_PATH}")
        db = MessageDatabase(Config.DB_PATH)
        print("✅ Database connected successfully")
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print("\nMake sure you're running this on a Mac with iMessage enabled.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        sys.exit(1)

    print()

    # ========================================================================
    # LOAD CONVERSATIONS
    # ========================================================================
    print("🔍 Loading 1-on-1 conversations...")
    if Config.RESOLVE_CONTACT_NAMES:
        print("   (Resolving contact names from your Contacts app...)")
    chats = db.get_one_on_one_chats(min_date, Config.MIN_MESSAGES_PER_CHAT)
    print(f"✅ Found {len(chats)} conversations")

    if not chats:
        print("\n⚠️  No conversations found matching criteria.")
        print("Try reducing MIN_MESSAGES_PER_CHAT in config.py")
        db.close()
        return

    print()

    # ========================================================================
    # RUN ANALYZERS
    # ========================================================================
    print("📈 Running analysis...")
    print()

    # Message analysis
    print("  [1/4] Analyzing message volume...")
    msg_analyzer = MessageAnalyzer(db, chats, min_date)
    conversation_df = msg_analyzer.analyze_all_conversations()
    overall_stats = msg_analyzer.get_overall_stats()
    service_breakdown = msg_analyzer.get_message_distribution_by_service()
    print(f"  ✅ Analyzed {overall_stats.total_messages:,} messages")

    # Reply time analysis
    print("  [2/4] Calculating reply times...")
    reply_analyzer = ReplyAnalyzer(db, chats, min_date)
    reply_df = reply_analyzer.analyze_all_conversations()
    reply_stats = reply_analyzer.get_overall_reply_stats()
    fastest_df, slowest_df = reply_analyzer.get_fastest_slowest_conversations(n=5)
    print(f"  ✅ Analyzed {reply_stats['user']['total_replies']:,} reply times")

    # Pattern analysis
    print("  [3/4] Detecting temporal patterns...")
    pattern_analyzer = PatternAnalyzer(db, chats, min_date)
    hourly_patterns = pattern_analyzer.analyze_hourly_patterns()
    daily_patterns = pattern_analyzer.analyze_daily_patterns()
    time_categories = pattern_analyzer.analyze_time_of_day_categories()
    heatmap_data = pattern_analyzer.analyze_heatmap_data()
    timeline = pattern_analyzer.get_messaging_timeline()
    print("  ✅ Temporal patterns analyzed")

    # Conversation dynamics
    print("  [4/5] Analyzing conversation dynamics...")
    conv_analyzer = ConversationAnalyzer(db, chats, min_date)
    conv_df = conv_analyzer.analyze_all_conversations()
    length_data = conv_analyzer.get_message_length_comparison()
    emoji_df = conv_analyzer.get_emoji_usage_by_contact(n=10)
    print("  ✅ Conversation dynamics analyzed")

    # Engagement analysis (fun stats)
    print("  [5/5] Analyzing engagement patterns...")
    engagement_analyzer = EngagementAnalyzer(db, chats, min_date, max_date)
    engagement_stats = engagement_analyzer.get_all_engagement_stats()
    print("  ✅ Engagement patterns analyzed")

    print()

    # ========================================================================
    # PRINT KEY INSIGHTS
    # ========================================================================
    print("=" * 70)
    print(" " * 25 + "KEY INSIGHTS")
    print("=" * 70)
    print()

    print(f"📱 Total Messages: {overall_stats.total_messages:,}")
    print(f"   • Sent: {overall_stats.total_sent:,}")
    print(f"   • Received: {overall_stats.total_received:,}")
    print()

    print(f"💬 Conversations: {overall_stats.total_conversations}")
    print(f"   • Average per conversation: {overall_stats.avg_messages_per_conversation:.1f} messages")
    print(f"   • Average per day: {overall_stats.avg_messages_per_day:.1f} messages")
    print()

    print(f"👤 Most Talked To: {overall_stats.most_talked_to_contact}")
    print(f"   • Total messages: {overall_stats.most_talked_to_count:,}")
    print()

    user_median_min = reply_stats['user']['median_minutes']
    print(f"⏱️  Your Reply Time:")
    print(f"   • Median: {user_median_min:.1f} minutes")
    print(f"   • 25th percentile: {reply_stats['user']['p25_minutes']:.1f} minutes")
    print(f"   • 75th percentile: {reply_stats['user']['p75_minutes']:.1f} minutes")

    if user_median_min < 5:
        print(f"   • 🚀 You're FAST! Typically reply in under 5 minutes")
    elif user_median_min < 30:
        print(f"   • ⚡ Pretty quick! Usually reply within half an hour")
    elif user_median_min < 120:
        print(f"   • 🐌 Taking your time... usually reply within 2 hours")
    else:
        print(f"   • 🦥 Slow and steady! Often takes a while to reply")

    print()

    peak_hours = pattern_analyzer.get_peak_hours(n=3)
    print(f"🕐 Most Active Hours:")
    for hour_data in peak_hours:
        hour = hour_data['hour']
        print(f"   • {hour:02d}:00 - {hour+1:02d}:00")

    print()

    # ========================================================================
    # FUN ENGAGEMENT STATS
    # ========================================================================
    print("=" * 70)
    print(" " * 22 + "FUN ENGAGEMENT STATS")
    print("=" * 70)
    print()

    # Conversation initiator
    init_stats = engagement_stats['initiator_stats']
    print(f"🏃 Conversation Initiator:")
    print(f"   • You start {init_stats['user_initiation_pct']:.1f}% of conversations")
    print(f"   • (A conversation is 'new' after {init_stats['gap_hours']} hours of silence)")
    if init_stats['contacts_you_chase']:
        top_chase = init_stats['contacts_you_chase'][0]
        print(f"   • You chase: {top_chase['contact_name']} ({top_chase['user_initiation_pct']:.0f}% initiated by you)")
    if init_stats['contacts_who_chase_you']:
        top_chased = init_stats['contacts_who_chase_you'][0]
        print(f"   • Chases you: {top_chased['contact_name']} ({100 - top_chased['user_initiation_pct']:.0f}% initiated by them)")
    print()

    # Dry spell
    dry_spell = engagement_stats['dry_spells']['longest_overall']
    if dry_spell:
        print(f"🏜️  Longest Dry Spell:")
        print(f"   • {dry_spell['contact_name']}: {dry_spell['gap_days']:.1f} days of silence")
        print(f"   • From {dry_spell['gap_start'].strftime('%b %d')} to {dry_spell['gap_end'].strftime('%b %d')}")
    print()

    # Late night friends
    late_night = engagement_stats['late_night_friends']
    print(f"🌙 Late Night Friends ({late_night['late_night_hours']}):")
    if late_night['highest_count_friend']:
        lnf = late_night['highest_count_friend']
        print(f"   • Most messages: {lnf['contact_name']} ({lnf['late_night_count']} late night texts)")
    if late_night['highest_pct_friend']:
        lnp = late_night['highest_pct_friend']
        print(f"   • Highest %: {lnp['contact_name']} ({lnp['late_night_pct']:.1f}% of your convos are late night)")
    print()

    # Conversation marathon
    marathon = engagement_stats['conversation_marathon']
    if marathon['contact_name']:
        print(f"🏆 Longest Conversation Day:")
        print(f"   • {marathon['contact_name']} on {marathon['date']}")
        print(f"   • {marathon['message_count']} messages ({marathon['sent']} sent, {marathon['received']} received)")
        if marathon['duration_hours'] > 0:
            print(f"   • {marathon['first_message_time']} to {marathon['last_message_time']} ({marathon['duration_hours']:.1f} hours)")
    print()

    # Longest messages
    longest_msgs = engagement_stats['longest_messages']
    print(f"📜 Longest Messages:")
    if longest_msgs['longest_sent']:
        ls = longest_msgs['longest_sent']
        print(f"   • Sent: {ls['length']:,} characters to {ls['contact_name']}")
        print(f"     \"{ls['preview']}\"")
    if longest_msgs['longest_received']:
        lr = longest_msgs['longest_received']
        print(f"   • Received: {lr['length']:,} characters from {lr['contact_name']}")
        print(f"     \"{lr['preview']}\"")
    print()

    # Most profane contact
    profanity = engagement_stats['profanity']
    print(f"🤬 Most Profane Contact:")
    if profanity['most_profane']:
        mp = profanity['most_profane']
        print(f"   • {mp['contact_name']}: {mp['profanity_count']} swear words")
        print(f"   • Rate: {mp['profanity_rate']:.2f} per message")
    else:
        print(f"   • No profanity detected (or everyone's being polite!)")
    print()

    # Disliked messages
    disliked = engagement_stats['disliked_messages']
    if disliked['total_dislikes_received'] > 0 or disliked['total_dislikes_sent'] > 0:
        print(f"👎 Disliked Messages:")
        print(f"   • Your messages disliked: {disliked['total_dislikes_received']}")
        print(f"   • Messages you disliked: {disliked['total_dislikes_sent']}")
        if disliked['longest_disliked_sent']:
            ld = disliked['longest_disliked_sent']
            print(f"   • Longest disliked message you sent ({ld['original_length']} chars):")
            print(f"     \"{ld['preview']}\"")
        print()

    # ========================================================================
    # GENERATE VISUALIZATIONS
    # ========================================================================
    print("=" * 70)
    print(" " * 22 + "GENERATING DASHBOARD")
    print("=" * 70)
    print()

    dashboard = DashboardBuilder(
        title=f"iMessage Analysis: {ANALYSIS_YEAR}"
    )

    # Overview section
    print("📊 Creating overview visualizations...")
    stats_html = OverviewVisualizations.create_stats_cards_html(overall_stats)
    top_contacts_chart = OverviewVisualizations.create_top_contacts_chart(conversation_df, n=10)
    message_dist_chart = OverviewVisualizations.create_message_distribution_pie(conversation_df, n=10)
    service_chart = OverviewVisualizations.create_service_breakdown_pie(service_breakdown)

    # Half-year rankings (F1 style) - H1 vs H2 2025
    half_year_data = db.get_half_year_contact_rankings(ANALYSIS_YEAR)
    half_year_rankings_chart = OverviewVisualizations.create_half_year_rankings(
        half_year_data, ANALYSIS_YEAR, n=15
    )

    dashboard.add_section(
        title="Overview",
        charts=[top_contacts_chart, message_dist_chart, service_chart, half_year_rankings_chart],
        html_content=stats_html
    )

    # Temporal patterns section
    print("📅 Creating temporal pattern visualizations...")
    timeline_chart = TemporalVisualizations.create_timeline_chart(timeline)
    heatmap_chart = TemporalVisualizations.create_hourly_heatmap(heatmap_data)
    day_chart = TemporalVisualizations.create_day_of_week_chart(daily_patterns)
    time_pie = TemporalVisualizations.create_time_of_day_pie(time_categories)

    dashboard.add_section(
        title="Messaging Patterns",
        description="When do you text the most? Discover your messaging habits over time.",
        charts=[timeline_chart, heatmap_chart, day_chart, time_pie]
    )

    # Reply time analysis section
    print("⏱️  Creating reply time visualizations...")

    # Collect all reply times for histogram
    all_user_reply_times = []
    all_contact_reply_times = []
    for _, row in reply_df.iterrows():
        all_user_reply_times.extend(row['user_reply_times'])
        all_contact_reply_times.extend(row['contact_reply_times'])

    reply_dist_chart = ConversationVisualizations.create_reply_distribution_histogram(
        all_user_reply_times,
        all_contact_reply_times
    )

    comparison_data = reply_analyzer.get_reply_comparison_data(n=10)
    reply_comparison_chart = ConversationVisualizations.create_reply_comparison_boxplot(comparison_data, n=10)

    fastest_slowest_chart = ConversationVisualizations.create_fastest_slowest_chart(fastest_df, slowest_df)

    reply_scatter = ConversationVisualizations.create_reply_speed_scatter(reply_df)

    dashboard.add_section(
        title="Reply Time Analysis",
        description="How fast do you reply? Are you consistently quick or slow, or does it vary?",
        charts=[reply_dist_chart, reply_comparison_chart, fastest_slowest_chart, reply_scatter]
    )

    # Conversation dynamics section
    print("💬 Creating conversation dynamics visualizations...")

    # Words ratio chart (replaces old balance scatter)
    words_ratio_data = conv_analyzer.get_words_ratio_data(n=10)
    words_ratio_chart = ConversationVisualizations.create_words_ratio_chart(words_ratio_data)

    length_violin = ConversationVisualizations.create_length_violin(length_data)

    if not emoji_df.empty:
        emoji_chart = ConversationVisualizations.create_emoji_chart(emoji_df)
    else:
        emoji_chart = None

    # Create initiator charts
    initiator_chart = ConversationVisualizations.create_initiator_charts(
        engagement_stats['initiator_stats'], n=10
    )

    dynamics_charts = [c for c in [words_ratio_chart, length_violin, emoji_chart, initiator_chart] if c is not None]

    dashboard.add_section(
        title="Conversation Dynamics",
        description="Who sends more words? Who writes longer texts? Who starts conversations?",
        charts=dynamics_charts
    )

    # Build and save dashboard
    output_path = Config.OUTPUT_DIR / "imessage_dashboard.html"
    print()
    print(f"💾 Saving dashboard to: {output_path}")
    dashboard.build(str(output_path))

    print()
    print("=" * 70)
    print("✅ ANALYSIS COMPLETE!")
    print("=" * 70)
    print()
    print(f"📂 Dashboard saved to: {output_path.absolute()}")
    print()
    print("Open the HTML file in your browser to explore your iMessage data!")
    print()

    # Close database
    db.close()


if __name__ == "__main__":
    main()
