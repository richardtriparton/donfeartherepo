"""Flask web interface for Spotify integration."""

import os
from functools import wraps

from flask import Flask, render_template, redirect, url_for, request, session, flash
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth

from .service import SpotifyService, Track, Playlist
from .google_service import GoogleMapsService
from .google_auth import GoogleAuth

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", os.urandom(24).hex())

# Spotify OAuth settings
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

SCOPES = [
    "user-read-private",
    "user-read-email",
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-library-read",
    "user-top-read",
]


def get_auth_manager():
    """Create SpotifyOAuth manager."""
    return SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope=" ".join(SCOPES),
        cache_handler=spotipy.cache_handler.FlaskSessionCacheHandler(session),
    )


def get_spotify():
    """Get authenticated Spotify client."""
    auth_manager = get_auth_manager()
    if not auth_manager.validate_token(auth_manager.get_cached_token()):
        return None
    return spotipy.Spotify(auth_manager=auth_manager)


def login_required(f):
    """Decorator to require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        sp = get_spotify()
        if sp is None:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def get_service():
    """Get SpotifyService with authenticated client."""
    sp = get_spotify()
    if sp is None:
        return None
    return SpotifyService(client=sp)


def get_google_service():
    """Get GoogleMapsService instance."""
    try:
        return GoogleMapsService()
    except ValueError:
        return None


def google_login_required(f):
    """Decorator to require Google authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        service = get_google_service()
        if service is None:
            flash("Please configure Google Maps API credentials", "error")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated_function


# -----------------------------------------------------------------------------
# Auth Routes
# -----------------------------------------------------------------------------


@app.route("/login")
def login():
    """Initiate Spotify OAuth flow."""
    auth_manager = get_auth_manager()
    auth_url = auth_manager.get_authorize_url()
    return redirect(auth_url)


@app.route("/callback")
def callback():
    """Handle OAuth callback from Spotify."""
    auth_manager = get_auth_manager()

    if request.args.get("error"):
        flash(f"Authentication error: {request.args.get('error')}", "error")
        return redirect(url_for("index"))

    code = request.args.get("code")
    if code:
        auth_manager.get_access_token(code)
        flash("Successfully connected to Spotify!", "success")
        return redirect(url_for("dashboard"))

    return redirect(url_for("index"))


@app.route("/logout")
def logout():
    """Clear session and log out."""
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for("index"))


# -----------------------------------------------------------------------------
# Main Routes
# -----------------------------------------------------------------------------


@app.route("/")
def index():
    """Home page."""
    sp = get_spotify()
    if sp:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/dashboard")
@login_required
def dashboard():
    """User dashboard."""
    service = get_service()
    user = service.get_current_user()
    playlists = service.get_my_playlists(limit=6)
    top_tracks = service.get_user_top_tracks(limit=5)
    return render_template(
        "dashboard.html",
        user=user,
        playlists=playlists,
        top_tracks=top_tracks,
    )


# -----------------------------------------------------------------------------
# Playlist Routes
# -----------------------------------------------------------------------------


@app.route("/playlists")
@login_required
def playlists():
    """List user's playlists."""
    service = get_service()
    user_playlists = service.get_my_playlists(limit=50)
    return render_template("playlists.html", playlists=user_playlists)


@app.route("/playlist/<playlist_id>")
@login_required
def playlist_detail(playlist_id):
    """View playlist details and tracks."""
    service = get_service()
    playlist = service.get_playlist(playlist_id)
    tracks = service.get_playlist_tracks(playlist_id, limit=100)
    return render_template("playlist_detail.html", playlist=playlist, tracks=tracks)


@app.route("/playlist/create", methods=["GET", "POST"])
@login_required
def create_playlist():
    """Create a new playlist."""
    if request.method == "POST":
        service = get_service()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        public = request.form.get("public") == "on"

        if not name:
            flash("Playlist name is required", "error")
            return render_template("create_playlist.html")

        playlist = service.create_playlist(name=name, description=description, public=public)
        flash(f"Playlist '{playlist.name}' created!", "success")
        return redirect(url_for("playlist_detail", playlist_id=playlist.id))

    return render_template("create_playlist.html")


@app.route("/playlist/<playlist_id>/add", methods=["POST"])
@login_required
def add_to_playlist(playlist_id):
    """Add tracks to a playlist."""
    service = get_service()
    track_uris = request.form.getlist("track_uris")

    if track_uris:
        service.add_tracks_to_playlist(playlist_id, track_uris)
        flash(f"Added {len(track_uris)} track(s) to playlist", "success")

    return redirect(url_for("playlist_detail", playlist_id=playlist_id))


@app.route("/playlist/<playlist_id>/remove", methods=["POST"])
@login_required
def remove_from_playlist(playlist_id):
    """Remove a track from playlist."""
    service = get_service()
    track_uri = request.form.get("track_uri")

    if track_uri:
        service.remove_tracks_from_playlist(playlist_id, [track_uri])
        flash("Track removed from playlist", "success")

    return redirect(url_for("playlist_detail", playlist_id=playlist_id))


@app.route("/playlist/<playlist_id>/duplicate", methods=["POST"])
@login_required
def duplicate_playlist(playlist_id):
    """Duplicate a playlist."""
    service = get_service()
    new_name = request.form.get("name")

    new_playlist = service.duplicate_playlist(playlist_id, new_name=new_name)
    flash(f"Playlist duplicated as '{new_playlist.name}'", "success")
    return redirect(url_for("playlist_detail", playlist_id=new_playlist.id))


# -----------------------------------------------------------------------------
# Search Routes
# -----------------------------------------------------------------------------


@app.route("/search")
@login_required
def search():
    """Search page."""
    service = get_service()
    query = request.args.get("q", "").strip()
    search_type = request.args.get("type", "track")

    results = []
    if query:
        if search_type == "track":
            results = service.search_tracks(query, limit=20)
        elif search_type == "playlist":
            results = service.search_playlists(query, limit=20)

    return render_template(
        "search.html",
        query=query,
        search_type=search_type,
        results=results,
    )


# -----------------------------------------------------------------------------
# Browse Routes
# -----------------------------------------------------------------------------


@app.route("/browse")
@login_required
def browse():
    """Browse featured playlists and categories."""
    service = get_service()
    featured = service.get_featured_playlists(limit=10)
    categories = service.get_categories(limit=20)
    return render_template("browse.html", featured=featured, categories=categories)


@app.route("/browse/category/<category_id>")
@login_required
def category_playlists(category_id):
    """View playlists in a category."""
    service = get_service()
    playlists = service.get_category_playlists(category_id, limit=20)
    return render_template(
        "category.html",
        category_id=category_id,
        playlists=playlists,
    )


# -----------------------------------------------------------------------------
# Recommendations Routes
# -----------------------------------------------------------------------------


@app.route("/recommendations", methods=["GET", "POST"])
@login_required
def recommendations():
    """Get track recommendations."""
    service = get_service()
    genres = service.get_available_genres()
    tracks = []
    selected_genres = []

    if request.method == "POST":
        selected_genres = request.form.getlist("genres")
        if selected_genres:
            tracks = service.get_recommendations(seed_genres=selected_genres[:5], limit=20)

    # Get user playlists for "Add to Playlist" dropdown
    user_playlists = service.get_my_playlists(limit=50)

    return render_template(
        "recommendations.html",
        genres=genres,
        selected_genres=selected_genres,
        tracks=tracks,
        playlists=user_playlists,
    )


@app.route("/top-tracks")
@login_required
def top_tracks():
    """View user's top tracks."""
    service = get_service()
    time_range = request.args.get("range", "medium_term")
    tracks = service.get_user_top_tracks(time_range=time_range, limit=50)
    user_playlists = service.get_my_playlists(limit=50)

    return render_template(
        "top_tracks.html",
        tracks=tracks,
        time_range=time_range,
        playlists=user_playlists,
    )


# -----------------------------------------------------------------------------
# Google Maps Routes
# -----------------------------------------------------------------------------


@app.route("/google/places")
@google_login_required
def google_places():
    """View all saved Google Maps places lists."""
    service = get_google_service()
    lists = service.get_all_saved_lists()
    return render_template("google_places.html", lists=lists)


@app.route("/google/places/create", methods=["GET", "POST"])
@google_login_required
def google_create_places_list():
    """Create a new places list from text input."""
    if request.method == "POST":
        service = get_google_service()
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        places_text = request.form.get("places_text", "").strip()
        location_bias = request.form.get("location_bias", "").strip() or None

        if not name:
            flash("List name is required", "error")
            return render_template("google_create_places.html")

        if not places_text:
            flash("Please provide at least one place", "error")
            return render_template("google_create_places.html")

        saved_list, errors = service.create_list_from_text(
            name, places_text, description, location_bias
        )

        if saved_list.places:
            flash(f"List '{saved_list.name}' created with {len(saved_list.places)} places!", "success")
            if errors:
                for error in errors:
                    flash(error, "warning")
            return redirect(url_for("google_places_detail", list_id=saved_list.list_id))
        else:
            flash("No places could be found. Please check your input.", "error")
            if errors:
                for error in errors:
                    flash(error, "warning")

    return render_template("google_create_places.html")


@app.route("/google/places/<list_id>")
@google_login_required
def google_places_detail(list_id):
    """View details of a places list."""
    service = get_google_service()
    saved_list = service.get_saved_list(list_id)

    if not saved_list:
        flash("Places list not found", "error")
        return redirect(url_for("google_places"))

    return render_template("google_places_detail.html", saved_list=saved_list)


@app.route("/google/places/<list_id>/add", methods=["POST"])
@google_login_required
def google_add_place(list_id):
    """Add a place to an existing list."""
    service = get_google_service()
    place_query = request.form.get("place_query", "").strip()
    note = request.form.get("note", "").strip()
    location_bias = request.form.get("location_bias", "").strip() or None

    if not place_query:
        flash("Please provide a place to search for", "error")
        return redirect(url_for("google_places_detail", list_id=list_id))

    places = service.search_place(place_query, location=location_bias)
    if not places:
        flash(f"Could not find place: {place_query}", "error")
        return redirect(url_for("google_places_detail", list_id=list_id))

    place = places[0]
    service.add_place_to_list(list_id, place, note)
    flash(f"Added '{place.name}' to list", "success")
    return redirect(url_for("google_places_detail", list_id=list_id))


@app.route("/google/places/<list_id>/remove/<place_id>", methods=["POST"])
@google_login_required
def google_remove_place(list_id, place_id):
    """Remove a place from a list."""
    service = get_google_service()
    service.remove_place_from_list(list_id, place_id)
    flash("Place removed from list", "success")
    return redirect(url_for("google_places_detail", list_id=list_id))


@app.route("/google/places/<list_id>/delete", methods=["POST"])
@google_login_required
def google_delete_list(list_id):
    """Delete a places list."""
    service = get_google_service()
    service.delete_saved_list(list_id)
    flash("Places list deleted", "success")
    return redirect(url_for("google_places"))


@app.route("/google/places/<list_id>/export")
@google_login_required
def google_export_list(list_id):
    """Export a places list as text."""
    service = get_google_service()
    text = service.export_list_to_text(list_id, include_notes=True)

    if not text:
        flash("Places list not found", "error")
        return redirect(url_for("google_places"))

    from flask import Response
    return Response(
        text,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename=places_list_{list_id}.txt"}
    )


@app.route("/google/search")
@google_login_required
def google_search():
    """Search for places."""
    service = get_google_service()
    query = request.args.get("q", "").strip()
    location = request.args.get("location", "").strip() or None

    places = []
    if query:
        places = service.search_place(query, location=location)

    return render_template("google_search.html", query=query, location=location, places=places)


def run():
    """Run the web application."""
    app.run(host="0.0.0.0", port=8888, debug=True)


if __name__ == "__main__":
    run()
