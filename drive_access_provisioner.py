import os
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()

# Configuration
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")
TABLE_ID = os.getenv("CANDIDATES_TABLE_ID")
ONBOARDING_FOLDER_ID = os.getenv("ONBOARDING_FOLDER_ID")

SCOPES = ['https://www.googleapis.com/auth/drive']

def get_drive_service():
    """Authenticates the Google Drive API client."""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('drive', 'v3', credentials=creds)

def get_unprovisioned_users():
    """
    Retrieves users from Airtable who are in the 'Active' stage
    but lack the 'Access Granted' flag.
    """
    url = f"https://api.airtable.com/v0/{BASE_ID}/{TABLE_ID}"
    headers = {"Authorization": f"Bearer {AIRTABLE_API_KEY}"}

    # Filter: Status is 'Onboarding' AND 'Access Granted' checkbox is unchecked (0)
    formula = "AND({Status}='Onboarding', {Access Granted}=0)"

    params = {
        'filterByFormula': formula,
        'fields[]': ['Email', 'Name']
    }

    response = requests.get(url, headers=headers, params=params)
    return response.json().get('records', [])

def update_provisioning_status(record_id):
    """Updates the database record to indicate access has been granted."""
    url = f"https://api.airtable.com/v0/{BASE_ID}/{TABLE_ID}"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "records": [{"id": record_id, "fields": {"Access Granted": True}}]
    }
    requests.patch(url, json=payload, headers=headers)

def grant_folder_access(service, folder_id, email):
    """Adds the user as a Viewer (reader) to the specified Google Drive folder."""
    try:
        permission = {
            'type': 'user',
            'role': 'reader',
            'emailAddress': email
        }
        service.permissions().create(
            fileId=folder_id,
            body=permission,
            sendNotificationEmail=True,
            emailMessage="You have been granted access to the onboarding materials."
        ).execute()
        print(f"Access granted: {email}")
        return True
    except Exception as e:
        print(f"Error granting access to {email}: {e}")
        return False

if __name__ == "__main__":
    print("Starting access provisioning...")
    drive_service = get_drive_service()

    users = get_unprovisioned_users()
    print(f"Found {len(users)} users requiring access.")

    for user in users:
        email = user['fields'].get('Email')
        record_id = user['id']

        if email:
            success = grant_folder_access(drive_service, ONBOARDING_FOLDER_ID, email)
            if success:
                update_provisioning_status(record_id)
        else:
            print(f"Skipping record {record_id}: Missing email address.")

    print("Provisioning complete.")