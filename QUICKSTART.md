# Quick Start Guide

Get NoteSync Agent running in under 10 minutes!

## Step-by-Step Setup

### 1. Install Dependencies (1 min)

```bash
cd notesync-agent
pip install -r requirements.txt
```

### 2. Get OpenAI API Key (2 min)

1. Visit https://platform.openai.com/api-keys
2. Sign in or create account
3. Click "Create new secret key"
4. Copy the key (starts with `sk-`)

### 3. Set Up Slack Bot (3 min)

1. Go to https://api.slack.com/apps
2. Click "Create New App" → "From scratch"
3. Name it "NoteSync" and select your workspace
4. Go to "OAuth & Permissions"
5. Add scopes: `channels:history`, `channels:read`, `users:read`
6. Click "Install to Workspace"
7. Copy the "Bot User OAuth Token" (starts with `xoxb-`)
8. In Slack, type `/invite @NoteSync` in a channel
9. Get channel ID: Right-click channel → View details → Copy ID at bottom

### 4. Set Up Google (3 min)

1. Go to https://console.cloud.google.com/
2. Create a new project
3. Enable "Google Sheets API" and "Google Docs API"
4. Go to "Credentials" → "Create Credentials" → "OAuth client ID"
5. Choose "Desktop app"
6. Download JSON file
7. Rename to `credentials.json` and put in `notesync-agent/` folder
8. Create a new Google Sheet
9. Copy Sheet ID from URL: `docs.google.com/spreadsheets/d/SHEET_ID/edit`

### 5. Configure (1 min)

Create `.env` file:

```bash
cp env.template .env
```

Edit `.env` and fill in:
- `OPENAI_API_KEY` - Your OpenAI key
- `SLACK_BOT_TOKEN` - Your Slack bot token
- `SLACK_CHANNEL_IDS` - Your channel ID(s)
- `GOOGLE_SHEET_ID` - Your sheet ID

### 6. Run! (30 sec)

```bash
python main.py
```

First run will open browser for Google OAuth. Click "Allow" and you're done!

## Test Your Setup

### Test Slack Connection

```bash
python test_setup.py --slack
```

### Test Google Sheets

```bash
python test_setup.py --sheets
```

### Test Full Pipeline

```bash
python test_setup.py --all
```

## What to Expect

1. **First Sync**: Fetches last 24 hours of messages
2. **AI Summary**: Creates summaries with action items
3. **Sheet Update**: Adds rows to your Google Sheet
4. **Continuous**: Checks every 10 minutes for new updates

## Customize

Edit `.env` to change:
- `CHECK_INTERVAL_MINUTES` - How often to sync (default: 10)
- `LOOKBACK_HOURS` - Initial fetch period (default: 24)

## Troubleshooting

**"Configuration errors"** → Check `.env` file exists and has all required values

**"Credentials file not found"** → Make sure `credentials.json` is in the right folder

**"Permission denied for sheet"** → Share the Google Sheet with your account

**"Invalid auth" for Slack** → Double-check bot token and ensure bot is invited to channel

## Next Steps

Once running:
1. Check your Google Sheet for results
2. Add more channels: Update `SLACK_CHANNEL_IDS` in `.env`
3. Add Google Docs: Set `GOOGLE_DOC_IDS` with document IDs
4. Customize AI prompts in `agents/summarizer_agent.py`

## Pro Tips

- Start with 1-2 test channels before adding all your channels
- Test during business hours when there are recent messages
- Check `notesync.log` if anything goes wrong
- The sheet updates automatically - keep it open to watch!

Happy syncing! 🚀

