# SongGuesser

A simple song guessing game using Spotify.

## Setup

1. Create a Spotify App at https://developer.spotify.com/dashboard
2. Add `http://localhost:5000/callback` to the Redirect URIs in your app settings
3. Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

4. Install dependencies:

```bash
uv sync
```

## Run

```bash
uv run song-guesser
```

Then open http://localhost:5000 in your browser.

## How to Play

1. Enter player names on the setup screen
2. Paste a Spotify playlist URL
3. Click "Start Game" and authenticate with Spotify
4. Click "Load Playlist" to load songs
5. Click "Play Random Song" to play a snippet
6. Players guess the song
7. Award points with +/- buttons
8. Click "Reveal Song" to show the answer
