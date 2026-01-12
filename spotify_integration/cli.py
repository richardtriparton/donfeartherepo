"""Command-line interface for Spotify integration."""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .service import SpotifyService
from .auth import SpotifyAuth


console = Console()


def get_service() -> SpotifyService:
    """Get an authenticated SpotifyService instance."""
    try:
        return SpotifyService()
    except ValueError as e:
        console.print(f"[red]Authentication Error:[/red] {e}")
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


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
