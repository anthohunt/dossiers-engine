#!/usr/bin/env python3
"""Authorise the projector with Google (once, on a machine with a web browser).

  authorize.py client_secret.json

client_secret.json: an OAuth client of type "Desktop app", created in the Google Cloud console with the Google Tasks
and Google Calendar APIs enabled. Writes the token to $DOSSIERS_GOOGLE_TOKEN (default
~/.config/dossiers-engine/token.json), readable by you only (chmod 600).
Scopes requested: Google Tasks, and Calendar events only (no access to calendar settings or sharing).
Never commit either file.
"""
import argparse
import os
import sys

SCOPES = ["https://www.googleapis.com/auth/tasks", "https://www.googleapis.com/auth/calendar.events"]
TOKEN = os.environ.get("DOSSIERS_GOOGLE_TOKEN", os.path.expanduser("~/.config/dossiers-engine/token.json"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("client_secret", help="OAuth client file downloaded from the Google Cloud console")
    a = ap.parse_args()
    from google_auth_oauthlib.flow import InstalledAppFlow
    creds = InstalledAppFlow.from_client_secrets_file(a.client_secret, SCOPES).run_local_server(port=0)
    os.makedirs(os.path.dirname(TOKEN), exist_ok=True)
    with open(TOKEN, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    os.chmod(TOKEN, 0o600)
    print("token written:", TOKEN)
    return 0


if __name__ == "__main__":
    sys.exit(main())
