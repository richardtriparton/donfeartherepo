"""Command-line interface for Spotify integration."""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .service import SpotifyService
from .auth import SpotifyAuth
from .google_service import GoogleMapsService
from .google_auth import GoogleAuth


console = Console()


def get_service() -> SpotifyService:
    """Get an authenticated SpotifyService instance."""
    try:
        return SpotifyService()
    except ValueError as e:
        console.print(f"[red]Authentication Error:[/red] {e}")
        raise SystemExit(1)


def get_google_service() -> GoogleMapsService:
    """Get an authenticated GoogleMapsService instance."""
    try:
        return GoogleMapsService()
    except ValueError as e:
        console.print(f"[red]Google Maps Error:[/red] {e}")
        raise SystemExit(1)


@click.group()
def cli():
    """Spotify Integration CLI - Research and manage your playlists."""
    pass


# -----------------------------------------------------------------------------
# Authentication Commands
# -----------------------------------------------------------------------------


@cli.command()
def auth():
    """Authenticate with Spotify (opens browser)."""
    try:
        console.print("[yellow]Initiating Spotify authentication...[/yellow]")
        auth_handler = SpotifyAuth()
        client = auth_handler.get_client()
        user = client.current_user()
        console.print(
            Panel(
                f"[green]Successfully authenticated![/green]\n\n"
                f"Logged in as: [bold]{user['display_name']}[/bold]\n"
                f"Email: {user.get('email', 'N/A')}\n"
                f"Account type: {user.get('product', 'N/A')}",
                title="Authentication Success",
            )
        )
    except Exception as e:
        console.print(f"[red]Authentication failed:[/red] {e}")
        raise SystemExit(1)


@cli.command()
def whoami():
    """Show current authenticated user."""
    service = get_service()
    user = service.get_current_user()
    console.print(
        Panel(
            f"User: [bold]{user['display_name']}[/bold]\n"
            f"ID: {user['id']}\n"
            f"Email: {user.get('email', 'N/A')}\n"
            f"Account: {user.get('product', 'free')}",
            title="Current User",
        )
    )


# -----------------------------------------------------------------------------
# Playlist Research Commands
# -----------------------------------------------------------------------------


@cli.command("my-playlists")
@click.option("--limit", "-l", default=20, help="Maximum number of playlists to show")
def my_playlists(limit: int):
    """List your playlists."""
    service = get_service()
    playlists = service.get_my_playlists(limit=limit)

    table = Table(title="Your Playlists")
    table.add_column("Name", style="cyan")
    table.add_column("Tracks", justify="right")
    table.add_column("Public", justify="center")
    table.add_column("ID", style="dim")

    for pl in playlists:
        table.add_row(
            pl.name,
            str(pl.track_count),
            "[green]Yes[/green]" if pl.public else "[red]No[/red]",
            pl.id,
        )

    console.print(table)


@cli.command("playlist-tracks")
@click.argument("playlist_id")
@click.option("--limit", "-l", default=50, help="Maximum number of tracks to show")
def playlist_tracks(playlist_id: str, limit: int):
    """Show tracks in a playlist."""
    service = get_service()
    playlist = service.get_playlist(playlist_id)
    tracks = service.get_playlist_tracks(playlist_id, limit=limit)

    console.print(Panel(f"[bold]{playlist.name}[/bold]\n{playlist.description or 'No description'}"))

    table = Table(title=f"Tracks ({len(tracks)} shown)")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Track", style="cyan")
    table.add_column("Artist(s)")
    table.add_column("Album", style="dim")
    table.add_column("Duration", justify="right")

    for i, track in enumerate(tracks, 1):
        table.add_row(
            str(i),
            track.name,
            ", ".join(track.artists),
            track.album,
            track.duration_str,
        )

    console.print(table)


@cli.command("search")
@click.argument("query")
@click.option("--type", "-t", "search_type", default="playlist", type=click.Choice(["playlist", "track"]))
@click.option("--limit", "-l", default=10, help="Maximum results to show")
def search(query: str, search_type: str, limit: int):
    """Search for playlists or tracks."""
    service = get_service()

    if search_type == "playlist":
        results = service.search_playlists(query, limit=limit)
        table = Table(title=f"Playlist Search: '{query}'")
        table.add_column("Name", style="cyan")
        table.add_column("Owner")
        table.add_column("Tracks", justify="right")
        table.add_column("ID", style="dim")

        for pl in results:
            table.add_row(pl.name, pl.owner, str(pl.track_count), pl.id)
    else:
        results = service.search_tracks(query, limit=limit)
        table = Table(title=f"Track Search: '{query}'")
        table.add_column("Track", style="cyan")
        table.add_column("Artist(s)")
        table.add_column("Album", style="dim")
        table.add_column("URI", style="dim")

        for track in results:
            table.add_row(track.name, ", ".join(track.artists), track.album, track.uri)

    console.print(table)


@cli.command("featured")
@click.option("--limit", "-l", default=10, help="Maximum playlists to show")
def featured(limit: int):
    """Show Spotify's featured playlists."""
    service = get_service()
    playlists = service.get_featured_playlists(limit=limit)

    table = Table(title="Featured Playlists")
    table.add_column("Name", style="cyan")
    table.add_column("Description")
    table.add_column("Tracks", justify="right")
    table.add_column("ID", style="dim")

    for pl in playlists:
        desc = pl.description[:50] + "..." if len(pl.description) > 50 else pl.description
        table.add_row(pl.name, desc, str(pl.track_count), pl.id)

    console.print(table)


@cli.command("categories")
@click.option("--limit", "-l", default=20, help="Maximum categories to show")
def categories(limit: int):
    """List available playlist categories."""
    service = get_service()
    cats = service.get_categories(limit=limit)

    table = Table(title="Playlist Categories")
    table.add_column("Name", style="cyan")
    table.add_column("ID", style="dim")

    for cat in cats:
        table.add_row(cat["name"], cat["id"])

    console.print(table)


@cli.command("category-playlists")
@click.argument("category_id")
@click.option("--limit", "-l", default=10, help="Maximum playlists to show")
def category_playlists(category_id: str, limit: int):
    """Show playlists for a category."""
    service = get_service()
    playlists = service.get_category_playlists(category_id, limit=limit)

    table = Table(title=f"Playlists in '{category_id}'")
    table.add_column("Name", style="cyan")
    table.add_column("Tracks", justify="right")
    table.add_column("ID", style="dim")

    for pl in playlists:
        table.add_row(pl.name, str(pl.track_count), pl.id)

    console.print(table)


@cli.command("top-tracks")
@click.option(
    "--time-range",
    "-t",
    default="medium_term",
    type=click.Choice(["short_term", "medium_term", "long_term"]),
    help="Time range: short_term (4 weeks), medium_term (6 months), long_term (years)",
)
@click.option("--limit", "-l", default=20, help="Maximum tracks to show")
def top_tracks(time_range: str, limit: int):
    """Show your top tracks."""
    service = get_service()
    tracks = service.get_user_top_tracks(time_range=time_range, limit=limit)

    range_labels = {
        "short_term": "Last 4 Weeks",
        "medium_term": "Last 6 Months",
        "long_term": "All Time",
    }

    table = Table(title=f"Your Top Tracks ({range_labels[time_range]})")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Track", style="cyan")
    table.add_column("Artist(s)")
    table.add_column("Popularity", justify="right")

    for i, track in enumerate(tracks, 1):
        table.add_row(str(i), track.name, ", ".join(track.artists), str(track.popularity))

    console.print(table)


@cli.command("genres")
def genres():
    """List available genre seeds for recommendations."""
    service = get_service()
    genre_list = service.get_available_genres()

    console.print(Panel(", ".join(genre_list), title="Available Genres for Recommendations"))


@cli.command("recommend")
@click.option("--genre", "-g", multiple=True, help="Genre seed(s)")
@click.option("--track", "-t", multiple=True, help="Track ID seed(s)")
@click.option("--limit", "-l", default=10, help="Number of recommendations")
def recommend(genre: tuple, track: tuple, limit: int):
    """Get track recommendations based on seeds."""
    if not genre and not track:
        console.print("[red]Please provide at least one --genre or --track seed[/red]")
        raise SystemExit(1)

    service = get_service()
    tracks = service.get_recommendations(
        seed_genres=list(genre) if genre else None,
        seed_tracks=list(track) if track else None,
        limit=limit,
    )

    table = Table(title="Recommended Tracks")
    table.add_column("Track", style="cyan")
    table.add_column("Artist(s)")
    table.add_column("Album", style="dim")
    table.add_column("URI", style="dim")

    for t in tracks:
        table.add_row(t.name, ", ".join(t.artists), t.album, t.uri)

    console.print(table)


# -----------------------------------------------------------------------------
# Playlist Management Commands
# -----------------------------------------------------------------------------


@cli.command("create-playlist")
@click.argument("name")
@click.option("--description", "-d", default="", help="Playlist description")
@click.option("--public", is_flag=True, help="Make the playlist public")
def create_playlist(name: str, description: str, public: bool):
    """Create a new playlist."""
    service = get_service()
    playlist = service.create_playlist(name=name, description=description, public=public)

    console.print(
        Panel(
            f"[green]Playlist created successfully![/green]\n\n"
            f"Name: [bold]{playlist.name}[/bold]\n"
            f"ID: {playlist.id}\n"
            f"URL: {playlist.url}",
            title="New Playlist",
        )
    )


@cli.command("add-tracks")
@click.argument("playlist_id")
@click.argument("track_uris", nargs=-1)
def add_tracks(playlist_id: str, track_uris: tuple):
    """Add tracks to a playlist (provide track URIs)."""
    if not track_uris:
        console.print("[red]Please provide at least one track URI[/red]")
        raise SystemExit(1)

    service = get_service()
    service.add_tracks_to_playlist(playlist_id, list(track_uris))
    console.print(f"[green]Added {len(track_uris)} track(s) to playlist[/green]")


@cli.command("remove-tracks")
@click.argument("playlist_id")
@click.argument("track_uris", nargs=-1)
def remove_tracks(playlist_id: str, track_uris: tuple):
    """Remove tracks from a playlist (provide track URIs)."""
    if not track_uris:
        console.print("[red]Please provide at least one track URI[/red]")
        raise SystemExit(1)

    service = get_service()
    service.remove_tracks_from_playlist(playlist_id, list(track_uris))
    console.print(f"[green]Removed {len(track_uris)} track(s) from playlist[/green]")


@cli.command("duplicate-playlist")
@click.argument("source_id")
@click.option("--name", "-n", help="Name for the copy")
@click.option("--public", is_flag=True, help="Make the copy public")
def duplicate_playlist(source_id: str, name: str | None, public: bool):
    """Create a copy of an existing playlist."""
    service = get_service()

    console.print("[yellow]Duplicating playlist...[/yellow]")
    new_playlist = service.duplicate_playlist(source_id, new_name=name, public=public)

    console.print(
        Panel(
            f"[green]Playlist duplicated![/green]\n\n"
            f"Name: [bold]{new_playlist.name}[/bold]\n"
            f"Tracks: {new_playlist.track_count}\n"
            f"URL: {new_playlist.url}",
            title="Duplicated Playlist",
        )
    )


@cli.command("merge-playlists")
@click.argument("name")
@click.argument("playlist_ids", nargs=-1)
@click.option("--no-dedupe", is_flag=True, help="Keep duplicate tracks")
@click.option("--public", is_flag=True, help="Make merged playlist public")
def merge_playlists(name: str, playlist_ids: tuple, no_dedupe: bool, public: bool):
    """Merge multiple playlists into a new one."""
    if len(playlist_ids) < 2:
        console.print("[red]Please provide at least 2 playlist IDs to merge[/red]")
        raise SystemExit(1)

    service = get_service()

    console.print(f"[yellow]Merging {len(playlist_ids)} playlists...[/yellow]")
    new_playlist = service.merge_playlists(
        list(playlist_ids),
        new_name=name,
        deduplicate=not no_dedupe,
        public=public,
    )

    console.print(
        Panel(
            f"[green]Playlists merged![/green]\n\n"
            f"Name: [bold]{new_playlist.name}[/bold]\n"
            f"Total tracks: {new_playlist.track_count}\n"
            f"URL: {new_playlist.url}",
            title="Merged Playlist",
        )
    )


# -----------------------------------------------------------------------------
# Google Maps Commands
# -----------------------------------------------------------------------------


@cli.command("google-auth")
def google_auth():
    """Authenticate with Google Maps (opens browser)."""
    try:
        console.print("[yellow]Initiating Google authentication...[/yellow]")
        auth_handler = GoogleAuth()
        creds = auth_handler.get_credentials()
        console.print(
            Panel(
                "[green]Successfully authenticated with Google![/green]\n\n"
                "You can now use Google Maps commands.",
                title="Authentication Success",
            )
        )
    except Exception as e:
        console.print(f"[red]Authentication failed:[/red] {e}")
        raise SystemExit(1)


@cli.command("search-place")
@click.argument("query")
@click.option("--location", "-l", help="Location bias (e.g., 'Seattle, WA')")
def search_place(query: str, location: str | None):
    """Search for places."""
    service = get_google_service()
    places = service.search_place(query, location=location)

    if not places:
        console.print(f"[yellow]No places found for '{query}'[/yellow]")
        return

    table = Table(title=f"Place Search: '{query}'")
    table.add_column("Name", style="cyan")
    table.add_column("Address")
    table.add_column("Rating", justify="right")
    table.add_column("Place ID", style="dim")

    for place in places[:10]:  # Show top 10
        rating = f"{place.rating:.1f}" if place.rating else "N/A"
        table.add_row(place.name, place.formatted_address, rating, place.place_id)

    console.print(table)


@cli.command("create-places-list")
@click.argument("list_name")
@click.option("--description", "-d", default="", help="List description")
@click.option("--location", "-l", help="Location bias (e.g., 'Seattle, WA')")
@click.option("--file", "-f", type=click.File("r"), help="Read places from file")
def create_places_list(list_name: str, description: str, location: str | None, file):
    """Create a Google Maps saved places list from text input.

    Provide places as text (one per line), either via file or stdin.
    Supports formats:
    - Simple: "Restaurant Name"
    - With notes: "Restaurant Name - great pizza"
    - With notes in parentheses: "Restaurant Name (try the pasta)"
    """
    service = get_google_service()

    # Get text input
    if file:
        text = file.read()
    else:
        console.print("[yellow]Enter places (one per line). Press Ctrl+D when done:[/yellow]")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass
        text = "\n".join(lines)

    if not text.strip():
        console.print("[red]No places provided[/red]")
        raise SystemExit(1)

    console.print(f"[yellow]Creating list '{list_name}' and searching for places...[/yellow]")
    saved_list, errors = service.create_list_from_text(list_name, text, description, location)

    # Display results
    console.print(
        Panel(
            f"[green]List created successfully![/green]\n\n"
            f"Name: [bold]{saved_list.name}[/bold]\n"
            f"Places found: {len(saved_list.places)}\n"
            f"List ID: {saved_list.list_id}",
            title="New Places List",
        )
    )

    # Show found places
    if saved_list.places:
        table = Table(title="Places Added")
        table.add_column("#", justify="right", style="dim")
        table.add_column("Name", style="cyan")
        table.add_column("Address")
        table.add_column("Note")

        for i, place in enumerate(saved_list.places, 1):
            table.add_row(
                str(i),
                place.name,
                place.formatted_address[:50] + "..." if len(place.formatted_address) > 50 else place.formatted_address,
                place.note or "-",
            )
        console.print(table)

    # Show errors
    if errors:
        console.print("\n[yellow]Some places could not be found:[/yellow]")
        for error in errors:
            console.print(f"  - {error}")


@cli.command("show-places-list")
@click.argument("list_id")
def show_places_list(list_id: str):
    """Show places in a saved list."""
    service = get_google_service()
    saved_list = service.get_saved_list(list_id)

    if not saved_list:
        console.print(f"[red]List {list_id} not found[/red]")
        raise SystemExit(1)

    console.print(
        Panel(
            f"[bold]{saved_list.name}[/bold]\n{saved_list.description or 'No description'}",
            title="Places List",
        )
    )

    if not saved_list.places:
        console.print("[yellow]No places in this list[/yellow]")
        return

    table = Table(title=f"Places ({len(saved_list.places)})")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Name", style="cyan")
    table.add_column("Address")
    table.add_column("Note")

    for i, place in enumerate(saved_list.places, 1):
        table.add_row(str(i), place.name, place.formatted_address, place.note or "-")

    console.print(table)


@cli.command("list-all-places")
def list_all_places():
    """List all saved places lists."""
    service = get_google_service()
    lists = service.get_all_saved_lists()

    if not lists:
        console.print("[yellow]No saved places lists found[/yellow]")
        return

    table = Table(title="Your Saved Places Lists")
    table.add_column("Name", style="cyan")
    table.add_column("Places", justify="right")
    table.add_column("Description")
    table.add_column("ID", style="dim")

    for saved_list in lists:
        desc = saved_list.description[:40] + "..." if len(saved_list.description) > 40 else saved_list.description
        table.add_row(saved_list.name, str(len(saved_list.places)), desc, saved_list.list_id)

    console.print(table)


@cli.command("export-places-list")
@click.argument("list_id")
@click.option("--output", "-o", type=click.File("w"), help="Output file (default: stdout)")
@click.option("--no-notes", is_flag=True, help="Exclude notes from export")
def export_places_list(list_id: str, output, no_notes: bool):
    """Export a places list to text format."""
    service = get_google_service()
    text = service.export_list_to_text(list_id, include_notes=not no_notes)

    if not text:
        console.print(f"[red]List {list_id} not found[/red]")
        raise SystemExit(1)

    if output:
        output.write(text)
        console.print(f"[green]List exported to {output.name}[/green]")
    else:
        console.print(text)


@cli.command("add-place-to-list")
@click.argument("list_id")
@click.argument("place_query")
@click.option("--note", "-n", default="", help="Note for this place")
@click.option("--location", "-l", help="Location bias for search")
def add_place_to_list(list_id: str, place_query: str, note: str, location: str | None):
    """Add a place to an existing list."""
    service = get_google_service()

    # Search for the place
    places = service.search_place(place_query, location=location)
    if not places:
        console.print(f"[red]Could not find place: {place_query}[/red]")
        raise SystemExit(1)

    place = places[0]
    saved_list = service.add_place_to_list(list_id, place, note)

    console.print(
        Panel(
            f"[green]Place added![/green]\n\n"
            f"Added: [bold]{place.name}[/bold]\n"
            f"Address: {place.formatted_address}\n"
            f"Note: {note or 'None'}\n"
            f"List: {saved_list.name} ({len(saved_list.places)} places)",
            title="Place Added",
        )
    )


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
