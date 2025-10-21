"""Gmail agent for fetching emails (optional)."""
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
import base64
from email.mime.text import MIMEText
from utils.logger import get_logger

logger = get_logger('gmail_agent')

# Scopes required for Gmail
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

class GmailAgent:
    """Agent to fetch emails from Gmail."""
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Gmail agent.
        
        Args:
            credentials_file: Path to Google OAuth credentials file
            token_file: Path to store/load OAuth token
        """
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google OAuth."""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        
        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing Gmail credentials...")
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    logger.warning(f"Credentials file not found: {self.credentials_file}")
                    return
                
                logger.info("Starting Gmail OAuth flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
            logger.info("Gmail credentials saved")
        
        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("Gmail API authenticated")
    
    def fetch_emails(self, labels=None, since_timestamp=None):
        """
        Fetch emails from Gmail based on labels.
        
        Args:
            labels: List of label names to filter by
            since_timestamp: Unix timestamp to fetch emails after
        
        Returns:
            List of email dictionaries with structure:
            [{source, subject, from, body, timestamp, link}]
        """
        if not self.service:
            logger.warning("Gmail not authenticated, skipping")
            return []
        
        if since_timestamp is None:
            since_timestamp = (datetime.now() - timedelta(hours=24)).timestamp()
        
        # Build query
        query_parts = []
        if labels:
            query_parts.extend([f"label:{label}" for label in labels])
        
        # Add date filter
        after_date = datetime.fromtimestamp(since_timestamp).strftime('%Y/%m/%d')
        query_parts.append(f"after:{after_date}")
        
        query = ' '.join(query_parts)
        
        all_emails = []
        
        try:
            # Fetch message IDs
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=50
            ).execute()
            
            messages = results.get('messages', [])
            
            for msg in messages:
                try:
                    email_data = self._fetch_email_details(msg['id'])
                    if email_data:
                        all_emails.append(email_data)
                except Exception as e:
                    logger.error(f"Failed to fetch email {msg['id']}: {str(e)}")
            
            logger.info(f"Total Gmail messages fetched: {len(all_emails)}")
            
        except HttpError as e:
            logger.error(f"Gmail API error: {str(e)}")
        
        return all_emails
    
    def _fetch_email_details(self, msg_id):
        """Fetch details for a single email."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()
            
            headers = message['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            from_addr = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
            date_str = next((h['value'] for h in headers if h['name'] == 'Date'), '')
            
            # Extract body
            body = self._extract_email_body(message['payload'])
            
            # Build link
            link = f"https://mail.google.com/mail/u/0/#inbox/{msg_id}"
            
            return {
                'source': 'gmail',
                'subject': subject,
                'from': from_addr,
                'body': body[:1000],  # Limit body length
                'timestamp': date_str,
                'link': link
            }
            
        except HttpError as e:
            logger.error(f"Failed to fetch email details: {str(e)}")
            return None
    
    def _extract_email_body(self, payload):
        """Extract email body from payload."""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
        elif 'body' in payload and 'data' in payload['body']:
            return base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        
        return ''

