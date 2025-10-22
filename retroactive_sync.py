#!/usr/bin/env python3
"""One-time script to sync messages from a specific week retroactively."""
import sys
from datetime import datetime, timedelta
from config import Config
from agents.slack_agent import SlackAgent
from agents.roadmap_summarizer_agent import RoadmapSummarizerAgent
from agents.roadmap_sheets_agent import RoadmapSheetsAgent
from utils.logger import setup_logger, get_logger
from utils.tracing import setup_arize_tracing

# Setup logger
setup_logger()
logger = get_logger('retroactive_sync')

# Setup Arize tracing (must be done before OpenAI client initialization)
setup_arize_tracing(
    space_id=Config.ARIZE_SPACE_ID,
    api_key=Config.ARIZE_API_KEY,
    project_name=Config.ARIZE_PROJECT_NAME
)

def sync_specific_week(week_start_date_str):
    """
    Sync messages from a specific week.
    
    Args:
        week_start_date_str: Monday date in format 'MM/DD/YYYY' (e.g., '10/13/2025')
    """
    logger.info("=" * 60)
    logger.info(f"Retroactive Sync for Week of {week_start_date_str}")
    logger.info("=" * 60)
    
    # Parse the week start date
    try:
        week_start = datetime.strptime(week_start_date_str, '%m/%d/%Y')
    except ValueError:
        logger.error(f"Invalid date format: {week_start_date_str}. Use MM/DD/YYYY")
        return
    
    # Ensure it's a Monday
    if week_start.weekday() != 0:
        logger.warning(f"{week_start_date_str} is not a Monday, adjusting to the Monday of that week")
        days_since_monday = week_start.weekday()
        week_start = week_start - timedelta(days=days_since_monday)
        week_start_date_str = week_start.strftime('%m/%d/%Y')
        logger.info(f"Adjusted to Monday: {week_start_date_str}")
    
    # Calculate week end (Sunday)
    week_end = week_start + timedelta(days=7)
    
    # Convert to timestamps
    start_timestamp = week_start.timestamp()
    end_timestamp = week_end.timestamp()
    
    logger.info(f"Fetching messages from {week_start.strftime('%Y-%m-%d')} to {week_end.strftime('%Y-%m-%d')}")
    
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(str(e))
        return
    
    # Initialize agents
    logger.info("Initializing agents...")
    slack_agent = SlackAgent(Config.SLACK_BOT_TOKEN)
    summarizer_agent = RoadmapSummarizerAgent(Config.OPENAI_API_KEY)
    sheets_agent = RoadmapSheetsAgent(Config.GOOGLE_CREDENTIALS_FILE, Config.GOOGLE_TOKEN_FILE)
    
    # Step 1: Fetch Slack messages for the specific week
    logger.info("Fetching Slack messages...")
    all_messages = []
    
    for channel_id in Config.SLACK_CHANNEL_IDS:
        try:
            # Fetch messages between start and end timestamps
            messages = slack_agent.fetch_messages([channel_id], start_timestamp)
            
            # Filter to only include messages before week_end
            filtered_messages = [
                msg for msg in messages 
                if datetime.fromisoformat(msg['timestamp']).timestamp() < end_timestamp
            ]
            
            all_messages.extend(filtered_messages)
            logger.info(f"Fetched {len(filtered_messages)} messages from channel {channel_id} for this week")
        except Exception as e:
            logger.error(f"Failed to fetch from channel {channel_id}: {str(e)}")
    
    if not all_messages:
        logger.info("No messages found for this week")
        return
    
    logger.info(f"Total messages fetched: {len(all_messages)}")
    
    # Step 2: Group messages by feature
    feature_messages = {}
    for msg in all_messages:
        channel_id = msg.get('channel')
        if channel_id in Config.FEATURE_MAPPINGS:
            feature_name = Config.FEATURE_MAPPINGS[channel_id]
            if feature_name not in feature_messages:
                feature_messages[feature_name] = []
            feature_messages[feature_name].append(msg)
    
    logger.info(f"Grouped messages into {len(feature_messages)} features")
    
    if not feature_messages:
        logger.info("No messages mapped to features")
        return
    
    # Step 3: Summarize by feature
    logger.info("Generating summaries...")
    try:
        feature_summaries = summarizer_agent.summarize_by_feature(feature_messages)
    except Exception as e:
        logger.error(f"Summarization failed: {str(e)}")
        return
    
    if not feature_summaries:
        logger.info("No feature summaries generated")
        return
    
    logger.info(f"Generated {len(feature_summaries)} summaries")
    
    # Step 4: Update the specific week's column in the sheet
    logger.info(f"Writing to 'Next Steps Week of {week_start_date_str}' column...")
    try:
        # Temporarily override the week calculation to use our specific week
        original_method = sheets_agent.get_next_steps_column_name
        sheets_agent.get_next_steps_column_name = lambda: f"Next Steps Week of {week_start_date_str}"
        
        updates_made = sheets_agent.update_feature_next_steps(
            Config.GOOGLE_SHEET_ID,
            feature_summaries
        )
        
        # Restore original method
        sheets_agent.get_next_steps_column_name = original_method
        
        logger.info(f"Successfully updated {updates_made} features")
        logger.info("=" * 60)
        logger.info("Retroactive sync completed!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Failed to update sheet: {str(e)}")
        import traceback
        traceback.print_exc()

def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python3 retroactive_sync.py MM/DD/YYYY")
        print("Example: python3 retroactive_sync.py 10/13/2025")
        print("\nThis will sync messages from the week starting on that Monday")
        sys.exit(1)
    
    week_date = sys.argv[1]
    sync_specific_week(week_date)

if __name__ == "__main__":
    main()

