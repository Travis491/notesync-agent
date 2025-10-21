"""Roadmap-specific Google Sheets agent for feature tracking."""
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
from utils.logger import get_logger

logger = get_logger('roadmap_sheets_agent')

# Scopes required for Google Sheets
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

class RoadmapSheetsAgent:
    """Agent to update roadmap tracking sheet with feature-specific updates."""
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Roadmap Sheets agent.
        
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
    
    def get_monday_of_week(self, date=None):
        """Get the Monday of the current week in MM/DD/YYYY format."""
        if date is None:
            date = datetime.now()
        
        # Calculate days since Monday (0 = Monday, 6 = Sunday)
        days_since_monday = date.weekday()
        monday = date - timedelta(days=days_since_monday)
        return monday.strftime('%m/%d/%Y')
    
    def get_next_steps_column_name(self):
        """Get the current week's 'Next Steps' column name."""
        monday = self.get_monday_of_week()
        return f"Next Steps Week of {monday}"
    
    def ensure_roadmap_structure(self, sheet_id):
        """Ensure the sheet has the roadmap column structure."""
        try:
            # Check current headers
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='Sheet1!A1:Z1'
            ).execute()
            
            current_headers = result.get('values', [[]])[0] if result.get('values') else []
            
            # Required base headers
            base_headers = ['Feature Name', 'Pages', 'Project Doc', 'Epic', 'Start Date', 'End Date']
            
            # Check if base headers exist
            if not current_headers or current_headers[:6] != base_headers:
                logger.info("Setting up roadmap column headers...")
                
                # Get current week's Next Steps column
                next_steps_col = self.get_next_steps_column_name()
                headers = base_headers + [next_steps_col]
                
                body = {'values': [headers]}
                self.service.spreadsheets().values().update(
                    spreadsheetId=sheet_id,
                    range='Sheet1!A1:G1',
                    valueInputOption='RAW',
                    body=body
                ).execute()
                
                # Format header
                self._format_header(sheet_id)
                logger.info("Roadmap headers created")
            else:
                # Check if we need to add this week's column
                next_steps_col = self.get_next_steps_column_name()
                if next_steps_col not in current_headers:
                    # Find the next available column
                    col_index = len(current_headers)
                    col_letter = self._get_column_letter(col_index)
                    
                    logger.info(f"Adding new weekly column: {next_steps_col}")
                    body = {'values': [[next_steps_col]]}
                    self.service.spreadsheets().values().update(
                        spreadsheetId=sheet_id,
                        range=f'Sheet1!{col_letter}1',
                        valueInputOption='RAW',
                        body=body
                    ).execute()
            
        except HttpError as e:
            logger.error(f"Failed to ensure roadmap structure: {str(e)}")
            raise
    
    def _get_column_letter(self, index):
        """Convert column index to letter (0->A, 1->B, etc.)."""
        letter = ''
        while index >= 0:
            letter = chr(index % 26 + 65) + letter
            index = index // 26 - 1
        return letter
    
    def get_feature_rows(self, sheet_id):
        """Get all feature rows with their row numbers."""
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='Sheet1!A:A'  # Get all Feature Names
            ).execute()
            
            values = result.get('values', [])
            
            # Build dictionary of feature_name -> row_number (1-indexed)
            feature_rows = {}
            for i, row in enumerate(values[1:], start=2):  # Skip header, start at row 2
                if row and row[0]:  # If there's a feature name
                    feature_rows[row[0].strip()] = i
            
            logger.info(f"Found {len(feature_rows)} features in sheet")
            return feature_rows
            
        except HttpError as e:
            logger.error(f"Failed to get feature rows: {str(e)}")
            return {}
    
    def get_column_index(self, sheet_id, column_name):
        """Get the column index for a given column name."""
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range='Sheet1!1:1'
            ).execute()
            
            headers = result.get('values', [[]])[0] if result.get('values') else []
            
            try:
                return headers.index(column_name)
            except ValueError:
                logger.warning(f"Column '{column_name}' not found in headers")
                return None
                
        except HttpError as e:
            logger.error(f"Failed to get column index: {str(e)}")
            return None
    
    def update_feature_next_steps(self, sheet_id, feature_updates):
        """
        Update Next Steps column for specific features.
        
        Args:
            sheet_id: Google Sheet ID
            feature_updates: Dict of {feature_name: update_text}
        
        Returns:
            Number of features updated
        """
        if not feature_updates:
            logger.info("No feature updates to write")
            return 0
        
        try:
            # Ensure structure and get current week's column
            self.ensure_roadmap_structure(sheet_id)
            next_steps_col = self.get_next_steps_column_name()
            
            # Get feature rows
            feature_rows = self.get_feature_rows(sheet_id)
            
            # Get Next Steps column index
            col_index = self.get_column_index(sheet_id, next_steps_col)
            if col_index is None:
                logger.error(f"Could not find '{next_steps_col}' column")
                return 0
            
            col_letter = self._get_column_letter(col_index)
            
            # Update each feature
            updates_made = 0
            for feature_name, update_text in feature_updates.items():
                if feature_name not in feature_rows:
                    logger.warning(f"Feature '{feature_name}' not found in sheet - skipping")
                    continue
                
                row_num = feature_rows[feature_name]
                cell_range = f'Sheet1!{col_letter}{row_num}'
                
                # Get existing content
                try:
                    result = self.service.spreadsheets().values().get(
                        spreadsheetId=sheet_id,
                        range=cell_range
                    ).execute()
                    
                    existing_content = result.get('values', [['']])[0][0] if result.get('values') else ''
                except:
                    existing_content = ''
                
                # Append new update with date
                today = datetime.now().strftime('%m/%d')
                new_update = f"({today}) {update_text}"
                
                if existing_content:
                    updated_content = f"{existing_content}\n{new_update}"
                else:
                    updated_content = new_update
                
                # Write back
                body = {'values': [[updated_content]]}
                self.service.spreadsheets().values().update(
                    spreadsheetId=sheet_id,
                    range=cell_range,
                    valueInputOption='RAW',
                    body=body
                ).execute()
                
                updates_made += 1
                logger.info(f"Updated '{feature_name}' in row {row_num}")
            
            logger.info(f"Successfully updated {updates_made} features")
            return updates_made
            
        except HttpError as e:
            logger.error(f"Failed to update feature next steps: {str(e)}")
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

