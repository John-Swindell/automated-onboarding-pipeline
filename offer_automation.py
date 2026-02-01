import os
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from docusign_esign import ApiClient, EnvelopesApi, EnvelopeDefinition, TemplateRole, Tabs, Text
from dotenv import load_dotenv

load_dotenv()

# --- CONFIGURATION ---
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
AIRTABLE_API_KEY = os.getenv("AIRTABLE_API_KEY")
BASE_ID = os.getenv("AIRTABLE_BASE_ID")
OFFER_TABLE_ID = os.getenv("OFFER_TABLE_ID")

# DocuSign Config
DS_ACCOUNT_ID = os.getenv("DS_ACCOUNT_ID")
DS_TEMPLATE_ID = os.getenv("DS_TEMPLATE_ID")
DS_CLIENT_ID = os.getenv("DS_CLIENT_ID")
DS_USER_ID = os.getenv("DS_USER_ID")
DS_KEY_PATH = "private_key.pem"
DS_AUTH_SERVER = "account.docusign.com"


# --- EMAIL TEMPLATE ---
def get_welcome_email_html(first_name):
    return f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <h2>Congratulations, {first_name}!</h2>
            <p>We are excited to offer you a position at our company.</p>
            <p><b>Next Steps:</b></p>
            <ul>
                <li>Look for an email from DocuSign containing your offer letter.</li>
                <li>Review our Onboarding Wiki (Link provided after signing).</li>
            </ul>
            <p>We look forward to building with you.</p>
        </body>
    </html>
    """


# --- DOCUSIGN LOGIC ---
def get_docusign_api():
    """Authenticates using JWT Grant."""
    api_client = ApiClient()
    api_client.set_base_path(DS_AUTH_SERVER)
    api_client.set_oauth_host_name(DS_AUTH_SERVER)

    with open(DS_KEY_PATH, "r") as key_file:
        private_key = key_file.read().encode("ascii")

    token_response = api_client.request_jwt_user_token(
        client_id=DS_CLIENT_ID,
        user_id=DS_USER_ID,
        oauth_host_name=DS_AUTH_SERVER,
        private_key_bytes=private_key,
        expires_in=3600,
        scopes=["signature", "impersonation"]
    )

    api_client.host = "https://na4.docusign.net/restapi"
    api_client.set_default_header("Authorization", f"Bearer {token_response.access_token}")
    return EnvelopesApi(api_client)


def send_offer_envelope(api_instance, name, email, role, start_date):
    """Creates an envelope from a template and injects dynamic data into tabs."""

    # Map Python variables to DocuSign Template Tabs
    text_tabs = [
        Text(tab_label="CandidateName", value=name),
        Text(tab_label="RoleTitle", value=role),
        Text(tab_label="StartDate", value=start_date),
        Text(tab_label="EffectiveDate", value=datetime.date.today().strftime("%B %d, %Y"))
    ]

    signer = TemplateRole(
        email=email,
        name=name,
        role_name="Candidate",
        tabs=Tabs(text_tabs=text_tabs)
    )

    envelope_definition = EnvelopeDefinition(
        status="sent",
        template_id=DS_TEMPLATE_ID,
        template_roles=[signer]
    )

    result = api_instance.create_envelope(account_id=DS_ACCOUNT_ID, envelope_definition=envelope_definition)
    return result.envelope_id


# --- SMTP LOGIC ---
def send_email(to_email, name):
    msg = MIMEMultipart('alternative')
    msg['Subject'] = "Action Required: Your Offer Letter"
    msg['From'] = SMTP_USER
    msg['To'] = to_email

    html = get_welcome_email_html(name)
    msg.attach(MIMEText(html, 'html'))

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)


# --- MAIN WORKFLOW ---
def process_offers():
    ds_api = get_docusign_api()

    # Mock fetching records from Airtable
    # records = get_airtable_records(OFFER_TABLE_ID)...
    records = []

    for record in records:
        status = record['fields'].get('Status')

        if status == 'Queued':
            try:
                # 1. Send Contract
                env_id = send_offer_envelope(
                    ds_api,
                    record['fields']['Name'],
                    record['fields']['Email'],
                    record['fields']['Role'],
                    "2026-06-01"
                )

                # 2. Send Email
                send_email(record['fields']['Email'], record['fields']['Name'])

                # 3. Update Database
                print(f"Sent offer to {record['fields']['Name']} (Env: {env_id})")
                # update_airtable_status(record['id'], 'Sent', env_id)

            except Exception as e:
                print(f"Error processing {record['fields']['Name']}: {e}")


if __name__ == "__main__":
    process_offers()