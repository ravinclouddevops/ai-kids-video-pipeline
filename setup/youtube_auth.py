"""
One-time YouTube OAuth setup script.
Run this locally to get the refresh token for Lambda.

Prerequisites:
    pip install google-auth-oauthlib google-api-python-client

Usage:
    1. Download client_secret.json from Google Cloud Console
       (APIs & Services > Credentials > OAuth 2.0 Client > Download JSON)
    2. Place it in the same directory as this script
    3. Run: python youtube_auth.py
    4. Sign in and authorize in the browser
    5. Copy the printed values to Lambda environment variables
"""
import glob
from google_auth_oauthlib.flow import InstalledAppFlow

# Find client secret file
secret_files = glob.glob('client_secret*.json')
if not secret_files:
    print("ERROR: No client_secret*.json file found in current directory!")
    print("Download it from Google Cloud Console > APIs > Credentials > Download JSON")
    exit(1)

secret_file = secret_files[0]
print(f"Using: {secret_file}")

flow = InstalledAppFlow.from_client_secrets_file(
    secret_file,
    scopes=['https://www.googleapis.com/auth/youtube.upload']
)
credentials = flow.run_local_server(port=8080)

print()
print("=" * 60)
print("SUCCESS! Add these as Lambda environment variables:")
print("=" * 60)
print(f"")
print(f"YOUTUBE_CLIENT_ID={credentials.client_id}")
print(f"YOUTUBE_CLIENT_SECRET={credentials.client_secret}")
print(f"YOUTUBE_REFRESH_TOKEN={credentials.refresh_token}")
print()
print("=" * 60)
print()
print("IMPORTANT: If your Google app is in 'testing' mode,")
print("refresh tokens expire after 7 days. To avoid this,")
print("publish your app or re-run this script weekly.")
