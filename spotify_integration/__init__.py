"""Spotify Integration Package - Connect and manage your Spotify playlists."""

from .service import SpotifyService
from .auth import SpotifyAuth

__all__ = ["SpotifyService", "SpotifyAuth"]
__version__ = "1.0.0"


def run_web():
    """Run the web interface."""
    from .web import run
    run()
