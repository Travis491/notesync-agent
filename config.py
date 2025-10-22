"""Configuration loader for NoteSync Agent."""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Central configuration class."""
    
    # OpenAI
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    
    # Arize (for tracing and observability)
    ARIZE_SPACE_ID = os.getenv('ARIZE_SPACE_ID')
    ARIZE_API_KEY = os.getenv('ARIZE_API_KEY')
    ARIZE_PROJECT_NAME = os.getenv('ARIZE_PROJECT_NAME', 'notesync-agent')
    
    # Slack
    SLACK_BOT_TOKEN = os.getenv('SLACK_BOT_TOKEN')
    SLACK_CHANNEL_IDS = os.getenv('SLACK_CHANNEL_IDS', '').split(',')
    SLACK_CHANNEL_IDS = [cid.strip() for cid in SLACK_CHANNEL_IDS if cid.strip()]
    
    # Feature to Channel Mapping
    # Format: FeatureName1:ChannelID1,FeatureName2:ChannelID2
    FEATURE_MAPPINGS_STR = os.getenv('FEATURE_MAPPINGS', '')
    FEATURE_MAPPINGS = {}
    if FEATURE_MAPPINGS_STR:
        for mapping in FEATURE_MAPPINGS_STR.split(','):
            if ':' in mapping:
                feature, channel = mapping.split(':', 1)
                FEATURE_MAPPINGS[channel.strip()] = feature.strip()
    
    # Google Sheets
    GOOGLE_SHEET_ID = os.getenv('GOOGLE_SHEET_ID')
    
    # Google Docs
    GOOGLE_DOC_IDS = os.getenv('GOOGLE_DOC_IDS', '').split(',')
    GOOGLE_DOC_IDS = [did.strip() for did in GOOGLE_DOC_IDS if did.strip()]
    
    # Gmail
    GMAIL_LABELS = os.getenv('GMAIL_LABELS', '').split(',')
    GMAIL_LABELS = [label.strip() for label in GMAIL_LABELS if label.strip()]
    GMAIL_ENABLED = os.getenv('GMAIL_ENABLED', 'false').lower() == 'true'
    
    # Sync settings
    CHECK_INTERVAL_MINUTES = int(os.getenv('CHECK_INTERVAL_MINUTES', '60'))
    LOOKBACK_HOURS = int(os.getenv('LOOKBACK_HOURS', '24'))
    
    # Roadmap mode settings
    ROADMAP_MODE = os.getenv('ROADMAP_MODE', 'true').lower() == 'true'
    
    # Google OAuth
    GOOGLE_CREDENTIALS_FILE = 'credentials.json'  # User must provide this
    GOOGLE_TOKEN_FILE = 'token.json'  # Generated after first auth
    
    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        errors = []
        
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is required")
        
        if not cls.SLACK_BOT_TOKEN:
            errors.append("SLACK_BOT_TOKEN is required")
        
        if not cls.SLACK_CHANNEL_IDS:
            errors.append("SLACK_CHANNEL_IDS is required (at least one channel)")
        
        if not cls.GOOGLE_SHEET_ID:
            errors.append("GOOGLE_SHEET_ID is required")
        
        if cls.ROADMAP_MODE and not cls.FEATURE_MAPPINGS:
            errors.append("FEATURE_MAPPINGS is required when ROADMAP_MODE is enabled")
        
        if errors:
            raise ValueError(f"Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))
        
        return True

