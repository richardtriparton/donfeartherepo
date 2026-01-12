# Spotify Integration

Connect to your Spotify account to research playlists and manage your music.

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
