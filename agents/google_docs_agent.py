"""Google Docs agent for fetching document content."""
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import os
from utils.logger import get_logger

logger = get_logger('google_docs_agent')

# Scopes required for Google Docs
SCOPES = ['https://www.googleapis.com/auth/documents.readonly']

class GoogleDocsAgent:
    """Agent to fetch content from Google Docs."""
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Google Docs agent.
        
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
                logger.info("Refreshing Google credentials...")
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    logger.error(f"Credentials file not found: {self.credentials_file}")
                    logger.error("Please download OAuth credentials from Google Cloud Console")
                    raise FileNotFoundError(f"Missing {self.credentials_file}")
                
                logger.info("Starting OAuth flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save credentials
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
            logger.info("Google credentials saved")
        
        self.service = build('docs', 'v1', credentials=creds)
        logger.info("Google Docs API authenticated")
    
    def fetch_doc_content(self, doc_ids, since_timestamp=None):
        """
        Fetch content from specified Google Docs.
        
        Args:
            doc_ids: List of document IDs to fetch
            since_timestamp: Timestamp to filter by (Note: Google Docs API doesn't 
                           support timestamp filtering, so we fetch all)
        
        Returns:
            List of document dictionaries with structure:
            [{source, doc_id, doc_title, content, timestamp, link}]
        """
        all_docs = []
        
        for doc_id in doc_ids:
            try:
                doc_data = self._fetch_single_doc(doc_id)
                if doc_data:
                    all_docs.append(doc_data)
                    logger.info(f"Fetched document: {doc_data['doc_title']}")
            except Exception as e:
                logger.error(f"Failed to fetch document {doc_id}: {str(e)}")
                # Continue with other documents
        
        logger.info(f"Total Google Docs fetched: {len(all_docs)}")
        return all_docs
    
    def _fetch_single_doc(self, doc_id):
        """Fetch a single document's content."""
        try:
            # Fetch document
            document = self.service.documents().get(documentId=doc_id).execute()
            
            doc_title = document.get('title', 'Untitled')
            content = self._extract_text_from_doc(document)
            
            # Build document link
            link = f"https://docs.google.com/document/d/{doc_id}/edit"
            
            return {
                'source': 'google_docs',
                'doc_id': doc_id,
                'doc_title': doc_title,
                'content': content,
                'timestamp': datetime.now().isoformat(),  # Current time as proxy
                'link': link
            }
            
        except HttpError as e:
            if e.resp.status == 404:
                logger.error(f"Document not found: {doc_id}")
            elif e.resp.status == 403:
                logger.error(f"Permission denied for document: {doc_id}")
            else:
                logger.error(f"HTTP error {e.resp.status} for document {doc_id}")
            raise
    
    def _extract_text_from_doc(self, document):
        """Extract plain text from document structure."""
        content_parts = []
        
        for element in document.get('body', {}).get('content', []):
            if 'paragraph' in element:
                paragraph = element['paragraph']
                paragraph_text = []
                
                for text_element in paragraph.get('elements', []):
                    if 'textRun' in text_element:
                        text_content = text_element['textRun'].get('content', '')
                        paragraph_text.append(text_content)
                
                if paragraph_text:
                    content_parts.append(''.join(paragraph_text).strip())
            
            elif 'table' in element:
                # Simple table extraction
                table = element['table']
                for row in table.get('tableRows', []):
                    row_text = []
                    for cell in row.get('tableCells', []):
                        cell_text = []
                        for cell_element in cell.get('content', []):
                            if 'paragraph' in cell_element:
                                for text_element in cell_element['paragraph'].get('elements', []):
                                    if 'textRun' in text_element:
                                        cell_text.append(text_element['textRun'].get('content', ''))
                        row_text.append(''.join(cell_text).strip())
                    content_parts.append(' | '.join(row_text))
        
        return '\n\n'.join(content_parts)

