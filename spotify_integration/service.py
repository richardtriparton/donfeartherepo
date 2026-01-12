"""Spotify Service - Core functionality for playlist research and management."""

from dataclasses import dataclass

import spotipy

from .auth import SpotifyAuth


@dataclass
class Track:
    """Represents a Spotify track."""

    id: str
    name: str
    artists: list[str]
    album: str
    duration_ms: int
    popularity: int
    uri: str

    @property
    def duration_str(self) -> str:
        """Return duration as MM:SS string."""
        minutes = self.duration_ms // 60000
        seconds = (self.duration_ms % 60000) // 1000
        return f"{minutes}:{seconds:02d}"

    @classmethod
    def from_api(cls, track_data: dict) -> "Track":
        """Create a Track from Spotify API response data."""
        return cls(
            id=track_data["id"],
            name=track_data["name"],
            artists=[artist["name"] for artist in track_data["artists"]],
            album=track_data["album"]["name"],
            duration_ms=track_data["duration_ms"],
            popularity=track_data.get("popularity", 0),
            uri=track_data["uri"],
        )


@dataclass
class Playlist:
    """Represents a Spotify playlist."""

    id: str
    name: str
    description: str
    owner: str
    track_count: int
    public: bool
    uri: str
    url: str

    @classmethod
    def from_api(cls, playlist_data: dict) -> "Playlist":
        """Create a Playlist from Spotify API response data."""
        return cls(
            id=playlist_data["id"],
            name=playlist_data["name"],
            description=playlist_data.get("description") or "",
            owner=playlist_data["owner"]["display_name"] or playlist_data["owner"]["id"],
            track_count=playlist_data["tracks"]["total"],
            public=playlist_data.get("public", False),
            uri=playlist_data["uri"],
            url=playlist_data["external_urls"]["spotify"],
        )


class SpotifyService:
    """Main service class for interacting with Spotify API."""

    def __init__(self, client: spotipy.Spotify | None = None):
        """Initialize the service with an optional pre-authenticated client.

        Args:
            client: Pre-authenticated Spotify client. Creates one if not provided.
        """
        if client is None:
            auth = SpotifyAuth()
            self._client = auth.get_client()
        else:
            self._client = client

    @property
    def client(self) -> spotipy.Spotify:
        """Get the underlying Spotify client."""
        return self._client

    # -------------------------------------------------------------------------
    # User Info
    # -------------------------------------------------------------------------

    def get_current_user(self) -> dict:
        """Get the current authenticated user's profile.

        Returns:
            User profile data including display_name, id, email, etc.
        """
        return self._client.current_user()

    def get_user_id(self) -> str:
        """Get the current user's Spotify ID.

        Returns:
            The user's Spotify ID string.
        """
        return self.get_current_user()["id"]

    # -------------------------------------------------------------------------
    # Playlist Research
    # -------------------------------------------------------------------------

    def get_my_playlists(self, limit: int = 50) -> list[Playlist]:
        """Get the current user's playlists.

        Args:
            limit: Maximum number of playlists to return.

        Returns:
            List of Playlist objects.
        """
        playlists = []
        results = self._client.current_user_playlists(limit=min(limit, 50))

        while results and len(playlists) < limit:
            for item in results["items"]:
                if item:  # Sometimes items can be None
                    playlists.append(Playlist.from_api(item))
                if len(playlists) >= limit:
                    break

            if results["next"] and len(playlists) < limit:
                results = self._client.next(results)
            else:
                break

        return playlists

    def get_playlist(self, playlist_id: str) -> Playlist:
        """Get a specific playlist by ID.

        Args:
            playlist_id: Spotify playlist ID or URI.

        Returns:
            Playlist object with full details.
        """
        data = self._client.playlist(playlist_id)
        return Playlist.from_api(data)

    def get_playlist_tracks(self, playlist_id: str, limit: int = 100) -> list[Track]:
        """Get tracks from a playlist.

        Args:
            playlist_id: Spotify playlist ID or URI.
            limit: Maximum number of tracks to return.

        Returns:
            List of Track objects.
        """
        tracks = []
        results = self._client.playlist_tracks(playlist_id, limit=min(limit, 100))

        while results and len(tracks) < limit:
            for item in results["items"]:
                if item and item.get("track"):
                    track_data = item["track"]
                    if track_data and track_data.get("id"):  # Skip local files
                        tracks.append(Track.from_api(track_data))
                if len(tracks) >= limit:
                    break

            if results["next"] and len(tracks) < limit:
                results = self._client.next(results)
            else:
                break

        return tracks

    def search_playlists(self, query: str, limit: int = 20) -> list[Playlist]:
        """Search for playlists by name or keyword.

        Args:
            query: Search query string.
            limit: Maximum number of results.

        Returns:
            List of matching Playlist objects.
        """
        results = self._client.search(q=query, type="playlist", limit=limit)
        playlists = []
        for item in results["playlists"]["items"]:
            if item:
                playlists.append(Playlist.from_api(item))
        return playlists

    def search_tracks(self, query: str, limit: int = 20) -> list[Track]:
        """Search for tracks by name, artist, or keyword.

        Args:
            query: Search query string (supports Spotify query syntax).
            limit: Maximum number of results.

        Returns:
            List of matching Track objects.
        """
        results = self._client.search(q=query, type="track", limit=limit)
        tracks = []
        for item in results["tracks"]["items"]:
            if item and item.get("id"):
                tracks.append(Track.from_api(item))
        return tracks

    def get_featured_playlists(self, limit: int = 20) -> list[Playlist]:
        """Get Spotify's featured playlists.

        Args:
            limit: Maximum number of playlists.

        Returns:
            List of featured Playlist objects.
        """
        results = self._client.featured_playlists(limit=limit)
        return [Playlist.from_api(p) for p in results["playlists"]["items"] if p]

    def get_category_playlists(self, category_id: str, limit: int = 20) -> list[Playlist]:
        """Get playlists for a specific category (e.g., 'workout', 'party').

        Args:
            category_id: Spotify category ID.
            limit: Maximum number of playlists.

        Returns:
            List of Playlist objects in that category.
        """
        results = self._client.category_playlists(category_id, limit=limit)
        return [Playlist.from_api(p) for p in results["playlists"]["items"] if p]

    def get_categories(self, limit: int = 50) -> list[dict]:
        """Get available playlist categories.

        Args:
            limit: Maximum number of categories.

        Returns:
            List of category dicts with 'id' and 'name'.
        """
        results = self._client.categories(limit=limit)
        return [{"id": c["id"], "name": c["name"]} for c in results["categories"]["items"]]

    def get_recommendations(
        self,
        seed_tracks: list[str] | None = None,
        seed_artists: list[str] | None = None,
        seed_genres: list[str] | None = None,
        limit: int = 20,
        **kwargs,
    ) -> list[Track]:
        """Get track recommendations based on seeds.

        Args:
            seed_tracks: List of track IDs (max 5 total seeds).
            seed_artists: List of artist IDs (max 5 total seeds).
            seed_genres: List of genre names (max 5 total seeds).
            limit: Number of recommendations to return.
            **kwargs: Additional tuning parameters (e.g., target_energy=0.8).

        Returns:
            List of recommended Track objects.
        """
        results = self._client.recommendations(
            seed_tracks=seed_tracks,
            seed_artists=seed_artists,
            seed_genres=seed_genres,
            limit=limit,
            **kwargs,
        )
        return [Track.from_api(t) for t in results["tracks"] if t]

    def get_available_genres(self) -> list[str]:
        """Get list of available genre seeds for recommendations.

        Returns:
            List of genre names.
        """
        return self._client.recommendation_genre_seeds()["genres"]

    def get_user_top_tracks(self, time_range: str = "medium_term", limit: int = 20) -> list[Track]:
        """Get user's top tracks.

        Args:
            time_range: 'short_term' (4 weeks), 'medium_term' (6 months), 'long_term' (years).
            limit: Maximum number of tracks.

        Returns:
            List of user's top Track objects.
        """
        results = self._client.current_user_top_tracks(time_range=time_range, limit=limit)
        return [Track.from_api(t) for t in results["items"] if t]

    # -------------------------------------------------------------------------
    # Playlist Management
    # -------------------------------------------------------------------------

    def create_playlist(
        self,
        name: str,
        description: str = "",
        public: bool = False,
    ) -> Playlist:
        """Create a new playlist.

        Args:
            name: Name for the new playlist.
            description: Optional description.
            public: Whether the playlist should be public.

        Returns:
            The created Playlist object.
        """
        user_id = self.get_user_id()
        result = self._client.user_playlist_create(
            user=user_id,
            name=name,
            public=public,
            description=description,
        )
        return Playlist.from_api(result)

    def add_tracks_to_playlist(
        self,
        playlist_id: str,
        track_uris: list[str],
        position: int | None = None,
    ) -> None:
        """Add tracks to a playlist.

        Args:
            playlist_id: Target playlist ID.
            track_uris: List of Spotify track URIs to add.
            position: Optional position to insert tracks (appends if None).
        """
        # Spotify limits to 100 tracks per request
        for i in range(0, len(track_uris), 100):
            batch = track_uris[i : i + 100]
            if position is not None:
                self._client.playlist_add_items(playlist_id, batch, position=position + i)
            else:
                self._client.playlist_add_items(playlist_id, batch)

    def remove_tracks_from_playlist(self, playlist_id: str, track_uris: list[str]) -> None:
        """Remove tracks from a playlist.

        Args:
            playlist_id: Target playlist ID.
            track_uris: List of Spotify track URIs to remove.
        """
        # Spotify limits to 100 tracks per request
        for i in range(0, len(track_uris), 100):
            batch = track_uris[i : i + 100]
            self._client.playlist_remove_all_occurrences_of_items(playlist_id, batch)

    def update_playlist_details(
        self,
        playlist_id: str,
        name: str | None = None,
        description: str | None = None,
        public: bool | None = None,
    ) -> None:
        """Update playlist name, description, or visibility.

        Args:
            playlist_id: Playlist to update.
            name: New name (optional).
            description: New description (optional).
            public: New visibility setting (optional).
        """
        self._client.playlist_change_details(
            playlist_id,
            name=name,
            description=description,
            public=public,
        )

    def reorder_playlist_tracks(
        self,
        playlist_id: str,
        range_start: int,
        insert_before: int,
        range_length: int = 1,
    ) -> None:
        """Reorder tracks within a playlist.

        Args:
            playlist_id: Playlist to modify.
            range_start: Starting index of tracks to move.
            insert_before: Index to insert tracks before.
            range_length: Number of tracks to move.
        """
        self._client.playlist_reorder_items(
            playlist_id,
            range_start=range_start,
            insert_before=insert_before,
            range_length=range_length,
        )

    def duplicate_playlist(
        self,
        source_playlist_id: str,
        new_name: str | None = None,
        public: bool = False,
    ) -> Playlist:
        """Create a copy of an existing playlist.

        Args:
            source_playlist_id: Playlist to copy.
            new_name: Name for the copy (defaults to "Copy of [original]").
            public: Whether the new playlist should be public.

        Returns:
            The newly created Playlist object.
        """
        source = self.get_playlist(source_playlist_id)
        tracks = self.get_playlist_tracks(source_playlist_id, limit=10000)

        name = new_name or f"Copy of {source.name}"
        new_playlist = self.create_playlist(
            name=name,
            description=source.description,
            public=public,
        )

        if tracks:
            track_uris = [t.uri for t in tracks]
            self.add_tracks_to_playlist(new_playlist.id, track_uris)

        return new_playlist

    def merge_playlists(
        self,
        playlist_ids: list[str],
        new_name: str,
        deduplicate: bool = True,
        public: bool = False,
    ) -> Playlist:
        """Merge multiple playlists into a new one.

        Args:
            playlist_ids: List of playlist IDs to merge.
            new_name: Name for the merged playlist.
            deduplicate: Remove duplicate tracks if True.
            public: Whether the new playlist should be public.

        Returns:
            The newly created merged Playlist object.
        """
        all_tracks = []
        seen_ids = set()

        for pid in playlist_ids:
            tracks = self.get_playlist_tracks(pid, limit=10000)
            for track in tracks:
                if deduplicate:
                    if track.id not in seen_ids:
                        all_tracks.append(track)
                        seen_ids.add(track.id)
                else:
                    all_tracks.append(track)

        new_playlist = self.create_playlist(
            name=new_name,
            description=f"Merged from {len(playlist_ids)} playlists",
            public=public,
        )

        if all_tracks:
            track_uris = [t.uri for t in all_tracks]
            self.add_tracks_to_playlist(new_playlist.id, track_uris)

        return new_playlist
