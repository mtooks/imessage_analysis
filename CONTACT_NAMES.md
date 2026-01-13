# Contact Name Resolution Guide

By default, the iMessage analysis shows formatted phone numbers like **(201) 509-0888** instead of contact names. This is fast and works for everyone.

## How to Show Contact Names

If you want to see actual names like **"John Doe"** instead of phone numbers:

### Step 1: Edit config.py

Open `config.py` and change:

```python
RESOLVE_CONTACT_NAMES = False
```

to:

```python
RESOLVE_CONTACT_NAMES = True
```

### Step 2: Run the analysis

```bash
/Users/mtooks/Projects/.venv/bin/python main.py
```

The first run will take longer (30-60 seconds) as it queries your Contacts app using AppleScript. Contact names are cached, so subsequent runs will be faster.

## How It Works

The contact resolver uses AppleScript to query your macOS Contacts app:

1. For each phone number in your iMessage database
2. It searches your Contacts app for a matching number
3. If found, it caches the name
4. If not found, it falls back to the formatted phone number

## Performance

- **Without contact resolution (default)**: ~1-2 seconds to load conversations
- **With contact resolution (enabled)**: ~30-60 seconds depending on:
  - Number of conversations to analyze
  - Size of your Contacts database
  - Whether results are cached from a previous run

## Caching

Contact names are cached in memory during each run. The cache is cleared when you restart the script. This means:

- **First run**: Slow (queries Contacts for each number)
- **Same run**: Fast (uses cached names)
- **Next run**: Slow again (cache cleared)

## Troubleshooting

### Contact names not appearing

1. **Check Contacts app**: Make sure the contact exists with that phone number
2. **Check number format**: Contacts app might store numbers differently (+1 prefix, dashes, etc.)
3. **Check permissions**: The script needs permission to access Contacts (macOS will prompt)

### Taking too long

If contact resolution is taking more than 2 minutes:

1. Check how many contacts you have (Contacts app → Preferences)
2. Consider disabling it: `RESOLVE_CONTACT_NAMES = False`
3. The formatted phone numbers are still readable!

### AppleScript errors

If you see AppleScript errors:

1. Make sure Contacts app is installed and can open
2. Grant permission when macOS prompts
3. Try running: `osascript -e 'tell application "Contacts" to get name of person 1'`

## Example Output

**Without contact resolution (fast, default):**
```
👤 Most Talked To: (201) 509-0888
   • Total messages: 225
```

**With contact resolution (slower, opt-in):**
```
👤 Most Talked To: John Doe
   • Total messages: 225
```

## Alternative: Manual Contact List

If AppleScript doesn't work for you, you can create a manual contact mapping in `config.py`:

```python
# Manual contact name mapping
CONTACT_NAMES = {
    '+12015090888': 'John Doe',
    '+15551234567': 'Jane Smith',
    # Add more mappings here
}
```

Then use this mapping in the contact resolver. (This would require modifying `src/utils/contact_utils.py` - let us know if you need help!)
