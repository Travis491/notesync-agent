#!/usr/bin/env python3
"""Test script to verify NoteSync setup."""
import sys
import argparse
from datetime import datetime, timedelta
from config import Config
from utils.logger import setup_logger, get_logger

# Setup logger
setup_logger()
logger = get_logger('test')

def test_slack():
    """Test Slack connection."""
    logger.info("Testing Slack connection...")
    
    try:
        from agents.slack_agent import SlackAgent
        
        agent = SlackAgent(Config.SLACK_BOT_TOKEN)
        
        # Fetch recent messages
        since = (datetime.now() - timedelta(hours=1)).timestamp()
        messages = agent.fetch_messages(Config.SLACK_CHANNEL_IDS, since)
        
        logger.info(f"✓ Slack connected successfully!")
        logger.info(f"  Fetched {len(messages)} messages from last hour")
        
        if messages:
            sample = messages[0]
            logger.info(f"  Sample: {sample['author']}: {sample['text'][:50]}...")
        else:
            logger.info("  No messages in last hour (try a longer time range)")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Slack test failed: {str(e)}")
        return False

def test_sheets():
    """Test Google Sheets connection."""
    logger.info("Testing Google Sheets connection...")
    
    try:
        from agents.sheets_agent import SheetsAgent
        
        agent = SheetsAgent(Config.GOOGLE_CREDENTIALS_FILE, Config.GOOGLE_TOKEN_FILE)
        
        # Try to write a test row
        test_row = [{
            'date': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'source': 'Test',
            'summary': 'This is a test entry from setup verification',
            'action_items': 'None',
            'owner': 'Test User',
            'priority': 'Low',
            'link': 'https://example.com'
        }]
        
        rows_written = agent.write_to_sheet(Config.GOOGLE_SHEET_ID, test_row)
        
        logger.info(f"✓ Google Sheets connected successfully!")
        logger.info(f"  Wrote {rows_written} test row(s)")
        logger.info(f"  Check your sheet: https://docs.google.com/spreadsheets/d/{Config.GOOGLE_SHEET_ID}/edit")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Google Sheets test failed: {str(e)}")
        return False

def test_docs():
    """Test Google Docs connection."""
    logger.info("Testing Google Docs connection...")
    
    if not Config.GOOGLE_DOC_IDS:
        logger.info("  No Google Doc IDs configured, skipping")
        return True
    
    try:
        from agents.google_docs_agent import GoogleDocsAgent
        
        agent = GoogleDocsAgent(Config.GOOGLE_CREDENTIALS_FILE, Config.GOOGLE_TOKEN_FILE)
        
        docs = agent.fetch_doc_content(Config.GOOGLE_DOC_IDS[:1])  # Test first doc only
        
        logger.info(f"✓ Google Docs connected successfully!")
        logger.info(f"  Fetched {len(docs)} document(s)")
        
        if docs:
            sample = docs[0]
            logger.info(f"  Sample: {sample['doc_title']}")
            logger.info(f"  Content length: {len(sample['content'])} chars")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Google Docs test failed: {str(e)}")
        return False

def test_openai():
    """Test OpenAI connection."""
    logger.info("Testing OpenAI connection...")
    
    try:
        from agents.summarizer_agent import SummarizerAgent
        
        agent = SummarizerAgent(Config.OPENAI_API_KEY)
        
        # Test with sample data
        test_notes = [{
            'source': 'slack',
            'channel': 'test',
            'channel_name': 'test-channel',
            'author': 'Test User',
            'text': 'We need to complete the project report by Friday. @john will handle the design section.',
            'timestamp': datetime.now().isoformat(),
            'link': 'https://slack.com/test'
        }]
        
        summaries = agent.summarize_notes(test_notes)
        
        logger.info(f"✓ OpenAI connected successfully!")
        logger.info(f"  Generated {len(summaries)} summary/summaries")
        
        if summaries:
            sample = summaries[0]
            logger.info(f"  Sample summary: {sample['summary'][:80]}...")
            logger.info(f"  Action items: {sample['action_items']}")
            logger.info(f"  Owner: {sample['owner']}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ OpenAI test failed: {str(e)}")
        return False

def test_all():
    """Test all components."""
    logger.info("=" * 60)
    logger.info("NoteSync Setup Test")
    logger.info("=" * 60)
    
    # Validate config first
    try:
        Config.validate()
        logger.info("✓ Configuration validated")
    except ValueError as e:
        logger.error(f"✗ Configuration invalid: {str(e)}")
        return False
    
    results = {
        'OpenAI': test_openai(),
        'Slack': test_slack(),
        'Google Sheets': test_sheets(),
        'Google Docs': test_docs()
    }
    
    logger.info("=" * 60)
    logger.info("Test Results:")
    logger.info("=" * 60)
    
    for component, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"  {component}: {status}")
    
    all_passed = all(results.values())
    
    logger.info("=" * 60)
    if all_passed:
        logger.info("All tests passed! You're ready to run the agent.")
        logger.info("Run: python main.py")
    else:
        logger.info("Some tests failed. Please fix the issues above.")
    
    return all_passed

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Test NoteSync setup')
    parser.add_argument('--slack', action='store_true', help='Test Slack only')
    parser.add_argument('--sheets', action='store_true', help='Test Google Sheets only')
    parser.add_argument('--docs', action='store_true', help='Test Google Docs only')
    parser.add_argument('--openai', action='store_true', help='Test OpenAI only')
    parser.add_argument('--all', action='store_true', help='Test all components (default)')
    
    args = parser.parse_args()
    
    # Default to all if no specific test selected
    if not any([args.slack, args.sheets, args.docs, args.openai, args.all]):
        args.all = True
    
    success = True
    
    if args.all:
        success = test_all()
    else:
        if args.slack:
            success = success and test_slack()
        if args.sheets:
            success = success and test_sheets()
        if args.docs:
            success = success and test_docs()
        if args.openai:
            success = success and test_openai()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()

