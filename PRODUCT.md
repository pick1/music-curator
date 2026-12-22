# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two power users — dp and mb — who discover music through Instagram Reels and want those tracks organized into genre-specific Spotify playlists without manual searching or sorting.

Typical scenario: scrolling Instagram, hearing something worth keeping, pasting the Reel URL into DISCO, and having the track identified, classified, and routed to the right playlist automatically.

## Product Purpose

DISCO turns an Instagram Reel URL into a classified, playlist-routed Spotify track. It eliminates the friction between hearing something on Instagram and having it organized in your Spotify library.

The pipeline: extract reel → identify track (caption, Whisper, audio fingerprint, vision) → classify genre via LLM → add to genre-specific Spotify playlist + mirror to a personal "instaGems" collection.

Success means: paste a URL, get the right track in the right playlist, with minimal manual intervention. Flagged tracks that need human review are the exception, not the rule.

## Positioning

Multi-method identification chain that handles what no single API can: caption parsing for clean text, Whisper for audio-with-lyrics, AcoustID/Shazam for fingerprinting, and vision (Ollama) for on-screen track overlays. Multi-track reel support (compilation reels with 3-10 songs) is a capability most tools don't attempt.

## Operating Context

- dp and mb each have their own mirror playlist (instaGems / meggyInstaGems) alongside shared genre playlists
- Runs as a systemd service on floorBoard (Ubuntu), exposed via Cloudflare Tunnel under Sequoia Analytics
- Password-protected login (DISCO_PASSWORD env var)
- SQLite local database for track history, flagged items, and playlist mappings
- Depends on: Spotify API (spotipy), OpenRouter (LLM genre classification), Ollama on LAN (vision model), AudD + RapidAPI Shazam (audio fingerprinting), yt-dlp (Instagram extraction)

## Capabilities and Constraints

- 17-genre taxonomy (electronic-heavy: house, techno, jungle/dnb, dub, trip-hop, trance, ambient, synthwave, experimental; plus hip-hop, r&b, jazz, classical, latin, world, gems, other). Locked within reason — open to evolution with migration.
- Playlist naming: "Curated — {Genre Display Name}"
- Three-tab UI: Add Track, Library (with genre filter), Flagged (manual review queue)
- Track cards show identification method, genre confidence, Spotify status, and LLM reasoning
- Actions per track: delete, resolve (re-classify + add to playlist), correct wrong ID (logs the error for future training)
- Duplicate detection by artist + track name
- Multi-track reel detection via caption patterns, vision frame extraction, and audio windowing

## Brand Commitments

- **Parent brand:** Sequoia Analytics — dp's personal brand umbrella
- **Sub-brand:** DISCO — "Audio Intelligence / Listening Division"
- **Logo:** disco_logo.png (assets/), triple-stripe motif
- **Favicon:** disco_favicon.svg (static/)
- **Fonts:** Michroma (headings, wordmark), Chakra Petch (body)
- **Palette:** signal orange #FF8A3D on near-black #050605, with rust #3C2311 accents and warm off-white #F2E6DA text
- **Voice:** Technical-operational, like a signals intelligence dashboard — not playful, not corporate

## Evidence on Hand

- ~5 commits of shipped features (initial pipeline through multi-track detection)
- Working SQLite database with real curated tracks
- Real Spotify playlists actively maintained
- No testimonials, case studies, or public-facing content (personal tool)

## Product Principles

1. **Paste and forget** — the pipeline should handle identification and routing with no manual steps for the common case.
2. **Confidence over completeness** — better to flag a track for review than to misclassify or add the wrong song.
3. **The chain recovers** — when one identification method fails, the next picks up; total failure is the last resort.
4. **Two users, zero onboarding** — dp and mb know the tool; don't optimize for strangers.
5. **Genre fidelity** — the taxonomy reflects how dp and mb think about music, not how Spotify or any platform categorizes it.
