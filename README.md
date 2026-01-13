# Spotify & Google Maps Integration

Connect to your Spotify account to research playlists and manage your music. Create Google Maps saved places lists from text input with automatic geocoding and notes.

## Setup

### 1. Create Spotify Developer App

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in with your Spotify account
3. Click "Create App"
4. Fill in:
   - App name: Your choice (e.g., "My Playlist Manager")
   - App description: Any description
   - Redirect URI: `http://localhost:8888/callback`
5. Accept the terms and create the app
6. Click "Settings" to find your Client ID and Client Secret

### 2. Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your credentials
# SPOTIFY_CLIENT_ID=your_client_id_here
# SPOTIFY_CLIENT_SECRET=your_client_secret_here
```

### 3. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install the package
pip install -e .
```

### 4. Run the Web Interface

```bash
# Start the web server
spotify-web
```

Then open http://127.0.0.1:8888 in your browser (works on iPhone too!).

The web interface provides:
- Dashboard with your playlists and top tracks
- Search for tracks and playlists
- Browse featured playlists and categories
- Create and manage playlists
- Get personalized recommendations
- View your listening history

## CLI Usage

Alternatively, you can use the command-line interface:

### Research Commands

```bash
# Show your playlists
spotify my-playlists

# View tracks in a playlist
spotify playlist-tracks <playlist_id>

# Search for playlists or tracks
spotify search "workout" --type playlist
spotify search "artist:daft punk" --type track

# Browse featured playlists
spotify featured

# List playlist categories
spotify categories

# Get playlists in a category
spotify category-playlists workout

# See your top tracks
spotify top-tracks --time-range short_term

# Get track recommendations
spotify recommend --genre rock --genre indie --limit 20
spotify recommend --track <track_id> --limit 10

# List available genres
spotify genres
```

### Playlist Management

```bash
# Create a new playlist
spotify create-playlist "My Awesome Mix" --description "Best songs" --public

# Add tracks to a playlist
spotify add-tracks <playlist_id> spotify:track:xxx spotify:track:yyy

# Remove tracks from a playlist
spotify remove-tracks <playlist_id> spotify:track:xxx

# Duplicate a playlist
spotify duplicate-playlist <source_id> --name "Copy of Favorites"

# Merge multiple playlists
spotify merge-playlists "Combined Mix" <playlist_id_1> <playlist_id_2>
```

## Python API Usage

You can also use the service directly in Python:

```python
from spotify_integration import SpotifyService

# Initialize (will prompt for auth if needed)
spotify = SpotifyService()

# Get your playlists
playlists = spotify.get_my_playlists()
for pl in playlists:
    print(f"{pl.name}: {pl.track_count} tracks")

# Search for tracks
tracks = spotify.search_tracks("bohemian rhapsody")
for track in tracks:
    print(f"{track.name} by {', '.join(track.artists)}")

# Create and populate a playlist
new_playlist = spotify.create_playlist(
    name="My New Playlist",
    description="Created with Python"
)
spotify.add_tracks_to_playlist(
    new_playlist.id,
    [track.uri for track in tracks[:10]]
)

# Get recommendations
recs = spotify.get_recommendations(
    seed_genres=["rock", "indie"],
    limit=20
)
```

## Available Scopes

The integration requests these Spotify permissions:
- `user-read-private` - Read your account details
- `user-read-email` - Read your email
- `playlist-read-private` - Access private playlists
- `playlist-read-collaborative` - Access collaborative playlists
- `playlist-modify-public` - Create/edit public playlists
- `playlist-modify-private` - Create/edit private playlists
- `user-library-read` - Access your saved tracks
- `user-top-read` - Access your top tracks/artists

## Troubleshooting

### "SPOTIFY_CLIENT_ID not set"
Make sure you've created a `.env` file with your credentials (see Setup step 2).

### "Invalid redirect URI"
Ensure the redirect URI in your Spotify app settings exactly matches: `http://localhost:8888/callback`

### Authentication issues
Delete the `.cache` file and re-authenticate:
```bash
rm .cache
spotify auth
```

---

## Google Maps Integration

### Setup

#### 1. Create Google Cloud Project & Get API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Maps JavaScript API
   - Places API
   - Geocoding API
4. Go to "Credentials" and create an API key
5. (Optional) Create OAuth 2.0 credentials for enhanced features:
   - Click "Create Credentials" → "OAuth 2.0 Client ID"
   - Application type: "Web application"
   - Add authorized redirect URI: `http://localhost:8889/auth/google/callback`
   - Save the Client ID and Client Secret

#### 2. Configure Environment

Add your Google credentials to the `.env` file:

```bash
# Google Maps API Credentials
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
```

### Web Interface

The web interface includes Google Maps features at `http://localhost:8888/google/places`:

- Create saved places lists from text input
- Automatically geocode and find places
- Add notes for each place
- Search for places
- Export lists to text format

#### Creating a List from Text

1. Navigate to "Google Places" in the web interface
2. Click "Create New List"
3. Enter a list name and description
4. Paste your places (one per line):
   ```
   Pike Place Market - best coffee shop
   Space Needle (go at sunset)
   Beecher's Handmade Cheese
   ```
5. Optionally add a location bias (e.g., "Seattle, WA") for better results
6. Click "Create List"

Supported text formats:
- Simple: `Restaurant Name`
- With notes: `Restaurant Name - great pizza`
- With parentheses: `Restaurant Name (try the pasta)`
- Numbered: `1. Restaurant Name`
- Bulleted: `• Restaurant Name - note here`

### CLI Commands

#### Google Maps Authentication

```bash
# Authenticate with Google
spotify google-auth
```

#### Search for Places

```bash
# Search for a place
spotify search-place "Pike Place Market" --location "Seattle, WA"
```

#### Create Places List from Text

```bash
# Create from stdin
spotify create-places-list "Tokyo Restaurants" --location "Tokyo, Japan" --description "Best places to eat"
# Then paste your places (one per line) and press Ctrl+D

# Create from file
spotify create-places-list "Seattle Spots" --file places.txt --location "Seattle, WA"
```

Example `places.txt`:
```
Pike Place Market - original Starbucks
Space Needle (sunset views)
Chihuly Garden and Glass
Museum of Pop Culture
Kerry Park - best city views
```

#### Manage Places Lists

```bash
# List all saved places lists
spotify list-all-places

# Show places in a specific list
spotify show-places-list <list_id>

# Add a place to an existing list
spotify add-place-to-list <list_id> "Golden Gardens Park" --note "great beach sunset"

# Export a list to text file
spotify export-places-list <list_id> --output my-places.txt
```

### Python API Usage

```python
from spotify_integration import GoogleMapsService

# Initialize the service
google = GoogleMapsService()

# Search for a place
places = google.search_place("Pike Place Market", location="Seattle, WA")
for place in places:
    print(f"{place.name}: {place.formatted_address}")

# Create a list from text
text = """
Pike Place Market - original Starbucks
Space Needle (sunset views)
Chihuly Garden and Glass
"""

saved_list, errors = google.create_list_from_text(
    list_name="Seattle Must-Visit",
    text=text,
    description="Top Seattle attractions",
    location_bias="Seattle, WA"
)

print(f"Created list with {len(saved_list.places)} places")

# Add a place to the list
new_places = google.search_place("Kerry Park", location="Seattle, WA")
if new_places:
    google.add_place_to_list(
        saved_list.list_id,
        new_places[0],
        note="Best city views"
    )

# Export the list
exported_text = google.export_list_to_text(saved_list.list_id, include_notes=True)
print(exported_text)
```

### Features

- **Automatic Geocoding**: Converts place names to addresses and coordinates
- **Smart Text Parsing**: Extracts place names and notes from various formats
- **Location Biasing**: Improves search accuracy with location context
- **Notes Support**: Add custom notes for each place
- **Export/Import**: Export lists to text format for sharing

### Troubleshooting

#### "Google Maps API key required"
Make sure you've added `GOOGLE_MAPS_API_KEY` to your `.env` file.

#### "Could not find place"
Try adding a location bias (e.g., `--location "Seattle, WA"`) to help narrow down the search.

#### Authentication issues
Delete the `.google_token.json` file and re-authenticate:
```bash
rm .google_token.json
spotify google-auth
```
