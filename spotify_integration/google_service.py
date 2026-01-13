"""Google Maps Service - Core functionality for managing saved places."""

from dataclasses import dataclass
import re
from typing import Any

import googlemaps
from google.oauth2.credentials import Credentials

from .google_auth import GoogleAuth


@dataclass
class Place:
    """Represents a Google Maps place."""

    place_id: str
    name: str
    formatted_address: str
    location: dict  # {'lat': float, 'lng': float}
    types: list[str]
    rating: float | None = None
    user_ratings_total: int | None = None
    note: str = ""

    @classmethod
    def from_api(cls, place_data: dict, note: str = "") -> "Place":
        """Create a Place from Google Maps API response data."""
        return cls(
            place_id=place_data.get("place_id", ""),
            name=place_data.get("name", ""),
            formatted_address=place_data.get("formatted_address", ""),
            location=place_data.get("geometry", {}).get("location", {}),
            types=place_data.get("types", []),
            rating=place_data.get("rating"),
            user_ratings_total=place_data.get("user_ratings_total"),
            note=note,
        )


@dataclass
class SavedPlacesList:
    """Represents a list of saved places."""

    list_id: str
    name: str
    description: str
    places: list[Place]

    def __len__(self) -> int:
        """Return the number of places in the list."""
        return len(self.places)


class GoogleMapsService:
    """Main service class for interacting with Google Maps API."""

    def __init__(self, api_key: str | None = None, credentials: Credentials | None = None):
        """Initialize the service with API key or credentials.

        Args:
            api_key: Google Maps API key. Uses GOOGLE_MAPS_API_KEY env var if not provided.
            credentials: OAuth 2.0 credentials for Google API. Creates via GoogleAuth if not provided.
        """
        import os
        from dotenv import load_dotenv

        load_dotenv()

        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Google Maps API key required. Set GOOGLE_MAPS_API_KEY environment variable "
                "or pass api_key parameter. Get a key at https://console.cloud.google.com/apis/credentials"
            )

        self._client = googlemaps.Client(key=self.api_key)

        if credentials is None:
            auth = GoogleAuth()
            self._credentials = auth.get_credentials()
        else:
            self._credentials = credentials

        # In-memory storage for saved lists (in production, this would use Google Maps Lists API)
        self._saved_lists: dict[str, SavedPlacesList] = {}

    @property
    def client(self) -> googlemaps.Client:
        """Get the underlying Google Maps client."""
        return self._client

    # -------------------------------------------------------------------------
    # Place Search
    # -------------------------------------------------------------------------

    def search_place(self, query: str, location: str | None = None) -> list[Place]:
        """Search for places by name or address.

        Args:
            query: Search query (place name, address, etc.).
            location: Optional location bias (e.g., "New York, NY").

        Returns:
            List of matching Place objects.
        """
        try:
            # Use text search for more flexible queries
            results = self._client.places(query=query, location=location)

            places = []
            for result in results.get("results", []):
                places.append(Place.from_api(result))

            return places
        except Exception as e:
            print(f"Error searching for place: {e}")
            return []

    def geocode_address(self, address: str) -> Place | None:
        """Convert an address to a Place object.

        Args:
            address: Address string to geocode.

        Returns:
            Place object if found, None otherwise.
        """
        try:
            results = self._client.geocode(address)
            if results:
                result = results[0]
                return Place(
                    place_id=result.get("place_id", ""),
                    name=address,
                    formatted_address=result.get("formatted_address", ""),
                    location=result.get("geometry", {}).get("location", {}),
                    types=result.get("types", []),
                )
            return None
        except Exception as e:
            print(f"Error geocoding address: {e}")
            return None

    def get_place_details(self, place_id: str) -> Place | None:
        """Get detailed information about a place.

        Args:
            place_id: Google Place ID.

        Returns:
            Place object with full details.
        """
        try:
            result = self._client.place(place_id=place_id)
            if result and result.get("status") == "OK":
                return Place.from_api(result["result"])
            return None
        except Exception as e:
            print(f"Error getting place details: {e}")
            return None

    # -------------------------------------------------------------------------
    # Text Parsing
    # -------------------------------------------------------------------------

    def parse_places_from_text(
        self, text: str, location_bias: str | None = None
    ) -> list[tuple[str, Place | None, str]]:
        """Parse a text list of places and search for each one.

        This method handles various text formats:
        - Simple list: "Restaurant Name\\nAnother Place\\n..."
        - With notes: "Place Name - some notes here"
        - With dashes/bullets: "- Place Name (notes)"
        - Numbered: "1. Place Name"

        Args:
            text: Text containing list of places (one per line or separated by newlines).
            location_bias: Optional location to bias search results (e.g., "San Francisco, CA").

        Returns:
            List of tuples: (original_text, Place object or None, extracted_note)
        """
        results = []
        lines = text.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Extract place name and note
            original_text = line
            place_name, note = self._extract_place_and_note(line)

            if not place_name:
                results.append((original_text, None, ""))
                continue

            # Search for the place
            places = self.search_place(place_name, location=location_bias)
            found_place = places[0] if places else None

            if found_place and note:
                found_place.note = note

            results.append((original_text, found_place, note))

        return results

    def _extract_place_and_note(self, line: str) -> tuple[str, str]:
        """Extract place name and note from a line of text.

        Handles formats like:
        - "Place Name - note here"
        - "Place Name (note here)"
        - "- Place Name"
        - "1. Place Name"
        - "• Place Name - note"

        Args:
            line: Line of text to parse.

        Returns:
            Tuple of (place_name, note).
        """
        # Remove leading bullets, numbers, dashes
        line = re.sub(r"^[\d\.\-•\*\s]+", "", line).strip()

        # Try to extract note in parentheses
        paren_match = re.search(r"^(.+?)\s*\((.+?)\)\s*$", line)
        if paren_match:
            return paren_match.group(1).strip(), paren_match.group(2).strip()

        # Try to extract note after dash or colon
        dash_match = re.search(r"^(.+?)\s*[-:]\s*(.+)$", line)
        if dash_match:
            place_name = dash_match.group(1).strip()
            note = dash_match.group(2).strip()
            # Only treat as note if it's not part of the address
            if len(note) < 100 and not re.search(r"\d{5}", note):  # Not a zip code
                return place_name, note

        return line.strip(), ""

    # -------------------------------------------------------------------------
    # Saved Places Management
    # -------------------------------------------------------------------------

    def create_saved_list(self, name: str, description: str = "") -> SavedPlacesList:
        """Create a new saved places list.

        Note: This uses in-memory storage. In a production environment,
        this would integrate with Google Maps Lists API.

        Args:
            name: Name for the list.
            description: Optional description.

        Returns:
            The created SavedPlacesList object.
        """
        import uuid

        list_id = str(uuid.uuid4())
        saved_list = SavedPlacesList(
            list_id=list_id, name=name, description=description, places=[]
        )
        self._saved_lists[list_id] = saved_list
        return saved_list

    def add_place_to_list(
        self, list_id: str, place: Place, note: str = ""
    ) -> SavedPlacesList:
        """Add a place to a saved list.

        Args:
            list_id: ID of the list.
            place: Place object to add.
            note: Optional note for this place.

        Returns:
            Updated SavedPlacesList object.
        """
        if list_id not in self._saved_lists:
            raise ValueError(f"List {list_id} not found")

        saved_list = self._saved_lists[list_id]
        place.note = note
        saved_list.places.append(place)
        return saved_list

    def get_saved_list(self, list_id: str) -> SavedPlacesList | None:
        """Get a saved places list by ID.

        Args:
            list_id: ID of the list.

        Returns:
            SavedPlacesList object if found, None otherwise.
        """
        return self._saved_lists.get(list_id)

    def get_all_saved_lists(self) -> list[SavedPlacesList]:
        """Get all saved places lists.

        Returns:
            List of SavedPlacesList objects.
        """
        return list(self._saved_lists.values())

    def remove_place_from_list(self, list_id: str, place_id: str) -> SavedPlacesList:
        """Remove a place from a saved list.

        Args:
            list_id: ID of the list.
            place_id: Google Place ID to remove.

        Returns:
            Updated SavedPlacesList object.
        """
        if list_id not in self._saved_lists:
            raise ValueError(f"List {list_id} not found")

        saved_list = self._saved_lists[list_id]
        saved_list.places = [p for p in saved_list.places if p.place_id != place_id]
        return saved_list

    def delete_saved_list(self, list_id: str) -> None:
        """Delete a saved places list.

        Args:
            list_id: ID of the list to delete.
        """
        if list_id in self._saved_lists:
            del self._saved_lists[list_id]

    # -------------------------------------------------------------------------
    # Bulk Operations
    # -------------------------------------------------------------------------

    def create_list_from_text(
        self,
        list_name: str,
        text: str,
        description: str = "",
        location_bias: str | None = None,
    ) -> tuple[SavedPlacesList, list[str]]:
        """Create a new saved places list from a text list of places.

        This is the main method for the requested functionality: taking a text
        list of places, identifying them, creating a list, and adding notes.

        Args:
            list_name: Name for the new list.
            text: Text containing places (one per line).
            description: Optional description for the list.
            location_bias: Optional location to bias search (e.g., "Seattle, WA").

        Returns:
            Tuple of (SavedPlacesList, list of error messages for failed places).
        """
        # Parse places from text
        parsed_results = self.parse_places_from_text(text, location_bias)

        # Create the list
        saved_list = self.create_saved_list(list_name, description)

        # Add places and track errors
        errors = []
        for original_text, place, note in parsed_results:
            if place:
                self.add_place_to_list(saved_list.list_id, place, note)
            else:
                errors.append(f"Could not find place: {original_text}")

        return saved_list, errors

    def export_list_to_text(self, list_id: str, include_notes: bool = True) -> str:
        """Export a saved list to formatted text.

        Args:
            list_id: ID of the list to export.
            include_notes: Whether to include notes for each place.

        Returns:
            Formatted text representation of the list.
        """
        saved_list = self.get_saved_list(list_id)
        if not saved_list:
            return ""

        lines = [f"# {saved_list.name}\n"]
        if saved_list.description:
            lines.append(f"{saved_list.description}\n")
        lines.append("")

        for i, place in enumerate(saved_list.places, 1):
            line = f"{i}. {place.name}"
            if place.formatted_address:
                line += f" - {place.formatted_address}"
            if include_notes and place.note:
                line += f" ({place.note})"
            lines.append(line)

        return "\n".join(lines)
