"""Slack agent for fetching messages from specified channels."""
import time
from datetime import datetime, timedelta
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from utils.logger import get_logger

logger = get_logger('slack_agent')

class SlackAgent:
    """Agent to fetch messages from Slack channels."""
    
    def __init__(self, bot_token):
        """
        Initialize Slack agent.
        
        Args:
            bot_token: Slack bot token with appropriate scopes
        """
        self.client = WebClient(token=bot_token)
        self.workspace_url = None
        self._get_workspace_info()
    
    def _get_workspace_info(self):
        """Get workspace information for building message links."""
        try:
            response = self.client.auth_test()
            team_id = response['team']
            self.workspace_url = f"https://app.slack.com/client/{team_id}"
            logger.info(f"Connected to Slack workspace: {response['team']}")
        except SlackApiError as e:
            logger.error(f"Failed to get workspace info: {e.response['error']}")
            self.workspace_url = "https://slack.com"
    
    def fetch_messages(self, channel_ids, since_timestamp=None):
        """
        Fetch messages from specified Slack channels.
        
        Args:
            channel_ids: List of channel IDs to fetch from
            since_timestamp: Unix timestamp to fetch messages after (optional)
        
        Returns:
            List of message dictionaries with structure:
            [{source, channel, channel_name, author, text, timestamp, link}]
        """
        if since_timestamp is None:
            # Default to last 24 hours
            since_timestamp = (datetime.now() - timedelta(hours=24)).timestamp()
        
        all_messages = []
        
        for channel_id in channel_ids:
            try:
                messages = self._fetch_channel_messages(channel_id, since_timestamp)
                all_messages.extend(messages)
                logger.info(f"Fetched {len(messages)} messages from channel {channel_id}")
            except Exception as e:
                logger.error(f"Failed to fetch from channel {channel_id}: {str(e)}")
                # Continue with other channels
        
        logger.info(f"Total Slack messages fetched: {len(all_messages)}")
        return all_messages
    
    def _fetch_channel_messages(self, channel_id, since_timestamp):
        """Fetch messages from a single channel."""
        messages = []
        
        try:
            # Get channel info
            channel_info = self.client.conversations_info(channel=channel_id)
            channel_name = channel_info['channel']['name']
            
            # Fetch messages with pagination
            cursor = None
            while True:
                response = self.client.conversations_history(
                    channel=channel_id,
                    oldest=str(since_timestamp),
                    limit=100,
                    cursor=cursor
                )
                
                for msg in response['messages']:
                    # Skip bot messages and thread replies (for simplicity)
                    if msg.get('subtype') in ['bot_message', 'channel_join', 'channel_leave']:
                        continue
                    
                    # Get user info for author name
                    author = self._get_user_name(msg.get('user', 'Unknown'))
                    
                    # Build message link
                    msg_ts = msg['ts'].replace('.', '')
                    link = f"{self.workspace_url}/{channel_id}/p{msg_ts}"
                    
                    messages.append({
                        'source': 'slack',
                        'channel': channel_id,
                        'channel_name': channel_name,
                        'author': author,
                        'text': msg.get('text', ''),
                        'timestamp': datetime.fromtimestamp(float(msg['ts'])).isoformat(),
                        'link': link
                    })
                
                # Check if there are more messages
                if not response['has_more']:
                    break
                cursor = response['response_metadata']['next_cursor']
                
        except SlackApiError as e:
            logger.error(f"Slack API error for channel {channel_id}: {e.response['error']}")
            raise
        
        return messages
    
    def _get_user_name(self, user_id):
        """Get user's display name or real name."""
        try:
            response = self.client.users_info(user=user_id)
            user = response['user']
            return user.get('profile', {}).get('display_name') or user.get('real_name', user_id)
        except SlackApiError:
            return user_id

