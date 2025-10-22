# Arize Tracing Setup Guide

This guide will help you complete the Arize tracing setup for your NoteSync agent to monitor and trace all OpenAI API calls.

## What's Already Done ✓

- ✅ Installed Arize packages (`arize-otel`, `openinference-instrumentation-openai`, `opentelemetry-exporter-otlp`)
- ✅ Added tracing configuration to `config.py`
- ✅ Created tracing instrumentation module (`utils/tracing.py`)
- ✅ Integrated tracing into `main.py` and `retroactive_sync.py`
- ✅ Updated `requirements.txt` with Arize dependencies
- ✅ Updated `env.template` with Arize configuration

## Step 1: Get Your Arize API Keys

Follow the [Arize Quickstart Guide](https://arize.com/docs/ax/quickstarts-1/quickstart-llm#install-our-tracing-packages):

1. **Sign up or log in to Arize**: Go to [https://arize.com](https://arize.com)

2. **Navigate to Space Settings**:
   - Click on your space name in the left navigation
   - Go to "Space Settings"
   - Click on "API Keys"

3. **Create an API Key**:
   - Click "Create New Key" button
   - Copy both your **Space ID** and **API Key**

## Step 2: Update Your .env File

Add your Arize credentials to your `.env` file (create from `env.template` if you haven't):

```bash
# Arize Configuration (for tracing and observability)
# Get these from: Space Settings -> API Keys in Arize UI
ARIZE_SPACE_ID=your-actual-space-id-here
ARIZE_API_KEY=your-actual-api-key-here
ARIZE_PROJECT_NAME=notesync-agent
```

Replace:
- `your-actual-space-id-here` with your Arize Space ID
- `your-actual-api-key-here` with your Arize API Key

You can customize `ARIZE_PROJECT_NAME` if you want a different project name in Arize.

## Step 3: Test the Integration

Once you've added your Arize credentials, run your NoteSync agent:

```bash
cd /Users/tk768f/Cursor\ Agent\ Project/notesync-agent
python main.py
```

### What to Expect

When the app starts, you should see in the logs:

```
INFO - Initializing Arize tracing...
INFO - ✓ Arize tracing enabled for project: notesync-agent
INFO -   OpenAI calls will be traced and sent to Arize
```

If credentials are missing:
```
WARNING - Arize tracing not configured - ARIZE_SPACE_ID and ARIZE_API_KEY required
WARNING - Skipping Arize instrumentation. Set credentials to enable tracing.
```

## Step 4: View Your Traces in Arize

1. Go to your Arize dashboard
2. Select your project (`notesync-agent` by default)
3. Navigate to the **Tracing** page
4. You should see traces for all OpenAI API calls made by your agents

### What Gets Traced

Every OpenAI API call will be traced with:
- **Input**: Messages sent to the model
- **Output**: Responses from the model
- **Metadata**: Model name, temperature, tokens used, etc.
- **Latency**: How long each call took
- **Cost**: Token usage and estimated costs
- **Errors**: Any failures or exceptions

## Architecture

Here's how the tracing works:

```
main.py / retroactive_sync.py
    ↓
imports utils/tracing.py
    ↓
setup_arize_tracing() called
    ↓
Registers OpenTelemetry with Arize
    ↓
Instruments OpenAI client
    ↓
summarizer_agent.py makes OpenAI calls
    ↓
Traces automatically sent to Arize
```

The tracing is set up **before** any OpenAI clients are initialized, ensuring all calls are captured.

## Troubleshooting

### Missing Packages

If you see import errors, reinstall the packages:

```bash
pip install arize-otel openinference-instrumentation-openai opentelemetry-exporter-otlp
```

### No Traces Appearing in Arize

1. Verify your credentials are correct in `.env`
2. Check that your app is actually making OpenAI calls
3. Look for errors in the logs (`notesync.log`)
4. Ensure you have internet connectivity (traces are sent to Arize's servers)

### Authentication Errors

If you see authentication errors:
- Double-check your Space ID and API Key
- Ensure there are no extra spaces or quotes in your `.env` file
- Try regenerating your API key in the Arize UI

## Optional: Disable Tracing

If you want to temporarily disable tracing without removing the code:

1. **Comment out or remove** the Arize credentials from `.env`
2. The app will log a warning but continue to work normally without tracing

## Next Steps

Now that tracing is set up, you can:

1. **Monitor Performance**: See how long OpenAI calls take
2. **Track Costs**: Monitor token usage and costs
3. **Debug Issues**: View the exact prompts and responses
4. **Run Evaluations**: Use Arize's eval features to assess output quality
5. **Set Up Monitors**: Create alerts for errors, latency, or cost spikes

For more advanced features, see the [Arize documentation](https://arize.com/docs/ax/).

## References

- [Arize Quickstart: Tracing](https://arize.com/docs/ax/quickstarts-1/quickstart-llm#install-our-tracing-packages)
- [OpenInference Instrumentation for OpenAI](https://github.com/Arize-ai/openinference)
- [Arize Dashboard](https://arize.com)

