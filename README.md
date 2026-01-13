# iMessage Analysis Dashboard

An interactive data analysis tool that explores your iMessage conversations with beautiful Plotly visualizations.

## Features

### Core Analysis
- **Message Volume**: Track total messages sent/received across all conversations
- **Reply Time Analysis**: Discover how fast you reply (median, percentiles, distribution)
- **Conversation Balance**: See who sends more messages and who writes longer texts
- **Temporal Patterns**: Identify your messaging habits by hour, day of week, and time of day
- **Emoji Usage**: Track emoji usage patterns across conversations

### Visualizations
- **Interactive Charts**: All charts are interactive - zoom, pan, hover for details
- **Reply Time Distribution**: Histogram showing if you reply fast or slow
- **Activity Heatmap**: Hour × Day of week message activity
- **Timeline**: Daily message volume with 7-day moving average
- **Conversation Comparison**: Compare reply speeds across your top conversations
- **Balance Scatter**: Who sends more vs who writes longer

## Quick Start

### Requirements
- macOS with iMessage enabled
- Python 3.9+
- Access to `~/Library/Messages/chat.db`

### Installation

1. Install dependencies:
```bash
# If using uv (recommended)
uv pip install -r requirements.txt

# Or with pip in a virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Run the analysis:
```bash
# If using uv
/path/to/.venv/bin/python main.py

# Or with activated venv
python main.py
```

3. Open the generated dashboard:
```bash
open output/imessage_dashboard.html
```

## Configuration

Edit `config.py` to customize:

```python
# Minimum messages required per chat
MIN_MESSAGES_PER_CHAT = 10

# Analysis time window (days)
ANALYSIS_DAYS = 365

# Number of top contacts to show
TOP_N_CONTACTS = 10

# Contact name resolution (slower but shows actual names)
RESOLVE_CONTACT_NAMES = False  # Set to True to lookup names from Contacts
```

### Contact Name Resolution

By default, contacts are displayed as formatted phone numbers like "(201) 509-0888" for speed.

To show actual contact names like "John Doe", enable contact resolution in `config.py`:

```python
RESOLVE_CONTACT_NAMES = True
```

**Note:** This uses AppleScript to query your Contacts app, which can take 30-60 seconds for large contact lists. Names are cached to avoid repeated lookups.

## What Gets Analyzed

### Included
✅ 1-on-1 conversations (iMessage and SMS)
✅ Messages from the last year
✅ Conversations where you've sent at least one message

### Excluded
❌ Group chats
❌ One-sided conversations (automated texts, notifications)
❌ Conversations with fewer than 10 messages (configurable)

## Output

The tool generates a single HTML file: `output/imessage_dashboard.html`

**Dashboard sections:**
1. **Overview** - Stats cards, top contacts, message distribution
2. **Messaging Patterns** - Timeline, heatmap, day of week analysis
3. **Reply Time Analysis** - Distribution, comparisons, fastest/slowest conversations
4. **Conversation Dynamics** - Balance, message length, emoji usage

## Key Insights

The console output shows:
- Total messages sent and received
- Your most talked-to contact
- Your median reply time
- Whether you're a fast or slow responder
- Your most active hours

## Privacy

🔒 **All data stays local**
- No data is sent to external servers
- Analysis runs entirely on your machine
- The iMessage database is read-only
- Generated HTML is self-contained

## Project Structure

```
imessage_analysis/
├── main.py                  # Main entry point
├── config.py                # Configuration settings
├── requirements.txt         # Python dependencies
├── src/
│   ├── database.py          # iMessage database access
│   ├── models.py            # Data models
│   ├── analyzers/           # Analysis modules
│   │   ├── message_analyzer.py
│   │   ├── reply_analyzer.py
│   │   ├── pattern_analyzer.py
│   │   └── conversation_analyzer.py
│   ├── visualizations/      # Plotly charts
│   │   ├── base_viz.py
│   │   ├── overview_viz.py
│   │   ├── temporal_viz.py
│   │   ├── conversation_viz.py
│   │   └── dashboard.py
│   └── utils/               # Utility functions
│       ├── date_utils.py    # Timestamp conversion
│       └── text_utils.py    # Text processing
└── output/                  # Generated dashboards
    └── imessage_dashboard.html
```

## Troubleshooting

### "No conversations found"
- Reduce `MIN_MESSAGES_PER_CHAT` in `config.py`
- Check that iMessage is enabled and has message history
- Verify database path: `~/Library/Messages/chat.db`

### "Database not found"
- Ensure you're on macOS with iMessage
- Messages app should have been opened at least once
- Check Full Disk Access permissions for Terminal

### Import errors
- Make sure all dependencies are installed
- Use a virtual environment to avoid conflicts
- Try: `uv pip install -r requirements.txt`

## Advanced Usage

### Analyze Different Time Ranges

Edit `config.py`:
```python
ANALYSIS_DAYS = 90  # Last 3 months instead of 1 year
```

### Change Minimum Messages

Edit `config.py`:
```python
MIN_MESSAGES_PER_CHAT = 5  # Include conversations with 5+ messages
```

### Customize Colors

Edit `config.py`:
```python
COLOR_SENT = '#FF0000'      # Red for sent messages
COLOR_RECEIVED = '#0000FF'  # Blue for received messages
```

## Understanding Reply Times

The analysis calculates reply time as the gap between when someone's last message and your next message (or vice versa).

**Metrics:**
- **Median**: Middle value (more robust than average)
- **25th percentile**: 25% of replies are faster than this
- **75th percentile**: 75% of replies are faster than this

**Categories:**
- Instant: < 1 minute
- Quick: 1-5 minutes
- Normal: 5-30 minutes
- Delayed: 30 min - 2 hours
- Late: 2-12 hours
- Very Late: 12+ hours

## Example Insights

From the test run:
```
📱 Total Messages: 1,176
   • Sent: 502
   • Received: 674

👤 Most Talked To: +12015090888
   • Total messages: 225

⏱️  Your Reply Time:
   • Median: 2.5 minutes
   • 25th percentile: 0.2 minutes
   • 75th percentile: 24.0 minutes
   • 🚀 You're FAST! Typically reply in under 5 minutes

🕐 Most Active Hours:
   • 18:00 - 19:00
   • 13:00 - 14:00
   • 19:00 - 20:00
```

## License

MIT - Feel free to use and modify as needed!

## Credits

Built with:
- Python
- Plotly (interactive visualizations)
- Pandas (data analysis)
- SQLite (iMessage database access)
