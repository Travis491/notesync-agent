"""Main orchestrator for NoteSync Agent."""
import time
import json
import os
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import Config
from agents.slack_agent import SlackAgent
from agents.google_docs_agent import GoogleDocsAgent
from agents.gmail_agent import GmailAgent
from agents.summarizer_agent import SummarizerAgent
from agents.sheets_agent import SheetsAgent
from agents.roadmap_summarizer_agent import RoadmapSummarizerAgent
from agents.roadmap_sheets_agent import RoadmapSheetsAgent
from utils.logger import setup_logger, get_logger
from utils.tracing import setup_arize_tracing

# Setup main logger
setup_logger()
logger = get_logger('main')

# Setup Arize tracing (must be done before OpenAI client initialization)
setup_arize_tracing(
    space_id=Config.ARIZE_SPACE_ID,
    api_key=Config.ARIZE_API_KEY,
    project_name=Config.ARIZE_PROJECT_NAME
)

class NoteSyncOrchestrator:
    """Main orchestrator for NoteSync agent."""
    
    def __init__(self):
        """Initialize orchestrator and agents."""
        logger.info("=" * 60)
        logger.info("NoteSync Agent Starting")
        logger.info("=" * 60)
        
        # Validate configuration
        try:
            Config.validate()
        except ValueError as e:
            logger.error(str(e))
            logger.error("Please check your .env file and ensure all required values are set")
            raise
        
        # Initialize agents
        logger.info("Initializing agents...")
        
        self.slack_agent = SlackAgent(Config.SLACK_BOT_TOKEN)
        
        # Use roadmap-specific agents if in roadmap mode
        if Config.ROADMAP_MODE:
            logger.info("Roadmap mode enabled")
            self.summarizer_agent = RoadmapSummarizerAgent(Config.OPENAI_API_KEY)
            self.sheets_agent = RoadmapSheetsAgent(
                Config.GOOGLE_CREDENTIALS_FILE,
                Config.GOOGLE_TOKEN_FILE
            )
        else:
            self.summarizer_agent = SummarizerAgent(Config.OPENAI_API_KEY)
            self.sheets_agent = SheetsAgent(
                Config.GOOGLE_CREDENTIALS_FILE,
                Config.GOOGLE_TOKEN_FILE
            )
        
        # Optional agents
        self.docs_agent = None
        if Config.GOOGLE_DOC_IDS:
            try:
                self.docs_agent = GoogleDocsAgent(
                    Config.GOOGLE_CREDENTIALS_FILE,
                    Config.GOOGLE_TOKEN_FILE
                )
            except Exception as e:
                logger.warning(f"Google Docs agent initialization failed: {str(e)}")
        
        self.gmail_agent = None
        if Config.GMAIL_ENABLED:
            try:
                self.gmail_agent = GmailAgent(
                    Config.GOOGLE_CREDENTIALS_FILE,
                    Config.GOOGLE_TOKEN_FILE
                )
            except Exception as e:
                logger.warning(f"Gmail agent initialization failed: {str(e)}")
        
        # Track last sync timestamps
        self.last_sync_file = 'last_sync.json'
        self.last_sync = self._load_last_sync()
        
        logger.info("Initialization complete")
    
    def _load_last_sync(self):
        """Load last sync timestamps from file."""
        if os.path.exists(self.last_sync_file):
            try:
                with open(self.last_sync_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load last sync file: {str(e)}")
        
        # Default: last 24 hours
        default_timestamp = (datetime.now() - timedelta(hours=Config.LOOKBACK_HOURS)).timestamp()
        return {
            'slack': default_timestamp,
            'google_docs': default_timestamp,
            'gmail': default_timestamp
        }
    
    def _save_last_sync(self):
        """Save last sync timestamps to file."""
        try:
            with open(self.last_sync_file, 'w') as f:
                json.dump(self.last_sync, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save last sync file: {str(e)}")
    
    def run_sync_cycle(self):
        """Run one sync cycle: fetch → summarize → write."""
        logger.info("-" * 60)
        logger.info(f"Starting sync cycle at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("-" * 60)
        
        if Config.ROADMAP_MODE:
            self._run_roadmap_sync()
        else:
            self._run_standard_sync()
        
        logger.info("Sync cycle completed successfully")
    
    def _run_roadmap_sync(self):
        """Run roadmap-specific sync cycle."""
        # Step 1: Fetch Slack messages only
        slack_messages = self._fetch_slack_notes(self.last_sync.get('slack'))
        
        if not slack_messages:
            logger.info("No new Slack messages found")
            return
        
        # Step 2: Group messages by feature based on channel mapping
        feature_messages = self._group_messages_by_feature(slack_messages)
        
        if not feature_messages:
            logger.info("No messages mapped to features")
            return
        
        # Step 3: Summarize by feature
        try:
            feature_summaries = self.summarizer_agent.summarize_by_feature(feature_messages)
        except Exception as e:
            logger.error(f"Summarization failed: {str(e)}")
            return
        
        if not feature_summaries:
            logger.info("No feature summaries generated")
            return
        
        # Step 4: Update roadmap sheet
        try:
            updates_made = self.sheets_agent.update_feature_next_steps(
                Config.GOOGLE_SHEET_ID,
                feature_summaries
            )
            logger.info(f"Successfully updated {updates_made} features in roadmap")
        except Exception as e:
            logger.error(f"Failed to update roadmap sheet: {str(e)}")
            return
        
        # Step 5: Update last sync timestamp
        self.last_sync['slack'] = datetime.now().timestamp()
        self._save_last_sync()
    
    def _run_standard_sync(self):
        """Run standard (non-roadmap) sync cycle."""
        # Step 1: Fetch notes from all sources in parallel
        all_notes = self._fetch_notes_parallel()
        
        if not all_notes:
            logger.info("No new notes found")
            return
        
        # Step 2: Summarize notes
        try:
            summaries = self.summarizer_agent.summarize_notes(all_notes)
        except Exception as e:
            logger.error(f"Summarization failed: {str(e)}")
            return
        
        if not summaries:
            logger.info("No summaries generated")
            return
        
        # Step 3: Write to Google Sheets
        try:
            rows_written = self.sheets_agent.write_to_sheet(
                Config.GOOGLE_SHEET_ID,
                summaries
            )
            logger.info(f"Successfully wrote {rows_written} rows to sheet")
        except Exception as e:
            logger.error(f"Failed to write to sheet: {str(e)}")
            return
        
        # Step 4: Update last sync timestamps
        current_timestamp = datetime.now().timestamp()
        for source in self.last_sync.keys():
            self.last_sync[source] = current_timestamp
        self._save_last_sync()
    
    def _group_messages_by_feature(self, slack_messages):
        """Group Slack messages by feature name using channel mappings."""
        feature_messages = {}
        
        for msg in slack_messages:
            channel_id = msg.get('channel')
            
            # Look up feature name from channel mapping
            if channel_id in Config.FEATURE_MAPPINGS:
                feature_name = Config.FEATURE_MAPPINGS[channel_id]
                
                if feature_name not in feature_messages:
                    feature_messages[feature_name] = []
                
                feature_messages[feature_name].append(msg)
        
        logger.info(f"Grouped messages into {len(feature_messages)} features")
        return feature_messages
    
    def _fetch_notes_parallel(self):
        """Fetch notes from all sources in parallel."""
        all_notes = []
        
        # Create tasks for parallel execution
        tasks = []
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit Slack task
            tasks.append((
                'slack',
                executor.submit(
                    self._fetch_slack_notes,
                    self.last_sync.get('slack')
                )
            ))
            
            # Submit Google Docs task
            if self.docs_agent and Config.GOOGLE_DOC_IDS:
                tasks.append((
                    'google_docs',
                    executor.submit(
                        self._fetch_docs_notes,
                        self.last_sync.get('google_docs')
                    )
                ))
            
            # Submit Gmail task
            if self.gmail_agent and Config.GMAIL_ENABLED:
                tasks.append((
                    'gmail',
                    executor.submit(
                        self._fetch_gmail_notes,
                        self.last_sync.get('gmail')
                    )
                ))
            
            # Collect results
            for source, future in tasks:
                try:
                    notes = future.result(timeout=60)
                    if notes:
                        all_notes.extend(notes)
                        logger.info(f"Collected {len(notes)} notes from {source}")
                except Exception as e:
                    logger.error(f"Failed to fetch from {source}: {str(e)}")
                    # Continue with other sources
        
        logger.info(f"Total notes collected: {len(all_notes)}")
        return all_notes
    
    def _fetch_slack_notes(self, since_timestamp):
        """Fetch notes from Slack."""
        try:
            return self.slack_agent.fetch_messages(
                Config.SLACK_CHANNEL_IDS,
                since_timestamp
            )
        except Exception as e:
            logger.error(f"Slack fetch error: {str(e)}")
            return []
    
    def _fetch_docs_notes(self, since_timestamp):
        """Fetch notes from Google Docs."""
        try:
            return self.docs_agent.fetch_doc_content(
                Config.GOOGLE_DOC_IDS,
                since_timestamp
            )
        except Exception as e:
            logger.error(f"Google Docs fetch error: {str(e)}")
            return []
    
    def _fetch_gmail_notes(self, since_timestamp):
        """Fetch notes from Gmail."""
        try:
            return self.gmail_agent.fetch_emails(
                Config.GMAIL_LABELS,
                since_timestamp
            )
        except Exception as e:
            logger.error(f"Gmail fetch error: {str(e)}")
            return []
    
    def run_forever(self):
        """Run sync loop forever."""
        logger.info(f"Starting continuous sync with {Config.CHECK_INTERVAL_MINUTES} minute interval")
        
        while True:
            try:
                self.run_sync_cycle()
            except KeyboardInterrupt:
                logger.info("Received interrupt signal, shutting down...")
                break
            except Exception as e:
                logger.error(f"Unexpected error in sync cycle: {str(e)}")
            
            # Sleep until next sync
            sleep_seconds = Config.CHECK_INTERVAL_MINUTES * 60
            logger.info(f"Sleeping for {Config.CHECK_INTERVAL_MINUTES} minutes...")
            time.sleep(sleep_seconds)
        
        logger.info("NoteSync Agent stopped")

def main():
    """Main entry point."""
    try:
        orchestrator = NoteSyncOrchestrator()
        orchestrator.run_forever()
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        raise

if __name__ == "__main__":
    main()

