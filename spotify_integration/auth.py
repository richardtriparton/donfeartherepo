"""Spotify OAuth 2.0 Authentication Handler."""

import os
from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv


class SpotifyAuth:
    """Handles Spotify OAuth 2.0 authentication flow."""

    # Scopes needed for playlist research and management
    DEFAULT_SCOPES = [
        "user-read-private",
        "user-read-email",
        "playlist-read-private",
        "playlist-read-collaborative",
        "playlist-modify-public",
        "playlist-modify-private",
        "user-library-read",
        "user-top-read",
    ]

    def __init__(self, scopes: list[str] | None = None):
        """Initialize authentication with optional custom scopes.

        Args:
            scopes: List of Spotify API scopes. Uses defaults if not provided.
        """
        load_dotenv()

        self.client_id = os.getenv("SPOTIFY_CLIENT_ID")
        self.client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
        self.redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:8888/callback")
        self.scopes = scopes or self.DEFAULT_SCOPES

        self._validate_credentials()

    def _validate_credentials(self) -> None:
        """Validate that required credentials are set."""
        if not self.client_id or self.client_id == "your_client_id_here":
            raise ValueError(
                "SPOTIFY_CLIENT_ID not set. Please configure your .env file. "
                "Get credentials at https://developer.spotify.com/dashboard"
            )
        if not self.client_secret or self.client_secret == "your_client_secret_here":
            raise ValueError(
                "SPOTIFY_CLIENT_SECRET not set. Please configure your .env file. "
                "Get credentials at https://developer.spotify.com/dashboard"
            )

    def get_auth_manager(self) -> SpotifyOAuth:
        """Create and return a SpotifyOAuth manager.

        Returns:
            Configured SpotifyOAuth instance for authentication.
        """
        return SpotifyOAuth(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=self.redirect_uri,
            scope=" ".join(self.scopes),
            open_browser=True,
        )

    def get_client(self) -> spotipy.Spotify:
        """Get an authenticated Spotify client.

        This will open a browser for authentication if needed.

        Returns:
            Authenticated Spotify client instance.
        """
        auth_manager = self.get_auth_manager()
        return spotipy.Spotify(auth_manager=auth_manager)

    def is_authenticated(self) -> bool:
        """Check if we have valid cached authentication.

        Returns:
            True if valid cached token exists, False otherwise.
        """
        try:
            auth_manager = self.get_auth_manager()
            token_info = auth_manager.get_cached_token()
            return token_info is not None
        except Exception:
            return False

    def clear_cache(self) -> None:
        """Clear any cached authentication tokens."""
        cache_file = Path(".cache")
        if cache_file.exists():
            cache_file.unlink()
