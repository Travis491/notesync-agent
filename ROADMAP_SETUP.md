# Roadmap Mode Setup Guide

Your NoteSync Agent has been configured for **Roadmap Tracking Mode** - a specialized setup for tracking feature updates across your team.

## 🎯 What Roadmap Mode Does

- **Hourly updates**: Checks Slack channels every hour
- **Feature-specific tracking**: Maps each Slack channel to a specific feature in your roadmap
- **Concise summaries**: Focuses on problems, risks, action items, and major updates
- **Weekly columns**: Automatically creates a new "Next Steps Week of XX/XX" column each week
- **Appends updates**: Adds dated updates to cells without overwriting previous content

---

## 📋 Step 1: Prepare Your Google Sheet

### 1.1 Set Up Column Headers

Your sheet should have these exact column headers in row 1:

| Feature Name | Pages | Project Doc | Epic | Start Date | End Date |
|--------------|-------|-------------|------|------------|----------|

**Important**: The agent will automatically add the weekly "Next Steps Week of XX/XX/XXXX" column.

### 1.2 Add Your Features

Add one row per feature you're tracking. For example:

| Feature Name | Pages | Project Doc | Epic | Start Date | End Date |
|--------------|-------|-------------|------|------------|----------|
| Login Feature | 3 | [doc link] | Authentication | 10/15/2025 | 11/01/2025 |
| Payment Flow | 5 | [doc link] | Commerce | 10/10/2025 | 10/25/2025 |
| Dashboard | 8 | [doc link] | Core | 10/01/2025 | 11/15/2025 |

**Notes**:
- Fill in all columns except "Next Steps" - that's auto-generated
- Feature Name must match exactly what you put in your config
- The agent will NOT modify anything except the "Next Steps" columns

---

## 📝 Step 2: Map Slack Channels to Features

### 2.1 Identify Your Slack Channels

For each feature, identify which Slack channel contains relevant updates:

1. Go to the Slack channel
2. Right-click the channel name
3. Select "View channel details"
4. Scroll to bottom and copy the **Channel ID**

### 2.2 Update Your .env File

Edit your `.env` file:

```bash
# Feature to Channel Mapping
# Format: FeatureName:ChannelID,AnotherFeature:ChannelID
FEATURE_MAPPINGS=Login Feature:C09KNTB8XQV,Payment Flow:C09M5EBT6D6,Dashboard:C09NFMVDTEC
```

**Important**:
- Feature names must match EXACTLY what's in your Google Sheet
- Use actual Channel IDs from Slack (start with C)
- Separate mappings with commas (no spaces around colons)
- Use the same channel for multiple features if needed

### Example Mapping:

```bash
FEATURE_MAPPINGS=Login Feature:C09KNTB8XQV,Payment Flow:C09M5EBT6D6,Dashboard:C09M5EBT6D6
```

This maps:
- "Login Feature" → Channel C09KNTB8XQV
- "Payment Flow" → Channel C09M5EBT6D6
- "Dashboard" → Channel C09M5EBT6D6 (same channel as Payment Flow)

---

## ⚙️ Step 3: Configure Settings

Your `.env` file should have:

```bash
# Roadmap Mode
ROADMAP_MODE=true

# Check hourly
CHECK_INTERVAL_MINUTES=60

# Feature Mappings (edit with your actual values)
FEATURE_MAPPINGS=Feature1:C12345,Feature2:C67890
```

---

## 🚀 Step 4: Test Your Setup

### Test the Configuration

```bash
cd "/Users/tk768f/Cursor Agent Project/notesync-agent"
python3 -c "from config import Config; Config.validate(); print('✓ Configuration valid')"
```

### Run a Test Sync

```bash
python3 main.py
```

**What to expect**:
1. Agent starts and authenticates
2. Fetches last hour of Slack messages
3. Groups messages by feature
4. AI summarizes each feature's updates
5. Updates your Google Sheet with dated summaries

**Check your sheet** - you should see:
- A new column: "Next Steps Week of 10/21/2025" (or current week)
- Updates in that column for features with activity
- Format: `(10/21) Problems: X. Risks: Y. Action items: Z.`

---

## 📊 How It Works

### Hourly Cycle

Every hour, the agent:

1. **Fetches** messages from configured Slack channels
2. **Groups** messages by feature using your channel mappings
3. **Summarizes** using AI to extract:
   - Problems and blockers
   - Risks and dependencies
   - Action items
   - Major updates (releases, delays)
4. **Appends** to the current week's "Next Steps" column with date prefix

### Weekly Column Creation

- Every Monday, a new "Next Steps Week of XX/XX" column is created
- Previous weeks' data remains intact
- Gives you a historical view of feature progress

### Update Format

Updates are appended like this:

```
(10/21) API integration delayed due to authentication issues. Action: Schedule meeting with backend team.
(10/22) Authentication resolved. Released v1.2 to staging.
```

---

## 🎨 Customization

### Change Check Frequency

Edit `.env`:
```bash
CHECK_INTERVAL_MINUTES=30  # Check every 30 minutes
```

### Focus AI Summaries

Edit `agents/roadmap_summarizer_agent.py` to change the AI prompt and focus on different aspects.

### Change Sheet Structure

If you need different columns, edit `agents/roadmap_sheets_agent.py` to modify the `ensure_roadmap_structure()` method.

---

## 🐛 Troubleshooting

### "Feature 'X' not found in sheet"

**Problem**: Feature name in config doesn't match sheet exactly

**Solution**:
- Check spelling and capitalization in both places
- Feature names are case-sensitive
- Remove extra spaces

### "No messages mapped to features"

**Problem**: Channel IDs don't match or messages too old

**Solution**:
- Verify Channel IDs are correct (right-click channel → View details)
- Ensure bot is invited to channels (`/invite @BotName`)
- Post a test message in the channel
- Check the bot has `groups:history` scope for private channels

### "No feature summaries generated"

**Problem**: AI determined messages weren't significant

**Solution**:
- This is expected if there's no meaningful activity
- AI filters out casual chat and minor updates
- Post messages about problems, releases, or blockers to trigger summaries

### Column not being created

**Problem**: OAuth permissions or sheet access

**Solution**:
- Check that your Google account has edit access to the sheet
- Delete `token.json` and re-authenticate
- Verify Google Sheets API is enabled

---

## 💡 Best Practices

### 1. Channel Organization
- Dedicate specific channels to feature discussions
- Keep feature-related updates in those channels
- Use consistent naming (e.g., `#feature-login`, `#feature-payments`)

### 2. Message Quality
- Mention problems, blockers, and risks explicitly in Slack
- Use keywords like "blocked", "delayed", "released", "completed"
- Tag action items clearly

### 3. Sheet Maintenance
- Manually fill in Pages, Project Doc, Epic, and dates
- Archive old "Next Steps" columns monthly to keep sheet clean
- Review weekly to ensure mappings are correct

### 4. Monitoring
- Check `notesync.log` daily for any errors
- Verify updates are being added to correct features
- Adjust AI prompts if summaries aren't focused enough

---

## 📈 Example Workflow

### Monday Morning:
- Agent creates "Next Steps Week of 10/21/2025" column
- Fresh start for the week

### Throughout the Week:
- Team discusses features in Slack channels
- Every hour, agent:
  - Checks for new messages
  - Summarizes updates
  - Appends to feature rows
  
### Friday Afternoon:
- Review the sheet
- Each feature has a concise summary of the week's activity
- Share with stakeholders or use in status meetings

### Next Monday:
- New column created automatically
- Previous week's data preserved

---

## 🔄 Switching Back to Standard Mode

If you want to go back to the original note aggregation mode:

1. Edit `.env`:
   ```bash
   ROADMAP_MODE=false
   ```

2. Restart the agent

The agent will revert to the original behavior of aggregating all notes into rows.

---

## 📞 Need Help?

- Check `notesync.log` for detailed error messages
- Verify all configuration in `.env`
- Test individual components with `test_setup.py`
- Review this guide for common issues

---

**You're all set!** Your roadmap tracker is ready to keep your feature updates organized automatically. 🚀

