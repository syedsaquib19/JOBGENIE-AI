import sys
import os
import glob
import traceback
import gspread

# Ensure terminal output supports UTF-8
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from sheet_manager import get_gspread_client

def test_google_sheet():
    sheet_id = "1zhIAh5s0mcVmvTqIj4VRrkMZotrPqvT0utyfLdDmR6I"
    print("=" * 60)
    print("DIAGNOSTIC TEST: GOOGLE SHEETS CONNECTION")
    print("=" * 60)
    
    # 1. Check directories and credential files
    print("Checking workspace files...")
    client_secrets = glob.glob("client_secret_*.json")
    print(f"  Service account file 'credentials.json' exists: {os.path.exists('credentials.json')}")
    print(f"  OAuth Client Secret files found: {client_secrets}")
    print(f"  Authorized user file 'authorized_user.json' exists: {os.path.exists('authorized_user.json')}")
    
    # 2. Attempt Authentication
    try:
        print("\n[Step 1] Attempting authentication...")
        client = get_gspread_client()
        print("  ✅ Authentication successful!")
    except Exception as e:
        print("  ❌ Authentication failed!")
        print("-" * 60)
        traceback.print_exc()
        print("-" * 60)
        return

    # 3. Attempt to Open the Google Sheet
    try:
        print(f"\n[Step 2] Attempting to open Google Sheet by ID: {sheet_id}...")
        sheet = client.open_by_key(sheet_id)
        print(f"  ✅ Successfully opened sheet: '{sheet.title}'")
    except Exception as e:
        print("  ❌ Failed to open Google Sheet!")
        print("-" * 60)
        traceback.print_exc()
        print("-" * 60)
        print("\n💡 Troubleshooting tips:")
        print("1. If using a Service Account: Make sure you shared the Google Sheet with the Service Account email.")
        print("2. If using OAuth: Make sure your logged-in Google account has Access (Viewer/Editor) permissions to this sheet.")
        return

    # 4. Attempt to Access Worksheet and Read Rows
    try:
        print("\n[Step 3] Accessing the first worksheet...")
        worksheet = sheet.get_worksheet(0)
        print(f"  ✅ Successfully accessed worksheet: '{worksheet.title}'")
        
        print("\n[Step 4] Checking existing data...")
        rows = worksheet.get_all_values()
        print(f"  ✅ Read successful! Found {len(rows)} rows of data.")
        if rows:
            print(f"  Header row: {rows[0]}")
    except Exception as e:
        print("  ❌ Failed to access worksheet or read data!")
        print("-" * 60)
        traceback.print_exc()
        print("-" * 60)

if __name__ == "__main__":
    test_google_sheet()
