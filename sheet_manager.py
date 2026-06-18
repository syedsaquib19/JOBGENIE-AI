import os
import glob
import traceback
import gspread
from google.oauth2.service_account import Credentials

def get_gspread_client():
    """
    Tries to authenticate and return a gspread client using either:
    1. A Service Account file ('credentials.json')
    2. An OAuth Client Secret file ('client_secret_*.json')
    """
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    # 1. Try Service Account credentials.json
    service_account_path = "credentials.json"
    if os.path.exists(service_account_path):
        creds = Credentials.from_service_account_file(service_account_path, scopes=scopes)
        return gspread.authorize(creds)
        
    # 2. Try OAuth Client Secret JSON (e.g. client_secret_*.json)
    client_secrets = glob.glob("client_secret_*.json")
    if client_secrets:
        secret_path = client_secrets[0]
        return gspread.oauth(
            credentials_filename=secret_path,
            authorized_user_filename="authorized_user.json"
        )
        
    raise FileNotFoundError(
        "Could not find any Google Sheets credential file. "
        "Please provide either a Service Account 'credentials.json' or an OAuth Client Secret 'client_secret_*.json'."
    )

def append_to_google_sheet(sheet_id, sheet_data):
    """
    Appends a new row to the Google Sheet with the processed application data.
    Row order: | Job Title | Match Score | Interview Prep Topics | Acceptance Chance | Application Status |
    """
    try:
        # Get gspread client dynamically
        client = get_gspread_client()
        
        # Open the sheet by ID
        sheet = client.open_by_key(sheet_id)
        worksheet = sheet.get_worksheet(0)
        
        # Prepare row data
        topics = sheet_data.get("interview_prep_topics", [])
        if isinstance(topics, list):
            topics_str = ", ".join(topics)
        else:
            topics_str = str(topics)
            
        row = [
            sheet_data.get("job_title", "Unknown"),
            sheet_data.get("match_score", 0),
            topics_str,
            f"{sheet_data.get('acceptance_chance', 0)}%",
            sheet_data.get("application_status", "Applied")
        ]
        
        # Append row to sheet
        worksheet.append_row(row)
        print("   📊 Google Sheet updated successfully!")
        return True
    except Exception as e:
        print("\n   ❌ Failed to update Google Sheet!")
        print("   " + "="*60)
        print("   FULL EXCEPTION DETAIL:")
        print("   " + "-"*60)
        # Format the traceback and print it with indentation
        tb_lines = traceback.format_exc().splitlines()
        for line in tb_lines:
            print(f"      {line}")
        print("   " + "="*60)
        
        # Extract specific suggestions based on exception content
        err_msg = str(e)
        if "403" in err_msg and "disabled" in err_msg.lower():
            print("\n   💡 ACTION REQUIRED: Google Sheets API is disabled in your Google Cloud Project console.")
            print("      To fix this, please follow these steps:")
            print("      1. Open the following URL in your web browser:")
            print("         👉 https://console.developers.google.com/apis/api/sheets.googleapis.com/overview?project=426264611341")
            print("      2. Log in with your Google Developer account.")
            print("      3. Click the 'ENABLE' button to activate the Google Sheets API for this project.")
            print("      4. (Recommended) Also enable the Google Drive API at:")
            print("         👉 https://console.developers.google.com/apis/api/drive.googleapis.com/overview?project=426264611341\n")
        elif "PermissionError" in type(e).__name__ or "APIError" in type(e).__name__ and "403" in err_msg:
            print("\n   💡 ACTION REQUIRED: Google Sheets Access Denied (Permission Error).")
            print("      If using a Service Account: Make sure you have shared the Google Sheet with Editor permission to your Service Account email.")
            print("      If using OAuth: Make sure the Google account you authenticated with has Access/Editor permissions on the Sheet ID:\n")
            print(f"      Google Sheet URL: https://docs.google.com/spreadsheets/d/{sheet_id}/edit\n")
            
        return False
