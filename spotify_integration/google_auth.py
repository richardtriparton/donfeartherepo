"""Google OAuth 2.0 Authentication Handler."""

import os
import json
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from dotenv import load_dotenv


class GoogleAuth:
    """Handles Google OAuth 2.0 authentication flow."""

    # Scopes needed for Google Maps and Places API
    DEFAULT_SCOPES = [
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/userinfo.email",
        "openid",
    ]

    def __init__(self, scopes: list[str] | None = None):
        """Initialize authentication with optional custom scopes.

        Args:
            scopes: List of Google API scopes. Uses defaults if not provided.
        """
        load_dotenv()

        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        self.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8888/google/callback")
        self.scopes = scopes or self.DEFAULT_SCOPES
        self.token_file = Path(".google_token.json")

        self._validate_credentials()

    def _validate_credentials(self) -> None:
        """Validate that required credentials are set."""
        if not self.client_id or self.client_id == "your_google_client_id_here":
            raise ValueError(
                "GOOGLE_CLIENT_ID not set. Please configure your .env file. "
                "Get credentials at https://console.cloud.google.com/apis/credentials"
            )
        if not self.client_secret or self.client_secret == "your_google_client_secret_here":
            raise ValueError(
                "GOOGLE_CLIENT_SECRET not set. Please configure your .env file. "
                "Get credentials at https://console.cloud.google.com/apis/credentials"
            )

    def get_credentials(self) -> Credentials:
        """Get valid credentials, refreshing or creating if needed.

        Returns:
            Valid Google OAuth 2.0 credentials.
        """
        creds = None

        # Load cached credentials if they exist
        if self.token_file.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(self.token_file), self.scopes)
            except Exception:
                pass

        # Refresh expired credentials
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                self._save_credentials(creds)
            except Exception:
                creds = None

        # Create new credentials if needed
        if not creds or not creds.valid:
            creds = self._create_credentials()

        return creds

    def _create_credentials(self) -> Credentials:
        """Create new credentials via OAuth 2.0 flow.

        Returns:
            New valid credentials.
        """
        client_config = {
            "installed": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uris": [self.redirect_uri, "http://localhost"],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }

        flow = InstalledAppFlow.from_client_config(client_config, scopes=self.scopes)
        creds = flow.run_local_server(port=8889, open_browser=True)
        self._save_credentials(creds)
        return creds

    def _save_credentials(self, creds: Credentials) -> None:
        """Save credentials to cache file.

        Args:
            creds: Credentials to save.
        """
        with open(self.token_file, "w") as token:
            token.write(creds.to_json())

    def is_authenticated(self) -> bool:
        """Check if we have valid cached authentication.

        Returns:
            True if valid cached token exists, False otherwise.
        """
        try:
            if not self.token_file.exists():
                return False
            creds = Credentials.from_authorized_user_file(str(self.token_file), self.scopes)
            return creds and creds.valid
        except Exception:
            return False

    def clear_cache(self) -> None:
        """Clear any cached authentication tokens."""
        if self.token_file.exists():
            self.token_file.unlink()
