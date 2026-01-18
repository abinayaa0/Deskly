from __future__ import print_function
import os.path
import pickle
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

# If modifying these scopes, delete the file token.pickle.
SCOPES = ['https://mail.google.com/']

class EmailTool:
    def __init__(self):
        self.creds = None
        # Path specific to the user's environment structure
        self.credentials_path = os.path.join(os.path.dirname(__file__), '..', 'credentials.json')
        self.token_path = os.path.join(os.path.dirname(__file__), '..', 'token.pickle')

    def _get_service(self):
        """Shows basic usage of the Gmail API.
        Lists the user's Gmail labels.
        """
        creds = None
        # The file token.pickle stores the user's access and refresh tokens, and is
        # created automatically when the authorization flow completes for the first
        # time.
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(f"Could not find credentials.json at {self.credentials_path}. Please ensure it is in `src/`.")
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Save the credentials for the next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)

        self.creds = creds
        return build('gmail', 'v1', credentials=creds)

    def read_emails(self, num_emails: int = 5, count: int = None, limit: int = None, inbox: str = None, label: str = None, **kwargs) -> str:
        """
        Read recent emails using Gmail API.
        """
        # Handle parameter aliases from LLM hallucinations
        if count is not None:
            num_emails = count
        elif limit is not None:
            num_emails = limit
            
        # Normalize inbox/label (future proofing, mainly to prevent errors for now)
        if inbox:
            label = inbox.lower()
            
        # Default to standard INBOX if not specified or loosely specified as primary
        target_label = ['INBOX']
        if label and label.lower() not in ['primary', 'inbox']:
            # In the future we can support actual label IDs here
            # For now, we stick to INBOX but don't crash
            pass
            
        try:
            service = self._get_service()
            
            # Call the Gmail API
            results = service.users().messages().list(userId='me', labelIds=target_label, maxResults=num_emails).execute()
            messages = results.get('messages', [])

            if not messages:
                return "No new messages found."

            result_str = f"Found {len(messages)} recent emails:\n\n"
            
            for i, message in enumerate(messages):
                msg = service.users().messages().get(userId='me', id=message['id']).execute()
                
                headers = msg['payload']['headers']
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
                snippet = msg.get('snippet', '')
                
                result_str += f"{i+1}. From: {sender}\n"
                result_str += f"   Subject: {subject}\n"
                result_str += f"   Snippet: {snippet}\n\n"

            return result_str

        except Exception as e:
            return f"Error reading emails: {e}"

    def send_email(self, to: str, subject: str, body: str) -> str:
        """
        Send email using Gmail API.
        """
        try:
            service = self._get_service()
            
            message = MIMEText(body)
            message['to'] = to
            message['from'] = 'me'
            message['subject'] = subject
            
            # Encode the message (Base64url)
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            body = {'raw': raw_message}
            
            sent_message = service.users().messages().send(userId='me', body=body).execute()
            
            return f"Email sent successfully! Message Id: {sent_message['id']}"

        except Exception as e:
            return f"Error sending email: {e}"

    def search_emails(self, query: str, max_results: int = 5) -> str:
        """
        Search for emails matching a query string.
        """
        try:
            service = self._get_service()
            
            # Call the Gmail API
            results = service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
            messages = results.get('messages', [])

            if not messages:
                return "No emails found matching that query."

            result_str = f"Found {len(messages)} emails matching '{query}':\n\n"
            
            for i, message in enumerate(messages):
                msg = service.users().messages().get(userId='me', id=message['id']).execute()
                
                headers = msg['payload']['headers']
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
                snippet = msg.get('snippet', '')
                
                result_str += f"{i+1}. From: {sender}\n"
                result_str += f"   Subject: {subject}\n"
                result_str += f"   Snippet: {snippet}\n\n"

            return result_str

        except Exception as e:
            return f"Error searching emails: {e}"
