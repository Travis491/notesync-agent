"""Google Sheets agent for writing summarized data."""
from datetime import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
from utils.logger import get_logger

logger = get_logger('sheets_agent')

# Scopes required for Google Sheets
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

class SheetsAgent:
    """Agent to write data to Google Sheets."""
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Sheets agent.
        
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
                logger.info("Refreshing Google Sheets credentials...")
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    logger.error(f"Credentials file not found: {self.credentials_file}")
                    raise FileNotFoundError(f"Missing {self.credentials_file}")
                
                logger.info("Starting Sheets OAuth flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
            logger.info("Google Sheets credentials saved")
        
        self.service = build('sheets', 'v4', credentials=creds)
        logger.info("Google Sheets API authenticated")
    
    def write_to_sheet(self, sheet_id, rows):
        """
        Write rows to Google Sheet.
        
        Args:
            sheet_id: Google Sheet ID
            rows: List of row dictionaries with keys:
                  [date, source, summary, action_items, owner, priority, link]
        
        Returns:
            Number of rows written
        """
        if not rows:
            logger.info("No rows to write")
            return 0
        
        try:
            # Ensure header exists
            self._ensure_header(sheet_id)
            
            # Convert rows to values
            values = []
            for row in rows:
                values.append([
                    row.get('date', ''),
                    row.get('source', ''),
                    row.get('summary', ''),
                    row.get('action_items', ''),
                    row.get('owner', ''),
                    row.get('priority', ''),
                    row.get('link', '')
                ])
            
            # Append rows
            body = {'values': values}
            result = self.service.spreadsheets().values().append(
                spreadsheetId=sheet_id,
                range='Sheet1!A:G',
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()
            
            rows_written = result.get('updates', {}).get('updatedRows', 0)
            logger.info(f"Wrote {rows_written} rows to sheet {sheet_id}")
            
            return rows_written
            
        except HttpError as e:
            if e.resp.status == 404:
                logger.error(f"Sheet not found: {sheet_id}")
            elif e.resp.status == 403:
                logger.error(f"Permission denied for sheet: {sheet_id}")
            else:
                logger.error(f"HTTP error {e.resp.status}: {str(e)}")
            raise
    
    def _ensure_header(self, sheet_id):
        """Ensure the sheet has a header row."""
        try:
            # Check if sheet is empty
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='Sheet1!A1:G1'
            ).execute()
            
            values = result.get('values', [])
            
            # If no header, create one
            if not values:
                header = [['Date', 'Source', 'Summary', 'Action Items', 'Owner', 'Priority', 'Link']]
                body = {'values': header}
                
                self.service.spreadsheets().values().update(
                    spreadsheetId=sheet_id,
                    range='Sheet1!A1:G1',
                    valueInputOption='RAW',
                    body=body
                ).execute()
                
                # Format header
                self._format_header(sheet_id)
                
                logger.info("Created header row in sheet")
            
        except HttpError as e:
            logger.error(f"Failed to ensure header: {str(e)}")
            raise
    
    def _format_header(self, sheet_id):
        """Apply formatting to header row."""
        try:
            requests = [
                {
                    'repeatCell': {
                        'range': {
                            'sheetId': 0,
                            'startRowIndex': 0,
                            'endRowIndex': 1
                        },
                        'cell': {
                            'userEnteredFormat': {
                                'backgroundColor': {
                                    'red': 0.2,
                                    'green': 0.2,
                                    'blue': 0.2
                                },
                                'textFormat': {
                                    'foregroundColor': {
                                        'red': 1.0,
                                        'green': 1.0,
                                        'blue': 1.0
                                    },
                                    'bold': True
                                }
                            }
                        },
                        'fields': 'userEnteredFormat(backgroundColor,textFormat)'
                    }
                },
                {
                    'updateSheetProperties': {
                        'properties': {
                            'sheetId': 0,
                            'gridProperties': {
                                'frozenRowCount': 1
                            }
                        },
                        'fields': 'gridProperties.frozenRowCount'
                    }
                }
            ]
            
            body = {'requests': requests}
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=sheet_id,
                body=body
            ).execute()
            
        except HttpError as e:
            logger.warning(f"Failed to format header: {str(e)}")

