"""
Music Curator — Streamlit UI

Three tabs:
1. Add Track: Paste Instagram Reel URL → process pipeline
2. Library: View recent tracks, filter by genre
3. Flagged: Review tracks needing manual intervention
"""

import re
import streamlit as st
import time
from datetime import datetime
from typing import Optional

# Import our modules
from reel_extractor import extract_reel_info, download_reel_audio, download_audio_with_fallback, download_reel_video
from identifier import identify_track, is_multi_track_caption, looks_like_instagram_handle, identify_tracks_from_caption, identify_tracks_from_audio_windows
from genre import classify_genre, get_genre_display
from spotify_client import (
    get_spotify_client,
    search_track,
    get_artist_genres,
    get_or_create_playlist,
    add_to_playlist,
    add_to_instagems,
)
from db import (
    track_already_exists,
    delete_track,
    find_duplicates,
    init_db,
    insert_track,
    update_track,
    get_recent,
    get_flagged,
    get_stats,
    init_failed_identifications,
    log_failed_identification,
)
from config import validate_config, GENRE_SLUGS, GENRE_TAXONOMY, USER_MIRROR_PLAYLISTS
from vision_identifier import identify_tracks_from_video


# -----------------------------------------------------------------------------
# Page Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="DISCO — Music Curator",
    page_icon="static/disco_favicon.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)

from theme import apply_theme, login_header, stripes, sidebar_brand, ORANGE, MUTED, RUST, TEXT
apply_theme()



# -----------------------------------------------------------------------------
# Initialize
# -----------------------------------------------------------------------------
def init_app():
    """Initialize app state and database."""
    if "initialized" not in st.session_state:
        # Check config
        missing = validate_config()
        if missing:
            st.error(f"Missing environment variables: {', '.join(missing)}")
            st.info("Please set them in .env file and restart")
            st.stop()

        # Initialize database
        init_db()
        init_failed_identifications()
        st.session_state.initialized = True


init_app()


# -----------------------------------------------------------------------------
# Helper Functions
# -----------------------------------------------------------------------------
_REEL_RE = re.compile(
    r'^https?://(www\.)?instagram\.com/(reel|reels|p)/([A-Za-z0-9_-]+)'
)


def _parse_reel_id(line: str) -> str | None:
    m = _REEL_RE.match(line.strip())
    return m.group(3) if m else None


def _lookup_by_reel_id(reel_id: str) -> dict | None:
    from db import get_conn
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM tracks WHERE source_url LIKE ?",
            (f"%/{reel_id}%",)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def _render_pipeline_result(data: dict) -> None:
    """Compact result display for one track (used in multi-track expanders)."""
    st.markdown(f"**{data.get('track', 'Unknown')}**")
    st.markdown(f"*by {data.get('artist', 'Unknown')}*")
    if data.get("album"):
        st.caption(f"Album: {data['album']}")
    genre_display = data.get("genre_display") or get_genre_display(data.get("genre_slug", ""))
    confidence = data.get("genre_confidence", "unknown")
    conf_color = {"high": ORANGE, "low": "#E0A030", "manual": "#E5484D"}.get(confidence, MUTED)
    st.markdown(
        f"<span style='background-color:{conf_color}20;color:{conf_color};"
        f"padding:0.2rem 0.5rem;font-size:0.8rem'>"
        f"{genre_display} ({confidence})</span>",
        unsafe_allow_html=True,
    )
    with st.expander("RAW RECORD"):
        st.json(data)


def process_reel_pipeline(url: str, mirror_playlist_id: str | None = None) -> dict:
    """
    Run the full pipeline for an Instagram Reel URL.

    Returns result dict with keys:
    - success: bool
    - data: dict with track info and processing results
    - error: str (if success=False)
    """
    try:
        # Step 1: Extract reel info + download audio for fingerprinting
        with st.status("Extracting reel info...", expanded=True) as status:
            info = extract_reel_info(url)
            import tempfile, os
            tmpdir = tempfile.mkdtemp()
            try:
                import yt_dlp, glob
                ydl_opts = {
                    "cookiesfrombrowser": ("chrome",),
                    "format": "bestaudio/best",
                    "outtmpl": os.path.join(tmpdir, "%(id)s.%(ext)s"),
                    "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}],
                    "quiet": True,
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.extract_info(url, download=True)
                mp3_files = glob.glob(os.path.join(tmpdir, "*.mp3"))
                audio_path = mp3_files[0] if mp3_files else None
                print(f"Audio path: {audio_path}, files: {os.listdir(tmpdir)}")
            except Exception as e:
                print(f"Audio download failed: {e}")
                audio_path = None

            # Also download video for parallel vision identification
            video_path = None
            try:
                video_path = download_reel_video(url, tmpdir)
            except Exception as e:
                print(f"Video download failed: {e}")
            status.update(label="Extracting reel info...", state="complete")

        # Step 2: Identify track (check for multi-track)
        with st.status("Identifying track...", expanded=True) as status:
            from identifier import identify_parallel, identify_tracks_from_caption
            
            # First check caption for multiple tracks (fast, no media needed)
            caption_tracks = identify_tracks_from_caption(info)
            if len(caption_tracks) > 1:
                # Multi-track reel detected via caption
                identification = {
                    "artist": None,
                    "track": None,
                    "album": None,
                    "id_method": "multi_track_caption",
                    "confidence": "high",
                    "multi_track": True,
                }
            else:
                # Single track or no tracks - use original identify_track
                identification = identify_track(info, audio_path=None)
                # If caption parse failed, run Whisper + Vision in parallel
                if not identification.get("artist") or not identification.get("track"):
                    if not identification.get("multi_track"):
                        parallel_result = identify_parallel(audio_path, video_path)
                        if parallel_result:
                            identification = parallel_result
                        else:
                            # Fall back to audio fingerprinting
                            identification = identify_track(info, audio_path)
                # Also trigger vision if caption parse returned an IG handle as artist
                if (not identification.get("multi_track")
                        and identification.get("id_method") == "caption"
                        and looks_like_instagram_handle(identification.get("artist", ""))):
                    identification["multi_track"] = True

            if identification.get("multi_track"):
                status.update(label="Multi-track reel detected — extracting from caption...", state="complete")
                
                # caption_tracks already computed above
                
                # Step 1b: Detect expected track count from caption (e.g., "3 tracks", "top 5 songs")
                import re
                expected_tracks = 0
                caption_text = (info.get("description") or "") + "\n" + (info.get("title") or "")
                match = re.search(r'\b(\d+)\s+(?:tracks?|songs?)\b', caption_text, re.IGNORECASE)
                if match:
                    expected_tracks = int(match.group(1))
                match = re.search(r'\btop\s+(\d+)\s+(?:tracks?|songs?)\b', caption_text, re.IGNORECASE)
                if match:
                    expected_tracks = int(match.group(1))
                
                # Step 2: Get tracks from vision (video frames) as fallback
                vision_tracks = []
                try:
                    video_path = download_reel_video(url, tmpdir)
                    vision_tracks = identify_tracks_from_video(video_path)
                except Exception as e:
                    print(f"[pipeline] Vision extraction failed: {e}")
                
                # Step 3: Merge caption + vision, deduplicate with fuzzy matching
                import re
                
                def _edit_distance(a: str, b: str) -> int:
                    """Levenshtein distance for fuzzy matching."""
                    if a == b:
                        return 0
                    if len(a) < len(b):
                        a, b = b, a
                    prev = list(range(len(b) + 1))
                    for i, ca in enumerate(a):
                        curr = [i + 1]
                        for j, cb in enumerate(b):
                            curr.append(min(prev[j] + (ca != cb), curr[-1] + 1, prev[j + 1] + 1))
                        prev = curr
                    return prev[-1]
                
                def _norm(s: str) -> str:
                    return re.sub(r'[^a-z0-9]', '', s.strip().lower())
                
                def _track_key(track_dict: dict) -> str:
                    """Normalized track name for matching."""
                    return _norm(track_dict.get("track") or "")
                
                def _artist_key(track_dict: dict) -> str:
                    """Normalized artist name for matching."""
                    return _norm(track_dict.get("artist") or "")
                
                # Deduplication: group by track name, keep best artist per track
                # Strategy: caption tracks have priority, but vision may have better artist names
                track_groups = {}  # track_key -> list of track dicts
                
                for t in caption_tracks + vision_tracks:
                    tkey = _track_key(t)
                    if not tkey:
                        continue
                    if tkey not in track_groups:
                        track_groups[tkey] = []
                    track_groups[tkey].append(t)
                
                merged_tracks = []
                for tkey, candidates in track_groups.items():
                    # Pick the candidate with the longest/most complete artist name
                    best = max(candidates, key=lambda c: len(_artist_key(c)))
                    merged_tracks.append(best)
                
                # Step 4: Audio windowing fallback if we have fewer tracks than expected
                if expected_tracks and len(merged_tracks) < expected_tracks and audio_path:
                    status.update(label=f"Caption found {len(merged_tracks)}/{expected_tracks} tracks — trying audio fingerprinting...", state="running")
                    audio_tracks = identify_tracks_from_audio_windows(
                        audio_path, 
                        expected_tracks=expected_tracks,
                        max_shazam_calls=6
                    )
                    # Add audio tracks to groups and re-merge
                    for t in audio_tracks:
                        tkey = _track_key(t)
                        if not tkey:
                            continue
                        if tkey not in track_groups:
                            track_groups[tkey] = []
                        track_groups[tkey].append(t)
                    
                    # Re-merge
                    merged_tracks = []
                    for tkey, candidates in track_groups.items():
                        best = max(candidates, key=lambda c: len(_artist_key(c)))
                        merged_tracks.append(best)
                
                if not merged_tracks:
                    # Cleanup temp files
                    if tmpdir and os.path.exists(tmpdir):
                        import shutil
                        shutil.rmtree(tmpdir, ignore_errors=True)
                    return {"success": False, "error": "No tracks identified from caption, video frames, or audio"}
                
                status.update(label=f"Found {len(merged_tracks)} unique tracks", state="complete")
                
                # Process each track through the normal pipeline
                results = []
                for track_info in merged_tracks:
                    artist = track_info.get("artist")
                    track = track_info.get("track")
                    # Skip if already in DB (by artist+track)
                    existing = track_already_exists(artist, track)
                    if existing:
                        results.append({
                            "success": False,
                            "duplicate": True,
                            "existing": existing,
                            "data": {
                                "artist": artist,
                                "track": track,
                                "id_method": track_info.get("id_method"),
                            }
                        })
                        continue
                    result = process_single_track(url, track_info, info)
                    results.append(result)
                
                # Cleanup temp files
                if tmpdir and os.path.exists(tmpdir):
                    import shutil
                    shutil.rmtree(tmpdir, ignore_errors=True)
                
                return {
                    "success": True,
                    "multi_track": True,
                    "results": results
                }
            
            # Single track processing (original logic)
            artist = identification.get("artist")
            track = identification.get("track")
            album = identification.get("album")
            id_method = identification.get("id_method")
            status.update(label="Identifying track...", state="complete")

        if not artist or not track:
            # Vision fallback — try reading album art / text overlay from video frames
            with st.status("Caption/audio failed — trying vision fallback...", expanded=True) as status:
                try:
                    video_path = download_reel_video(url, tmpdir)
                    vision_tracks = identify_tracks_from_video(video_path)
                    if vision_tracks:
                        # Take the first (or only) result
                        vision_hit = vision_tracks[0]
                        artist = vision_hit.get("artist")
                        track = vision_hit.get("track")
                        album = vision_hit.get("album")
                        id_method = "vision"
                        identification = vision_hit
                        status.update(label=f"Vision found: {artist} - {track}", state="complete")
                    else:
                        status.update(label="Vision found nothing", state="error")
                except Exception as vision_err:
                    print(f"[pipeline] Vision fallback failed: {vision_err}")
                    status.update(label="Vision fallback failed", state="error")

        if not artist or not track:
            # Cleanup temp files
            if tmpdir and os.path.exists(tmpdir):
                import shutil
                shutil.rmtree(tmpdir, ignore_errors=True)
            return {
                "success": False,
                "error": f"Could not identify track: {identification.get('error', 'Unknown error')}",
                "partial_data": {
                    "source_url": url,
                    "captured_at": datetime.utcnow().isoformat() + "Z",
                    "identification": identification,
                    "extractor_info": info,
                }
            }

        # Dupe check
        existing = track_already_exists(artist, track)
        if existing:
            st.warning(f"⚠️ Already in library: **{track}** by {artist}")
            st.caption(f"Added {existing.get('captured_at', '')[:10]} · Playlist: {existing.get('genre_slug', 'unknown')}")
            return {"success": False, "duplicate": True, "existing": existing}

        # Step 3: Search Spotify
        with st.status("Searching Spotify...", expanded=True) as status:
            spotify_track = search_track(artist, track)
            spotify_found = spotify_track is not None
            spotify_track_id = spotify_track["id"] if spotify_track else None
            spotify_uri = spotify_track["uri"] if spotify_track else None
            status.update(label="Searching Spotify...", state="complete")

        # Step 4: Get artist genres if track found
        spotify_genres = []
        if spotify_found and spotify_track_id:
            # Get artist ID from track
            artist_id = spotify_track["artists"][0]["id"]
            spotify_genres = get_artist_genres(artist_id)

        # Step 5: Classify genre
        with st.status("Classifying genre...", expanded=True) as status:
            caption = info.get("description", "") + "\n" + info.get("title", "")
            genre_result = classify_genre(
                artist=artist,
                track=track,
                album=album,
                spotify_genres=spotify_genres,
                caption=caption,
            )
            genre_slug = genre_result["genre_slug"]
            genre_source = genre_result["genre_source"]
            genre_confidence = genre_result["genre_confidence"]
            reasoning = genre_result.get("reasoning", "")
            status.update(label="Classifying genre...", state="complete")

        # Step 6: Route to Spotify (unless flagged for review)
        playlist_id = None
        added_to_spotify = 0
        flagged = 0
        flag_reason = None

        if genre_slug == "other" or genre_confidence == "low":
            flagged = 1
            flag_reason = "Low confidence classification or 'other' genre"
        elif not spotify_found:
            flagged = 1
            flag_reason = "Track not found on Spotify"
        else:
            # Try to add to playlist
            playlist_id = get_or_create_playlist(genre_slug)
            if playlist_id:
                added_to_spotify = add_to_playlist(playlist_id, spotify_uri)
                if added_to_spotify:
                    add_to_instagems(spotify_uri, playlist_id=mirror_playlist_id)
                else:
                    flagged = 1
                    flag_reason = "Failed to add track to playlist"
            else:
                flagged = 1
                flag_reason = f"Could not get/create playlist for genre {genre_slug}"

        # Step 7: Persist to database
        track_record = {
            "source_url": url,
            "artist": artist,
            "track": track,
            "album": album,
            "id_method": id_method,
            "spotify_found": int(spotify_found),
            "spotify_track_id": spotify_track_id,
            "spotify_uri": spotify_uri,
            "spotify_genres": spotify_genres,
            "genre_slug": genre_slug,
            "genre_source": genre_source,
            "genre_confidence": genre_confidence,
            "playlist_id": playlist_id,
            "added_to_spotify": added_to_spotify,
            "flagged": flagged,
            "flag_reason": flag_reason,
            "notes": reasoning,  # Store LLM reasoning in notes
            "captured_at": datetime.utcnow().isoformat() + "Z",
        }

        track_id = insert_track(track_record)

        # Cleanup temp files
        if tmpdir and os.path.exists(tmpdir):
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)

        return {
            "success": True,
            "data": {
                "track_id": track_id,
                "artist": artist,
                "track": track,
                "album": album,
                "genre_slug": genre_slug,
                "genre_display": get_genre_display(genre_slug),
                "genre_confidence": genre_confidence,
                "genre_source": genre_source,
                "reasoning": reasoning,
                "spotify_found": spotify_found,
                "spotify_track_id": spotify_track_id,
                "playlist_id": playlist_id,
                "added_to_spotify": added_to_spotify,
                "flagged": flagged,
                "flag_reason": flag_reason,
                "id_method": id_method,
                "captured_at": track_record["captured_at"],
            }
        }

    except Exception as e:
        # Cleanup temp files on error
        if 'tmpdir' in locals() and tmpdir and os.path.exists(tmpdir):
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)
        return {
            "success": False,
            "error": str(e),
            "partial_data": locals().get("info", {})
        }


def process_single_track(source_url: str, track_info: dict, reel_info: dict) -> dict:
    """
    Run Spotify search -> genre classification -> DB insert for one identified track.
    Returns result dict (same shape as single-track pipeline result).
    """
    artist = track_info.get("artist")
    track = track_info.get("track")
    album = track_info.get("album")
    id_method = track_info.get("id_method", "vision")

    # Step 1: Search Spotify
    with st.status(f"Searching Spotify: {artist} - {track}...", expanded=True) as status:
        spotify_track = search_track(artist, track)
        spotify_found = spotify_track is not None
        spotify_track_id = spotify_track["id"] if spotify_track else None
        spotify_uri = spotify_track["uri"] if spotify_track else None
        status.update(label=f"Searching Spotify: {artist} - {track}...", state="complete")

    # Step 2: Get artist genres if track found
    spotify_genres = []
    if spotify_found and spotify_track_id:
        artist_id = spotify_track["artists"][0]["id"]
        spotify_genres = get_artist_genres(artist_id)

    # Step 3: Classify genre
    with st.status(f"Classifying genre: {artist} - {track}...", expanded=True) as status:
        caption = reel_info.get("description", "") + "\n" + reel_info.get("title", "")
        genre_result = classify_genre(
            artist=artist,
            track=track,
            album=album,
            spotify_genres=spotify_genres,
            caption=caption,
        )
        genre_slug = genre_result["genre_slug"]
        genre_source = genre_result["genre_source"]
        genre_confidence = genre_result["genre_confidence"]
        reasoning = genre_result.get("reasoning", "")
        status.update(label=f"Classifying genre: {artist} - {track}...", state="complete")

    # Step 4: Route to Spotify (unless flagged for review)
    playlist_id = None
    added_to_spotify = 0
    flagged = 0
    flag_reason = None

    # For multi-track reels, add all tracks to instaGems regardless of genre
    # Only flag if not found on Spotify
    if not spotify_found:
        flagged = 1
        flag_reason = "Track not found on Spotify"
    else:
        # Try to add to genre playlist
        playlist_id = get_or_create_playlist(genre_slug)
        if playlist_id:
            added_to_spotify = add_to_playlist(playlist_id, spotify_uri)
            if added_to_spotify:
                add_to_instagems(spotify_uri, playlist_id=mirror_playlist_id)
            else:
                flagged = 1
                flag_reason = "Failed to add track to playlist"
        else:
            flagged = 1
            flag_reason = f"Could not get/create playlist for genre {genre_slug}"

    # Step 5: Persist to database
    track_record = {
        "source_url": source_url,
        "artist": artist,
        "track": track,
        "album": album,
        "id_method": id_method,
        "spotify_found": int(spotify_found),
        "spotify_track_id": spotify_track_id,
        "spotify_uri": spotify_uri,
        "spotify_genres": spotify_genres,
        "genre_slug": genre_slug,
        "genre_source": genre_source,
        "genre_confidence": genre_confidence,
        "playlist_id": playlist_id,
        "added_to_spotify": added_to_spotify,
        "flagged": flagged,
        "flag_reason": flag_reason,
        "notes": reasoning,
        "captured_at": datetime.utcnow().isoformat() + "Z",
    }

    track_id = insert_track(track_record)

    return {
        "success": True,
        "data": {
            "track_id": track_id,
            "artist": artist,
            "track": track,
            "album": album,
            "genre_slug": genre_slug,
            "genre_display": get_genre_display(genre_slug),
            "genre_confidence": genre_confidence,
            "genre_source": genre_source,
            "reasoning": reasoning,
            "spotify_found": spotify_found,
            "spotify_track_id": spotify_track_id,
            "playlist_id": playlist_id,
            "added_to_spotify": added_to_spotify,
            "flagged": flagged,
            "flag_reason": flag_reason,
            "id_method": id_method,
            "captured_at": track_record["captured_at"],
            "timestamp_found": track_info.get("timestamp_found"),
        }
    }


def render_track_card(track: dict, show_actions: bool = False, context: str = 'default'):
    """Render a track as a card."""
    # Determine card color based on status
    if track.get("flagged"):
        border_color = "#ff4444"
        bg_color = "#440000"
    elif track.get("added_to_spotify"):
        border_color = "#FF8A3D"
        bg_color = "#004400"
    elif track.get("spotify_found"):
        border_color = "#E0A030"
        bg_color = "#444400"
    else:
        border_color = "#888888"
        bg_color = "#222222"

    st.markdown(f"""
    <div style="
        border: 2px solid {border_color};
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        background-color: {bg_color};
    ">
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown(f"**{track['track']}**")
        st.markdown(f"*by {track['artist']}*")
        if track.get("album"):
            st.caption(f"Album: {track['album']}")
        if track.get("source_url"):
            st.markdown(f"[📸 View Reel]({track['source_url']})", unsafe_allow_html=True)

        # Genre badge
        genre_display = track.get("genre_display") or get_genre_display(track.get("genre_slug", ""))
        confidence = track.get("genre_confidence", "unknown")
        confidence_color = {
            "high": "#FF8A3D",
            "low": "#E0A030",
            "manual": "#ff4444",
        }.get(confidence, "#888888")
        st.markdown(
            f"<span style='background-color: {confidence_color}20; "
            f"color: {confidence_color}; padding: 0.2rem 0.5rem; "
            f"border-radius: 0.3rem; font-size: 0.8rem;'>"
            f"{genre_display} ({confidence})</span>",
            unsafe_allow_html=True,
        )

        if track.get("reasoning"):
            with st.expander("See classification reasoning"):
                st.write(track["reasoning"])

    with col2:
        if track.get("spotify_found"):
            st.success("✓ Spotify")
        else:
            st.error("✗ Not on Spotify")

        if track.get("added_to_spotify"):
            st.success("✓ Added")
        elif track.get("flagged"):
            st.warning("⚠ Flagged")
        else:
            st.info("○ Pending")

        if track.get("playlist_id"):
            st.caption(f"Playlist: {track.get('genre_slug', '')}")

    if show_actions:
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button(f"🗑 Delete", key=f"del_{context}_{track['id']}"):
                st.session_state[f"confirm_del_{track['id']}"] = True
            if st.session_state.get(f"confirm_del_{track['id']}"):
                st.warning(f"Delete **{track['track']}** by {track['artist']}?")
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button("✅ Yes, delete", key=f"yes_del_{context}_{track['id']}"):
                        delete_track(track['id'])
                        st.session_state.pop(f"confirm_del_{track['id']}", None)
                        st.success("Deleted.")
                        st.rerun()
                with col_no:
                    if st.button("❌ Cancel", key=f"no_del_{context}_{track['id']}"):
                        st.session_state.pop(f"confirm_del_{track['id']}", None)
                        st.rerun()
        with col2:
            if track.get("flagged"):
                if st.button(f"✅ Resolve", key=f"resolve_{context}_{track['id']}"):
                    st.session_state[f"resolving_{track['id']}"] = True
            if st.session_state.get(f"resolving_{track['id']}"):
                genre_options = list(GENRE_TAXONOMY.keys())
                selected = st.selectbox(
                    "Select genre",
                    options=genre_options,
                    format_func=lambda s: GENRE_TAXONOMY[s],
                    key=f"genre_sel_{context}_{track['id']}"
                )
                col_confirm, col_cancel = st.columns(2)
                with col_confirm:
                    if st.button("✅ Confirm & Add", key=f"confirm_{context}_{track['id']}"):
                        from spotify_client import get_or_create_playlist, add_to_playlist, add_to_instagems
                        playlist_id = get_or_create_playlist(selected)
                        if playlist_id and track.get("spotify_track_id"):
                            uri = f"spotify:track:{track['spotify_track_id']}"
                            add_to_playlist(playlist_id, uri)
                            _mirror = USER_MIRROR_PLAYLISTS.get(
                                st.session_state.get("operator_select", "dp"),
                                USER_MIRROR_PLAYLISTS["dp"])
                            add_to_instagems(uri, playlist_id=_mirror)
                            update_track(track['id'],
                                genre_slug=selected,
                                genre_confidence="manual",
                                genre_source="manual",
                                playlist_id=playlist_id,
                                added_to_spotify=1,
                                flagged=0,
                                flag_reason=None
                            )
                        st.session_state.pop(f"resolving_{track['id']}", None)
                        st.rerun()
                with col_cancel:
                    if st.button("❌ Cancel", key=f"cancel_res_{context}_{track['id']}"):
                        st.session_state.pop(f"resolving_{track['id']}", None)
                        st.rerun()
        with col3:
            if st.button(f"🚫 Wrong ID", key=f"wrong_{context}_{track['id']}"):
                st.session_state[f"correcting_{track['id']}"] = True
            if st.session_state.get(f"correcting_{track['id']}"):
                st.warning(f"Correct identification for this track:")
                correct_artist = st.text_input("Correct artist", value=track.get("artist", ""), key=f"cart_{context}_{track['id']}")
                correct_track = st.text_input("Correct track", value=track.get("track", ""), key=f"ctrk_{context}_{track['id']}")
                correct_notes = st.text_input("Notes (optional)", key=f"cnotes_{context}_{track['id']}")
                col_save, col_cancel = st.columns(2)
                with col_save:
                    if st.button("💾 Save correction", key=f"save_corr_{context}_{track['id']}"):
                        if correct_artist and correct_track:
                            # Log the wrong identification
                            log_failed_identification(
                                track_id=track["id"],
                                wrong_artist=track.get("artist", ""),
                                wrong_track=track.get("track", ""),
                                correct_artist=correct_artist,
                                correct_track=correct_track,
                                id_method=track.get("id_method", "unknown"),
                                source_url=track.get("source_url", ""),
                                notes=correct_notes or None,
                            )
                            # Update the track record
                            update_track(track["id"],
                                artist=correct_artist,
                                track=correct_track,
                                flagged=1,
                                flag_reason="Corrected — re-classify manually",
                            )
                            st.session_state.pop(f"correcting_{track['id']}", None)
                            st.success(f"Correction saved. Track flagged for re-classification.")
                            st.rerun()
                        else:
                            st.error("Both artist and track are required.")
                with col_cancel:
                    if st.button("❌ Cancel", key=f"cancel_corr_{context}_{track['id']}"):
                        st.session_state.pop(f"correcting_{track['id']}", None)
                        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Main App
# -----------------------------------------------------------------------------
def main():

    # Login check
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if not st.session_state.logged_in:
        login_header()
        import os
        from dotenv import load_dotenv
        load_dotenv('/home/dp/projects/music-curator/.env')
        _, col, _ = st.columns([1, 1, 1])
        with col:
            password = st.text_input("Password", type="password", placeholder="Enter password", label_visibility="collapsed")
            if st.button("Enter", use_container_width=True):
                if password == os.getenv("DISCO_PASSWORD", ""):
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Incorrect password")
        st.stop()  # Stop further execution if not logged in

    # Compute stats once for sidebar and tabs
    stats = get_stats()

    # Sidebar
    with st.sidebar:
        sidebar_brand()
        stripes()

        # Operator
        active_user = st.radio("OPERATOR", ["dp", "mb"], horizontal=True,
                               key="operator_select")
        mirror_playlist_id = USER_MIRROR_PLAYLISTS.get(
            active_user, USER_MIRROR_PLAYLISTS["dp"])

        # Signal chain
        st.markdown(
            f'<div style="margin:16px 0 8px;font-size:11px;text-transform:uppercase;'
            f'letter-spacing:0.16em;color:{MUTED}">SIGNAL CHAIN</div>'
            f'<div style="font-size:12px;color:{TEXT};margin:4px 0">'
            f'<span style="color:{ORANGE};font-family:\'Michroma\',sans-serif">01</span>'
            f' Caption parse</div>'
            f'<div style="font-size:12px;color:{TEXT};margin:4px 0">'
            f'<span style="color:{ORANGE};font-family:\'Michroma\',sans-serif">02</span>'
            f' Frame vision</div>'
            f'<div style="font-size:12px;color:{TEXT};margin:4px 0">'
            f'<span style="color:{ORANGE};font-family:\'Michroma\',sans-serif">03</span>'
            f' Audio fingerprint</div>'
            f'<div style="font-size:12px;color:{TEXT};margin:4px 0">'
            f'<span style="color:{ORANGE};font-family:\'Michroma\',sans-serif">04</span>'
            f' Shazam fallback</div>',
            unsafe_allow_html=True,
        )

        # Logged — compact tiles
        st.markdown(
            f'<div style="margin:16px 0 8px;font-size:11px;text-transform:uppercase;'
            f'letter-spacing:0.16em;color:{MUTED}">LOGGED</div>'
            f'<div style="display:flex;gap:6px">'
            f'<div style="flex:1;border:1px solid {RUST};padding:8px 4px;text-align:center">'
            f'<div style="font-family:\'Michroma\',sans-serif;font-size:20px;'
            f'color:{ORANGE}">{stats["total"]}</div>'
            f'<div style="font-size:10px;color:{MUTED};text-transform:uppercase;'
            f'letter-spacing:0.12em;margin-top:2px">TRACKS</div></div>'
            f'<div style="flex:1;border:1px solid {RUST};padding:8px 4px;text-align:center">'
            f'<div style="font-family:\'Michroma\',sans-serif;font-size:20px;'
            f'color:{ORANGE}">{stats["added_to_spotify"]}</div>'
            f'<div style="font-size:10px;color:{MUTED};text-transform:uppercase;'
            f'letter-spacing:0.12em;margin-top:2px">ON SPOTIFY</div></div>'
            f'<div style="flex:1;border:1px solid {RUST};padding:8px 4px;text-align:center">'
            f'<div style="font-family:\'Michroma\',sans-serif;font-size:20px;'
            f'color:#E0A030">{stats["flagged"]}</div>'
            f'<div style="font-size:10px;color:{MUTED};text-transform:uppercase;'
            f'letter-spacing:0.12em;margin-top:2px">FLAGGED</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # By Genre — bar chart
        if stats["by_genre"]:
            max_count = max(stats["by_genre"].values())
            genre_html = (
                f'<div style="margin:16px 0 8px;font-size:11px;text-transform:uppercase;'
                f'letter-spacing:0.16em;color:{MUTED}">BY GENRE</div>'
            )
            for genre, count in stats["by_genre"].items():
                display = get_genre_display(genre)
                pct = (count / max_count * 100) if max_count > 0 else 0
                genre_html += (
                    f'<div style="display:flex;justify-content:space-between;'
                    f'font-size:12px;margin:4px 0 2px">'
                    f'<span style="color:{TEXT}">{display}</span>'
                    f'<span style="color:{MUTED}">{count}</span></div>'
                    f'<div style="height:4px;background:{RUST};margin-bottom:6px">'
                    f'<div style="height:4px;background:{ORANGE};'
                    f'width:{pct:.0f}%"></div></div>'
                )
            st.markdown(genre_html, unsafe_allow_html=True)

        # Mirror label
        mirror_name = "instaGems" if active_user == "dp" else "meggyInstaGems"
        st.markdown(
            f'<div style="margin-top:24px;font-size:12px;color:{MUTED};'
            f'letter-spacing:0.08em">MIRROR \u00b7 {mirror_name}</div>',
            unsafe_allow_html=True,
        )

    # Main header
    st.markdown(
        f'<h1 style="font-size:28px;margin:0">INTERCEPT</h1>'
        f'<p style="color:{MUTED};font-size:15px;margin:4px 0 12px">'
        f'Paste reel links. Disco finds each track, classifies it and files it to Spotify.</p>'
        f'<hr style="border:none;border-top:1px solid {RUST};margin:0 0 16px">',
        unsafe_allow_html=True,
    )

    # Tabs
    flagged_n = stats["flagged"]
    tab1, tab2, tab3 = st.tabs(["INTERCEPT", "LIBRARY", f"FLAGGED \u00b7 {flagged_n}"])

    # Tab 1: Intercept
    with tab1:
        left_col, right_col = st.columns(2, gap="large")

        # --- LEFT: INCOMING panel ---
        with left_col:
            with st.container(border=True):
                st.markdown(
                    f'<div style="font-family:\'Michroma\',sans-serif;font-size:14px;'
                    f'color:{ORANGE};letter-spacing:0.16em;text-transform:uppercase;'
                    f'margin-bottom:8px">INCOMING</div>',
                    unsafe_allow_html=True,
                )

                urls_text = st.text_area(
                    "Reel links, one per line",
                    height=120,
                    key="incoming_urls",
                )

                lines = [l.strip() for l in urls_text.split("\n") if l.strip()] if urls_text else []
                ready_urls = []
                validation_html = ""

                for line in lines:
                    reel_id = _parse_reel_id(line)
                    if reel_id is None:
                        truncated = line[:50] + ("..." if len(line) > 50 else "")
                        validation_html += (
                            f'<div style="font-size:12px;margin:4px 0">'
                            f'<span style="color:#E5484D;font-weight:600">NOT A REEL</span> '
                            f'<span style="color:{MUTED}">{truncated}'
                            f' — paste a link to a reel or post</span></div>'
                        )
                    else:
                        existing = _lookup_by_reel_id(reel_id)
                        if existing:
                            artist = existing.get("artist", "Unknown")
                            track_name = existing.get("track", "Unknown")
                            captured = existing.get("captured_at", "")
                            try:
                                dt = datetime.fromisoformat(captured)
                                date_str = dt.strftime("%b %d")
                            except (ValueError, TypeError):
                                date_str = ""
                            validation_html += (
                                f'<div style="font-size:12px;margin:4px 0">'
                                f'<span style="color:#E0A030;font-weight:600">LOGGED</span> '
                                f'<span style="color:{MUTED}">Already in the library: '
                                f'{artist} \u2014 {track_name}'
                                f'{", logged " + date_str if date_str else ""}</span></div>'
                            )
                        else:
                            ready_urls.append(line)
                            validation_html += (
                                f'<div style="font-size:12px;margin:4px 0">'
                                f'<span style="color:{ORANGE};font-weight:600">READY</span> '
                                f'<span style="color:{TEXT}">{reel_id}</span></div>'
                            )

                if validation_html:
                    st.markdown(validation_html, unsafe_allow_html=True)

                n_ready = len(ready_urls)
                btn_label = (
                    f"INTERCEPT {n_ready} SIGNAL{'S' if n_ready != 1 else ''}"
                    if n_ready > 0 else "INTERCEPT 0 SIGNALS"
                )
                process_clicked = st.button(
                    btn_label, type="primary",
                    disabled=(n_ready == 0),
                )

                # Recent intercepts
                st.markdown(
                    f'<div style="margin-top:20px;font-size:11px;text-transform:uppercase;'
                    f'letter-spacing:0.16em;color:{MUTED};margin-bottom:8px">'
                    f'RECENT INTERCEPTS</div>',
                    unsafe_allow_html=True,
                )
                recent = get_recent(5)
                recent_html = ""
                for i, t in enumerate(recent):
                    artist = t.get("artist", "Unknown")
                    track_name = t.get("track", "Unknown")
                    genre_disp = get_genre_display(t.get("genre_slug", ""))
                    captured = t.get("captured_at", "")
                    try:
                        dt = datetime.fromisoformat(captured)
                        date_str = dt.strftime("%b %d")
                    except (ValueError, TypeError):
                        date_str = ""
                    sep = f'border-top:1px solid {RUST};' if i > 0 else ''
                    recent_html += (
                        f'<div style="{sep}padding:6px 0;display:flex;'
                        f'justify-content:space-between;align-items:center">'
                        f'<span style="font-size:13px;color:{TEXT}">'
                        f'{artist} \u2014 {track_name}</span>'
                        f'<span style="font-size:12px;color:{MUTED};white-space:nowrap;'
                        f'margin-left:8px">'
                        f'{genre_disp} \u00b7 {date_str}</span></div>'
                    )
                if recent_html:
                    st.markdown(recent_html, unsafe_allow_html=True)
                else:
                    st.markdown(
                        f'<div style="font-size:12px;color:{MUTED}">No tracks yet.</div>',
                        unsafe_allow_html=True,
                    )

        # --- RIGHT: results (Part C will implement SIGNAL LOCK) ---
        with right_col:
            if process_clicked and ready_urls:
                for url_i, url in enumerate(ready_urls):
                    if len(ready_urls) > 1:
                        st.caption(f"Reel {url_i + 1} of {len(ready_urls)}")
                    result = process_reel_pipeline(url, mirror_playlist_id=mirror_playlist_id)

                    if result["success"]:
                        if result.get("multi_track"):
                            st.markdown(
                                f"<div class='info-box'>"
                                f"<strong>Multi-track Reel</strong><br>"
                                f"Found {len(result['results'])} tracks</div>",
                                unsafe_allow_html=True,
                            )
                            for j, track_result in enumerate(result["results"]):
                                with st.expander(
                                    f"Track {j+1}: {track_result['data']['track']}"
                                    f" by {track_result['data']['artist']}",
                                    expanded=True,
                                ):
                                    _render_pipeline_result(track_result["data"])
                        else:
                            data = result["data"]
                            if data["flagged"]:
                                st.markdown(
                                    f"<div class='warning-box'>"
                                    f"<strong>Flagged for Review</strong><br>"
                                    f"Reason: {data['flag_reason']}</div>",
                                    unsafe_allow_html=True,
                                )
                            elif data["added_to_spotify"]:
                                st.markdown(
                                    f"<div class='success-box'>"
                                    f"<strong>Added to Spotify</strong><br>"
                                    f"Genre: {data['genre_display']} "
                                    f"({data['genre_confidence']})</div>",
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.caption("Track processed but not added to Spotify")
                            with st.expander("RAW RECORD"):
                                st.json(data)

                    elif result.get("duplicate"):
                        pass
                    elif result.get("audd_quota_exhausted"):
                        st.error("AudD quota exhausted")
                        st.caption(
                            "AcoustID (free) is still active but has a smaller catalog. "
                            "To restore full fingerprinting, renew your AudD plan at audd.io."
                        )
                    else:
                        st.error(f"Processing failed: {result.get('error', 'Unknown error')}")
                        if result.get("partial_data"):
                            with st.expander("RAW RECORD"):
                                st.json(result["partial_data"])
            else:
                st.markdown(
                    f'<div style="font-size:13px;color:{MUTED};padding:16px">'
                    f'Standing by.</div>',
                    unsafe_allow_html=True,
                )

    # Tab 2: Library
    with tab2:
        st.subheader("Track Library")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            genre_filter = st.selectbox(
                "Filter by genre",
                options=["All"] + [get_genre_display(g) for g in GENRE_SLUGS],
                index=0
            )
        with col2:
            show_flagged = st.checkbox("Flagged only", value=False)
        with col3:
            limit = st.selectbox("Show", [10, 25, 50, 100], index=2)

        # Apply filters
        tracks = get_recent(n=100)  # Get more than we'll display for filtering
        
        if show_flagged:
            tracks = [t for t in tracks if t.get("flagged")]
        
        if genre_filter != "All":
            # Find slug for selected display name
            selected_slug = None
            for slug, display in GENRE_TAXONOMY.items():
                if display == genre_filter:
                    selected_slug = slug
                    break
            if selected_slug:
                tracks = [t for t in tracks if t.get("genre_slug") == selected_slug]

        tracks = tracks[:limit]  # Apply limit after filtering

        if not tracks:
            st.info("No tracks match the current filters")
        else:
            st.caption(f"Showing {len(tracks)} tracks")
            for track in tracks:
                render_track_card(track, show_actions=True, context='library')

        # Duplicates section
        dupes = find_duplicates()
        if dupes:
            st.markdown("---")
            st.subheader(f"🔁 Duplicates ({len(dupes)})")
            st.caption("These are duplicate entries — the earliest copy is kept.")
            for track in dupes:
                render_track_card(track, show_actions=True, context='dupe')

    # Tab 3: Flagged
    with tab3:
        st.subheader("Flagged Tracks")
        st.caption("Tracks requiring manual review")
        
        flagged_tracks = get_flagged()
        
        if not flagged_tracks:
            st.success("🎉 No flagged tracks!")
        else:
            st.warning(f"{len(flagged_tracks)} tracks need review")
            for track in flagged_tracks:
                render_track_card(track, show_actions=True, context='tab2')


if __name__ == "__main__":
    main()
