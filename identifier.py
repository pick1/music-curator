"""
Track identification from Instagram Reel metadata.

Two-stage identification:
1. Parse caption/description for artist/track patterns
2. Fallback: AudD audio fingerprint API
"""

import re
import subprocess
import os
import requests
from typing import Optional

from config import AUDD_API_URL, AUDD_API_KEY


# -----------------------------------------------------------------------------
# Stage 1: Caption Parsing
# -----------------------------------------------------------------------------

# Common patterns found in Instagram Reel captions
CAPTION_PATTERNS = [
    # "@handle - Track Name" or "Artist - Track Name" (Instagram music reel)
    (r"@?([\w][\w\s]+?)\s*-\s*([^\n@]+)", "artist_track"),
    # "🎵 Track Name - Artist Name"
    (r"[🎵🎶]\s*([^-\n]+?)\s*-\s*([^\n]+)", "track_artist"),
    # "Track Name - Artist Name" (without emoji, at start of line)
    (r"^([^-\n]+?)\s*-\s*([^\n]+)$", "track_artist"),
    # "Song: Track Name by Artist Name"
    (r"[Ss]ong:\s*([^-\n]+?)\s*(?:by|[-–])\s*([^\n]+)", "track_artist"),
    # "Track: X by Y"
    (r"[Tt]rack:\s*([^-\n]+?)\s*(?:by|[-–])\s*([^\n]+)", "track_artist"),
    # "Original audio · Artist Name" or "Original audio • Artist Name"
    (r"[Oo]riginal\s+audio\s*[·•]\s*([^\n]+)", "artist_only"),
    # "Audio: Artist - Track" or "Audio: Track - Artist"
    (r"[Aa]udio:\s*([^-\n]+?)\s*-\s*([^\n]+)", "track_artist"),
    # "Music: Artist - Track"
    (r"[Mm]usic:\s*([^-\n]+?)\s*-\s*([^\n]+)", "track_artist"),
    # "Artist · Track" or "Artist • Track" (common format)
    (r"^([^·•\n]+)\s*[·•]\s*([^·•\n]+)$", "artist_track"),
]

# Clean up extracted strings
def _clean(text: str) -> str:
    """Clean extracted text."""
    text = text.strip()
    # Remove trailing hashtags, mentions, URLs
    text = re.sub(r"@(\w+)", r"\1", text)
    text = re.sub(r"\s*#\w+", "", text)
    text = re.sub(r"\s*https?://\S+", "", text)
    # Remove emojis
    text = re.sub(r"[🎵🎶🎧🔊🎤🎸🎹🎺🎻🥁🎷🎶]", "", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text)
    return text.strip()


JUNK_WORDS = {"dj", "producer", "artist", "music", "song", "track", "audio", "sound", "beats", "official"}

SENTENCE_WORDS = {
    "the", "and", "that", "this", "with", "from", "were", "very", "same",
    "time", "coming", "out", "wider", "deep", "into", "about", "their",
    "have", "been", "which", "they", "also", "some", "when", "what",
    "there", "where", "would", "could", "should", "through", "after",
}

def _looks_like_sentence(text: str) -> bool:
    if not text:
        return False
    words = text.lower().split()
    # Only flag as sentence if it's long AND has multiple sentence words
    if len(words) > 8:
        return True
    sentence_word_count = sum(1 for w in words if w in SENTENCE_WORDS)
    return len(words) > 5 and sentence_word_count >= 3

def _is_valid(artist: str, track: str) -> bool:
    if artist.startswith('#') or track.startswith('#'):
        return False
    if not artist or not track:
        return False
    if len(track) > 80 or len(artist) > 60:
        return False
    if track.lower() in JUNK_WORDS or artist.lower() in JUNK_WORDS:
        return False
    if _looks_like_sentence(track) or _looks_like_sentence(artist):
        return False
    return True

def parse_caption(caption: str) -> Optional[dict]:
    """
    Parse Instagram caption for track/artist info.

    Returns:
        dict with artist, track, album (optional), confidence
        or None if no match
    """
    if not caption:
        return None

    lines = caption.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue

        for pattern, ptype in CAPTION_PATTERNS:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                groups = match.groups()
                if ptype == "track_artist":
                    track = _clean(groups[0])
                    artist = _clean(groups[1])
                    # Sanity check — long strings are likely bio text, not track titles
                    if _is_valid(artist, track):
                        return {
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "high",
                        }
                elif ptype == "artist_only":
                    artist = _clean(groups[0])
                    if artist:
                        return {
                            "artist": artist,
                            "track": None,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "medium",
                        }
                elif ptype == "artist_track":
                    artist = _clean(groups[0])
                    track = _clean(groups[1])
                    if _is_valid(artist, track):
                        return {
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "high",
                        }
                elif ptype == "hashtag_pair":
                    # Less reliable, but could work for simple cases
                    artist = _clean(groups[0])
                    track = _clean(groups[1])
                    if artist and track:
                        return {
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "low",
                        }

    return None


def parse_caption_all(caption: str) -> list[dict]:
    """
    Parse Instagram caption for ALL track/artist entries.

    Returns:
        List of dicts with artist, track, album (optional), confidence
        Empty list if no matches
    """
    if not caption:
        return []

    results = []
    lines = caption.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue

        # For each line, only use the FIRST matching pattern (like parse_caption)
        for pattern, ptype in CAPTION_PATTERNS:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                groups = match.groups()
                if ptype == "track_artist":
                    track = _clean(groups[0])
                    artist = _clean(groups[1])
                    if _is_valid(artist, track):
                        results.append({
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "high",
                        })
                elif ptype == "artist_only":
                    artist = _clean(groups[0])
                    if artist:
                        results.append({
                            "artist": artist,
                            "track": None,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "medium",
                        })
                elif ptype == "artist_track":
                    artist = _clean(groups[0])
                    track = _clean(groups[1])
                    if _is_valid(artist, track):
                        results.append({
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "high",
                        })
                elif ptype == "hashtag_pair":
                    artist = _clean(groups[0])
                    track = _clean(groups[1])
                    if artist and track:
                        results.append({
                            "artist": artist,
                            "track": track,
                            "album": None,
                            "id_method": "caption",
                            "confidence": "low",
                        })
                # Break after first match on this line (like parse_caption)
                break

    return results


def identify_tracks_from_caption(info: dict) -> list[dict]:
    """
    Identify all tracks from reel caption info.

    Args:
        info: Dict from extractor.extract_reel_info() with title, description, uploader

    Returns:
        List of track dicts (artist, track, album, id_method, confidence)
    """
    caption_parts = []
    if info.get("title"):
        caption_parts.append(info["title"])
    if info.get("description"):
        caption_parts.append(info["description"])
    if info.get("uploader"):
        caption_parts.append(info["uploader"])
    caption = "\n".join(caption_parts)

    return parse_caption_all(caption)


# -----------------------------------------------------------------------------
# Stage 2: AudD Audio Fingerprinting
# -----------------------------------------------------------------------------


def identify_with_acoustid(audio_path: str) -> Optional[dict]:
    """Identify track using AcoustID + Chromaprint. Free, no quota."""
    import os, json, subprocess, requests
    api_key = os.getenv("ACOUSTID_API_KEY")
    if not api_key or not os.path.exists(audio_path):
        return None
    try:
        result = subprocess.run(
            ["fpcalc", "-json", audio_path],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            return None
        fp_data = json.loads(result.stdout)
        duration = fp_data["duration"]
        fingerprint = fp_data["fingerprint"]
        response = requests.get("https://api.acoustid.org/v2/lookup", params={
            "client": api_key,
            "duration": int(duration),
            "fingerprint": fingerprint,
            "meta": "recordings releases",
        }, timeout=10)
        data = response.json()
        results = data.get("results", [])
        if not results:
            return None
        best = results[0]
        if best.get("score", 0) < 0.7:
            return None
        recordings = best.get("recordings", [])
        if not recordings:
            return None
        rec = recordings[0]
        title = rec.get("title")
        artists = [a["name"] for a in rec.get("artists", [])]
        if not title or not artists:
            return None
        return {
            "artist": ", ".join(artists),
            "track": title,
            "album": None,
            "id_method": "acoustid",
            "confidence": "high",
        }
    except Exception as e:
        return {"error": f"AcoustID failed: {e}"}


def identify_with_audd(audio_path: str) -> Optional[dict]:
    """
    Identify track using AudD API.

    Args:
        audio_path: Path to MP3 file

    Returns:
        dict with artist, track, album, or None if failed
    """
    if not AUDD_API_KEY:
        return {"error": "AUDD_API_KEY not configured"}

    if not os.path.exists(audio_path):
        return {"error": f"Audio file not found: {audio_path}"}

    try:
        with open(audio_path, "rb") as f:
            files = {"file": f}
            data = {
                "api_token": AUDD_API_KEY,
                "return": "apple_music,spotify",
            }
            response = requests.post(AUDD_API_URL, files=files, data=data, timeout=30)
            response.raise_for_status()
            result = response.json()

        if result.get("status") != "success" or not result.get("result"):
            return {"error": f"AudD returned no result: {result}"}

        audd_result = result["result"]
        return {
            "artist": audd_result.get("artist"),
            "track": audd_result.get("title"),
            "album": audd_result.get("album"),
            "id_method": "audd",
            "confidence": "high",
            "spotify_id": audd_result.get("spotify", {}).get("id") if audd_result.get("spotify") else None,
            "apple_music_id": audd_result.get("apple_music", {}).get("id") if audd_result.get("apple_music") else None,
            "timecode": audd_result.get("timecode"),
        }

    except requests.RequestException as e:
        return {"error": f"AudD request failed: {e}"}
    except Exception as e:
        return {"error": f"AudD processing failed: {e}"}


# -----------------------------------------------------------------------------
# Audio Windowing Fallback (for multi-track reels where caption misses tracks)
# -----------------------------------------------------------------------------

def identify_tracks_from_audio_windows(audio_path: str, expected_tracks: int = 0, max_shazam_calls: int = 6) -> list[dict]:
    """
    Cut audio into ~20s windows, try AcoustID on each, call Shazam (AudD) only for misses.
    Cap Shazam at max_shazam_calls per reel. Drop duplicates by normalized artist+title.

    Args:
        audio_path: Path to full MP3 file
        expected_tracks: If >0, stop early when we have this many unique tracks
        max_shazam_calls: Maximum AudD/Shazam API calls per reel (quota protection)

    Returns:
        List of track dicts with artist, track, album, id_method, confidence, window_start
    """
    import os, subprocess, json, math
    if not os.path.exists(audio_path):
        return []

    # Get audio duration
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", audio_path],
            capture_output=True, text=True, timeout=10
        )
        duration = float(result.stdout.strip())
    except Exception:
        return []

    WINDOW_SECONDS = 20
    OVERLAP_SECONDS = 2  # Small overlap to catch boundaries
    window_starts = list(range(0, int(duration), WINDOW_SECONDS - OVERLAP_SECONDS))

    tracks = []
    shazam_calls = 0

    def norm_key(track_dict):
        artist = (track_dict.get("artist") or "").strip().lower()
        track = (track_dict.get("track") or "").strip().lower()
        import re
        artist = re.sub(r'[^a-z0-9]', '', artist)
        track = re.sub(r'[^a-z0-9]', '', track)
        return f"{artist}|{track}"

    seen_keys = set()

    for ws in window_starts:
        if expected_tracks and len(tracks) >= expected_tracks:
            break

        # Extract window to temp file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            window_path = tmp.name

        try:
            subprocess.run([
                "ffmpeg", "-ss", str(ws), "-i", audio_path,
                "-t", str(WINDOW_SECONDS), "-c", "copy", window_path, "-y", "-loglevel", "quiet"
            ], timeout=15, check=False)

            if not os.path.exists(window_path) or os.path.getsize(window_path) < 1000:
                continue

            # Try AcoustID first (free, no quota)
            acoustid_result = identify_with_acoustid(window_path)
            if acoustid_result and not acoustid_result.get("error") and acoustid_result.get("track"):
                key = norm_key(acoustid_result)
                if key not in seen_keys:
                    seen_keys.add(key)
                    acoustid_result["window_start"] = ws
                    tracks.append(acoustid_result)
                    continue  # AcoustID succeeded, no need for Shazam

            # AcoustID missed — try Shazam (AudD) if quota allows
            if shazam_calls < max_shazam_calls:
                shazam_calls += 1
                audd_result = identify_with_audd(window_path)
                if audd_result and not audd_result.get("error") and audd_result.get("track"):
                    key = norm_key(audd_result)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        audd_result["window_start"] = ws
                        audd_result["id_method"] = "shazam"
                        tracks.append(audd_result)

        except Exception as e:
            print(f"[identifier] Audio window {ws}s failed: {e}")
        finally:
            # Cleanup window file
            try:
                os.unlink(window_path)
            except Exception:
                pass

    return tracks

def looks_like_instagram_handle(text: str) -> bool:
    """Return True if text looks like an Instagram handle rather than an artist name."""
    import re
    if not text:
        return False
    # Handles: all lowercase/digits, no spaces, often ends in music/official/dj etc
    text = text.strip().lower()
    if ' ' in text:
        return False  # real artist names usually have spaces or caps
    if re.match(r'^[a-z0-9._]+$', text) and len(text) > 4:
        return True
    return False


def is_multi_track_caption(caption: str) -> bool:
    """
    Detect captions that indicate a multi-track reel.
    e.g. "3 tracks that...", "top 5 songs", "playlist of..."
    """
    patterns = [
        r'\b\d+\s+tracks?\b',
        r'\b\d+\s+songs?\b',
        r'\btop\s+\d+\s+tracks?\b',
        r'\btop\s+\d+\s+songs?\b',
        r'(?<![a-z])part\s+\d+\b',
    ]
    caption_lower = caption.lower()
    return any(re.search(p, caption_lower) for p in patterns)


# -----------------------------------------------------------------------------
# Stage 1.2: LLM Caption Parsing (prose fallback)
# -----------------------------------------------------------------------------

def identify_from_caption_llm(caption: str):
    """
    Use local Ollama (qwen2.5:7b) to extract artist/track from prose captions
    that regex patterns miss.
    """
    if not caption or len(caption.strip()) < 10:
        return None
    try:
        import json
        prompt = (
            "Extract the music artist name and track/song title from this Instagram caption.\n"
            'Respond ONLY with JSON: {"artist": "...", "track": "..."}\n'
            "If you cannot find both, use null for the missing field.\n"
            "Do not guess — only extract what is explicitly mentioned.\n\n"
            f"Caption:\n{caption[:800]}"
        )
        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen2.5:7b",
                "stream": False,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=20,
        )
        content_str = response.json()["message"]["content"].strip()
        content_str = re.sub(r"^```[a-z]*\n?", "", content_str)
        content_str = re.sub(r"\n?```$", "", content_str).strip()
        m = re.search(r"\{.*\}", content_str, re.DOTALL)
        if not m:
            return None
        data = json.loads(m.group(0))
        artist = (data.get("artist") or "").strip()
        track = (data.get("track") or "").strip()
        if not artist or not track or artist == "null" or track == "null":
            return None
        if not _is_valid(artist, track):
            return None
        print(f"[identifier] LLM caption: {artist} - {track}")
        return {
            "artist": artist,
            "track": track,
            "album": None,
            "id_method": "caption_llm",
            "confidence": "medium",
        }
    except Exception as e:
        print(f"[identifier] LLM caption parse failed: {e}")
        return None


# -----------------------------------------------------------------------------
# Stage 1.5: Whisper Transcription
# -----------------------------------------------------------------------------

def transcribe_with_whisper(audio_path: str, model_size: str = "medium"):
    """Transcribe audio using Whisper. Returns transcript text or None."""
    if not os.path.exists(audio_path):
        return None
    try:
        import whisper, torch
        model = whisper.load_model(model_size)
        result = model.transcribe(audio_path, fp16=True, language=None)
        text = result.get("text", "").strip()
        # Free VRAM and RAM immediately after transcription
        del model
        del result
        torch.cuda.empty_cache()
        import gc
        gc.collect()
        return text
    except Exception as e:
        print(f"[identifier] Whisper transcription failed: {e}")
        return None


def identify_from_transcript(audio_path: str):
    """Transcribe audio and attempt caption-style parse on the transcript."""
    transcript = transcribe_with_whisper(audio_path)
    if not transcript:
        return None
    print(f"[identifier] Whisper transcript: {transcript[:200]}")
    result = parse_caption(transcript)
    if result and result.get("artist") and result.get("track"):
        result["id_method"] = "whisper"
        result["transcript"] = transcript
        return result
    # Regex missed — try LLM on transcript
    result = identify_from_caption_llm(transcript)
    if result:
        result["id_method"] = "whisper_llm"
        result["transcript"] = transcript
    return result



# -----------------------------------------------------------------------------
# Stage 1.5+: Parallel Whisper + Vision
# -----------------------------------------------------------------------------

def identify_parallel(audio_path: Optional[str], video_path: Optional[str]) -> Optional[dict]:
    """
    Run Whisper (audio) and Vision (video frames) in parallel.
    Vision result takes priority if it finds both artist and track.
    Whisper result used if vision fails or finds nothing.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    whisper_result = None
    vision_result = None

    tasks = {}
    with ThreadPoolExecutor(max_workers=2) as executor:
        if audio_path:
            tasks["whisper"] = executor.submit(identify_from_transcript, audio_path)
        if video_path:
            from vision_identifier import identify_tracks_from_video
            tasks["vision"] = executor.submit(identify_tracks_from_video, video_path)

        for name, future in tasks.items():
            try:
                result = future.result(timeout=120)
                if name == "whisper":
                    whisper_result = result
                elif name == "vision":
                    tracks = result or []
                    if tracks:
                        # Take first vision result as single-track candidate
                        vision_result = {**tracks[0], "id_method": "vision", "confidence": "high"}
            except Exception as e:
                print(f"[identifier] {name} parallel task failed: {e}")

    # Vision wins if it found both artist and track
    if vision_result and vision_result.get("artist") and vision_result.get("track"):
        # Cross-check: if whisper also found something and track names differ significantly,
        # log the conflict but still prefer vision
        if whisper_result and whisper_result.get("track"):
            wt = re.sub(r'[^a-z0-9]', '', (whisper_result.get("track") or "").lower())
            vt = re.sub(r'[^a-z0-9]', '', (vision_result.get("track") or "").lower())
            if wt and vt and wt != vt:
                print(f"[identifier] Vision/Whisper conflict: vision={vision_result['track']} whisper={whisper_result['track']} — preferring vision")
        return vision_result

    # Fall back to whisper result
    if whisper_result and whisper_result.get("artist") and whisper_result.get("track"):
        return whisper_result

    return None

# -----------------------------------------------------------------------------
# Main Identification Function
# -----------------------------------------------------------------------------

def identify_track(info: dict, audio_path: Optional[str] = None) -> dict:
    """
    Identify track from reel info and optional audio file.

    Args:
        info: Dict from extractor.extract_reel_info() with title, description, uploader
        audio_path: Optional path to downloaded MP3 for fingerprinting

    Returns:
        dict with artist, track, album, id_method, confidence
    """
    # Combine caption sources
    caption_parts = []
    if info.get("title"):
        caption_parts.append(info["title"])
    if info.get("description"):
        caption_parts.append(info["description"])
    if info.get("uploader"):
        caption_parts.append(info["uploader"])
    caption = "\n".join(caption_parts)

    # Check for multi-track reel BEFORE caption parse
    if is_multi_track_caption(caption):
        return {
            "artist": None,
            "track": None,
            "album": None,
            "id_method": "multi_track_detected",
            "confidence": "none",
            "multi_track": True,
        }

    # Stage 1: Try caption parsing
    caption_result = parse_caption(caption)
    if caption_result and caption_result.get("artist") and caption_result.get("track"):
        return caption_result

    # Stage 1.2: LLM caption parse (prose fallback when regex misses)
    llm_caption_result = identify_from_caption_llm(caption)
    if llm_caption_result and llm_caption_result.get("artist") and llm_caption_result.get("track"):
        return llm_caption_result

    # Stage 1.5: Whisper transcription (spoken track/artist in reel)
    if audio_path:
        whisper_result = identify_from_transcript(audio_path)
        if whisper_result and whisper_result.get("artist") and whisper_result.get("track"):
            return whisper_result

    # Stage 2: Try AcoustID first (free), then AudD fallback
    if audio_path:
        acoustid_result = identify_with_acoustid(audio_path)
        if acoustid_result and not acoustid_result.get("error") and acoustid_result.get("track"):
            return acoustid_result
        # AcoustID missed — log and fall back to AudD
        acoustid_miss = acoustid_result.get("error") if acoustid_result else "no match"
        print(f"[identifier] AcoustID miss: {acoustid_miss} — trying AudD")
        audd_result = identify_with_audd(audio_path)
        #         if audd_result and not audd_result.get("error"):
        #             return {**audd_result, "acoustid_miss": acoustid_miss}
        #         # AudD also failed
        #         audd_error = audd_result.get("error") if audd_result else "no result"
        #         print(f"[identifier] AudD failed: {audd_error}")
        #         # Check if AudD quota exhausted
        if audd_result and ("limit" in str(audd_error).lower() or "quota" in str(audd_error).lower() or "trial" in str(audd_error).lower()):
            return {
                "artist": None, "track": None, "album": None,
                "id_method": "failed",
                "confidence": "none",
                "error": "AudD quota exhausted — renew plan or switch to paid tier",
                "audd_quota_exhausted": True,
            }

    # If caption gave us partial info (artist only), return that
    if caption_result:
        return caption_result

    # Total failure
    return {
        "artist": None,
        "track": None,
        "album": None,
        "id_method": "failed",
        "confidence": "none",
        "error": "Could not identify track from caption or audio",
    }

