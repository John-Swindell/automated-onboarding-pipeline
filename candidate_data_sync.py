import pandas as pd
import requests
import os
import math
from dotenv import load_dotenv

load_dotenv()

AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")
TABLE_ID = os.getenv("CANDIDATES_TABLE_ID")
CSV_FILE = 'candidates_export.csv'

URL = f"https://api.airtable.com/v0/{BASE_ID}/{TABLE_ID}"
HEADERS = {"Authorization": f"Bearer {AIRTABLE_API_KEY}", "Content-Type": "application/json"}

# Rank statuses to determine flow direction
STATUS_HIERARCHY = {
    'Applied': 1,
    'Interviewing': 5,
    'Offer Sent': 10,
    'Signed': 15,
    'Onboarding': 20,
    'Rejected': 99
}


def is_status_upgrade(current_status, new_status):
    """
    Returns True only if the new status represents forward progress.
    Prevents an import file from resetting a candidate who is already 'Signed' back to 'Applied'.
    """
    if not current_status: return True
    current_rank = STATUS_HIERARCHY.get(current_status, 0)
    new_rank = STATUS_HIERARCHY.get(new_status, 0)
    return new_rank > current_rank


def sync_data():
    print("Loading CSV Data...")
    df = pd.read_csv(CSV_FILE)
    df = df.fillna('')

    # Fetch existing DB records to check for duplicates/conflicts
    print("Fetching existing database records...")
    existing_records = {}
    # (Implementation of fetch_all_records logic hidden for brevity)
    # Returns: {'email@domain.com': {'id': 'rec123', 'fields': {...}}}

    to_create = []
    to_update = []

    for _, row in df.iterrows():
        email = str(row['Email']).lower().strip()
        new_data = {
            "Name": row['Name'],
            "Status": row['Status'],
            "Role": row['Role'],
            "Assessment_Score": float(row['Score']) if row['Score'] != '' else None
        }

        # Remove empty fields
        new_data = {k: v for k, v in new_data.items() if v}

        if email in existing_records:
            # --- CONFLICT RESOLUTION ---
            record = existing_records[email]
            updates = {}

            # 1. Protect Status (Only allow upgrades)
            if is_status_upgrade(record['fields'].get('Status'), new_data.get('Status')):
                updates['Status'] = new_data['Status']

            # 2. Protect Manual Fields (Only update if currently empty)
            if 'Role' in new_data and 'Role' not in record['fields']:
                updates['Role'] = new_data['Role']

            # 3. Always Update Machine Data (Scores)
            if 'Assessment_Score' in new_data:
                updates['Assessment_Score'] = new_data['Assessment_Score']

            if updates:
                to_update.append({"id": record['id'], "fields": updates})
        else:
            # New Candidate
            to_create.append({"fields": new_data})

    print(f"Sync Analysis: {len(to_create)} new records, {len(to_update)} updates.")

    # Batch operations would be called here...
    # batch_push(to_create, 'post')
    # batch_push(to_update, 'patch')


if __name__ == "__main__":
    sync_data()