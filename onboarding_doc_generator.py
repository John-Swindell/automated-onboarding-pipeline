import os
import time
import requests
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from dotenv import load_dotenv

load_dotenv()

# --- CONFIGURATION ---
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")
TABLE_ID = os.getenv("AIRTABLE_TABLE_ID")
ROOT_FOLDER_ID = os.getenv("DRIVE_ROOT_FOLDER_ID")
SCOPES = ['https://www.googleapis.com/auth/documents', 'https://www.googleapis.com/auth/drive']


def get_google_service(service_name, version):
    """Handles OAuth 2.0 flow for Google APIs."""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build(service_name, version, credentials=creds)


def create_templated_doc(docs_service, drive_service, title, folder_id):
    """
    Creates a Doc and uses batchUpdate for atomic writes.
    Note: In production, content is synthesized via OpenAI API before insertion.
    """
    # 1. Create blank doc
    doc = docs_service.documents().create(body={'title': title}).execute()
    doc_id = doc.get('documentId')

    # 2. Move to correct folder
    file = drive_service.files().get(fileId=doc_id, fields='parents').execute()
    previous_parents = ",".join(file.get('parents'))
    drive_service.files().update(fileId=doc_id, addParents=folder_id,
                                 removeParents=previous_parents).execute()

    # 3. Construct Content (Batch Requests)
    requests_body = [
        {'insertText': {'text': f"{title}\n\n", 'location': {'index': 1}}},
        {'updateParagraphStyle': {
            'range': {'startIndex': 1, 'endIndex': 1 + len(title)},
            'paragraphStyle': {'namedStyleType': 'HEADING_1'},
            'fields': 'namedStyleType'
        }}
    ]

    docs_service.documents().batchUpdate(documentId=doc_id, body={'requests': requests_body}).execute()
    return f"https://docs.google.com/document/d/{doc_id}/edit"


if __name__ == "__main__":
    print("Starting Document Generator...")
    # Main loop logic redacted for brevity