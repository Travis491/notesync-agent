# NoteSync Agent

A multi-agent AI system that automatically aggregates notes from Slack, Google Docs, and Gmail, then summarizes them with action items and writes to a centralized Google Sheet.

## Features

- **Multi-Source Ingestion**: Fetches updates from Slack channels, Google Docs, and Gmail
- **AI-Powered Summarization**: Uses OpenAI GPT-4 to extract action items, decisions, and key insights
- **Automated Output**: Writes structured data to Google Sheets with proper formatting
- **Parallel Processing**: Fetches from all sources simultaneously for efficiency
- **Graceful Degradation**: Continues working even if one source fails
- **Deduplication**: Tracks timestamps to avoid processing the same content twice
- **🆕 Arize Tracing**: Optional integration to monitor, trace, and debug all OpenAI API calls

## Prerequisites

- Python 3.9 or higher
- OpenAI API account and API key
- Slack workspace (personal) with ability to create apps
- Google Cloud account with API access
- Google Sheet for output

## Installation

1. **Clone or download this project**

```bash
cd notesync-agent
```

2. **Install Python dependencies**

```bash
pip install -r requirements.txt
```

3. **Set up API credentials** (see detailed setup sections below)

## Configuration

### 1. OpenAI API Setup

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Create an account or sign in
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key (starts with `sk-`)

### 2. Slack Bot Setup

1. Go to [Slack API](https://api.slack.com/apps)
2. Click "Create New App" → "From scratch"
3. Give it a name (e.g., "NoteSync Bot") and select your personal workspace
4. Go to "OAuth & Permissions"
5. Add the following Bot Token Scopes:
   - `channels:history` - Read messages from public channels
   - `channels:read` - View basic channel info
   - `users:read` - View user names
6. Click "Install to Workspace" at the top
7. Copy the "Bot User OAuth Token" (starts with `xoxb-`)
8. In Slack, invite the bot to channels you want to monitor:
   ```
   /invite @NoteSync Bot
   ```
9. Get channel IDs:
   - Right-click on a channel → "View channel details"
   - Scroll to bottom, copy the Channel ID

### 3. Google Cloud Setup

This is the most involved setup as it requires OAuth credentials.

#### Step 1: Enable APIs

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable these APIs:
   - Google Sheets API
   - Google Docs API
   - Gmail API (if using email integration)

#### Step 2: Create OAuth Credentials

1. In Google Cloud Console, go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. If prompted, configure the OAuth consent screen:
   - User Type: External
   - App name: NoteSync Agent
   - User support email: Your email
   - Developer contact: Your email
   - Add your email to test users
4. Application type: **Desktop app**
5. Name it "NoteSync Desktop"
6. Click "Create"
7. Download the JSON file
8. Rename it to `credentials.json` and place it in the `notesync-agent/` directory

#### Step 3: Get Google Sheet ID

1. Create a new Google Sheet or open existing one
2. The Sheet ID is in the URL:
   ```
   https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit
   ```
3. Copy the SHEET_ID_HERE part

#### Step 4: Get Google Doc IDs (Optional)

1. Open a Google Doc you want to monitor
2. The Doc ID is in the URL:
   ```
   https://docs.google.com/document/d/DOC_ID_HERE/edit
   ```
3. Copy each Doc ID you want to monitor

### 4. Arize Tracing Setup (Optional but Recommended)

Set up observability and tracing for your OpenAI calls. See **[ARIZE_SETUP.md](ARIZE_SETUP.md)** for complete instructions.

Quick setup:
1. Sign up at [arize.com](https://arize.com)
2. Get your Space ID and API Key from Space Settings → API Keys
3. Add them to your `.env` file (see below)

### 5. Create .env File

Create a `.env` file in the `notesync-agent/` directory:

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key-here

# Arize Configuration (optional - for tracing and observability)
ARIZE_SPACE_ID=your-arize-space-id-here
ARIZE_API_KEY=your-arize-api-key-here
ARIZE_PROJECT_NAME=notesync-agent

# Slack Configuration
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here
SLACK_CHANNEL_IDS=C1234567890,C0987654321

# Google Sheets Configuration
GOOGLE_SHEET_ID=your-google-sheet-id-here

# Google Docs Configuration (optional)
GOOGLE_DOC_IDS=doc-id-1,doc-id-2

# Gmail Configuration (optional)
GMAIL_LABELS=important,action-required
GMAIL_ENABLED=false

# Sync Configuration
CHECK_INTERVAL_MINUTES=10
LOOKBACK_HOURS=24
```

**Configuration Options:**

- `CHECK_INTERVAL_MINUTES`: How often to check for updates (default: 10)
- `LOOKBACK_HOURS`: On first run, how far back to fetch messages (default: 24)
- `SLACK_CHANNEL_IDS`: Comma-separated list of Slack channel IDs
- `GOOGLE_DOC_IDS`: Comma-separated list of Google Doc IDs
- `GMAIL_LABELS`: Comma-separated list of Gmail labels to filter by
- `GMAIL_ENABLED`: Set to `true` to enable Gmail integration
- `ARIZE_SPACE_ID`, `ARIZE_API_KEY`: Optional - enables tracing and monitoring of OpenAI calls
- `ARIZE_PROJECT_NAME`: Name for your project in Arize (default: notesync-agent)

## Running the Agent

### Test Tracing Setup (Optional)

If you configured Arize tracing, test it first:

```bash
python test_arize_tracing.py
```

This will verify your Arize credentials and send a test trace.

### Start the Agent

1. **First run** (will trigger OAuth flow):

```bash
python main.py
```

2. A browser window will open asking you to authorize the app
3. Sign in with your Google account
4. Grant permissions to:
   - Read your documents
   - Read and write to spreadsheets
   - Read your email (if Gmail enabled)
5. The credentials will be saved to `token.json` for future runs

The agent will:
- Fetch messages from configured sources
- Summarize them using AI
- Write results to your Google Sheet
- Send traces to Arize (if configured)
- Continue running and checking every N minutes

## Output Schema

The Google Sheet will have these columns:

| Date | Source | Summary | Action Items | Owner | Priority | Link |
|------|--------|---------|--------------|-------|----------|------|
| 2025-10-21 14:30 | Slack | Discussed new feature requirements | Update PRD, Schedule follow-up | @john | High | [link] |

## File Structure

```
notesync-agent/
├── .env                       # Your configuration (create this)
├── credentials.json           # Google OAuth credentials (download from GCP)
├── token.json                # Generated after first OAuth (auto-created)
├── last_sync.json            # Tracks last sync timestamps (auto-created)
├── notesync.log              # Application logs (auto-created)
├── requirements.txt          # Python dependencies
├── config.py                # Configuration loader
├── main.py                  # Main orchestrator
├── test_arize_tracing.py   # Test script for Arize tracing
├── ARIZE_SETUP.md          # Arize tracing setup guide
├── agents/
│   ├── slack_agent.py
│   ├── google_docs_agent.py
│   ├── gmail_agent.py
│   ├── summarizer_agent.py
│   └── sheets_agent.py
└── utils/
    ├── logger.py
    └── tracing.py          # Arize tracing instrumentation
```

## Troubleshooting

### "Configuration errors: OPENAI_API_KEY is required"

- Check that your `.env` file exists in the project directory
- Ensure all required environment variables are set
- Check for typos in variable names

### "Credentials file not found: credentials.json"

- Download OAuth credentials from Google Cloud Console
- Make sure the file is named exactly `credentials.json`
- Place it in the `notesync-agent/` directory

### "Failed to get workspace info: invalid_auth"

- Check that your Slack bot token is correct
- Ensure the token starts with `xoxb-`
- Verify the bot is installed in your workspace

### "Permission denied for sheet"

- Make sure you're signed in with the correct Google account
- Ensure the account has edit access to the Google Sheet
- Try sharing the sheet with your email explicitly

### "Document not found"

- Check that the Google Doc IDs are correct
- Ensure you have access to the documents
- Verify the documents aren't deleted

### Rate Limiting

If you hit API rate limits:

- Increase `CHECK_INTERVAL_MINUTES` to reduce frequency
- Reduce the number of channels/docs being monitored
- For Slack: Workspace rate limits are generous for personal use

## Advanced Usage

### Run Once (No Loop)

To run a single sync without continuous loop, modify `main.py`:

```python
if __name__ == "__main__":
    orchestrator = NoteSyncOrchestrator()
    orchestrator.run_sync_cycle()  # Run once instead of run_forever()
```

### Adjust Summarization Prompt

Edit `agents/summarizer_agent.py` to customize how AI processes your notes:

```python
"role": "system",
"content": """Your custom prompt here..."""
```

### Filter Specific Message Types

Modify `agents/slack_agent.py` to skip certain messages:

```python
if msg.get('subtype') in ['bot_message', 'your_custom_filter']:
    continue
```

## Security Notes

- **Never commit** `.env`, `credentials.json`, or `token.json` to version control
- Store API keys securely
- Use test data initially to verify everything works
- Review OAuth permissions granted to the app
- The agent only reads data (except writing to the specified Google Sheet)

## Future Enhancements

- Web UI for configuration
- Support for Notion, Jira, Asana
- Natural language queries over historical data
- Automated follow-up reminders
- Smart filtering using ML
- Multi-user support
- Dashboard for visualizing trends

## Support

For issues or questions:

1. Check the logs in `notesync.log`
2. Verify all configuration is correct
3. Test each integration individually
4. Ensure API quotas aren't exceeded

## License

MIT License - feel free to modify and extend for your needs!

