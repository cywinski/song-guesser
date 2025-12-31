import os
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "https://127.0.0.1:5000/callback")


def get_spotify_oauth():
    return SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope="streaming user-read-playback-state user-modify-playback-state playlist-read-private",
    )


def get_spotify_client():
    token_info = session.get("token_info")
    if not token_info:
        return None
    sp_oauth = get_spotify_oauth()
    if sp_oauth.is_token_expired(token_info):
        token_info = sp_oauth.refresh_access_token(token_info["refresh_token"])
        session["token_info"] = token_info
    return spotipy.Spotify(auth=token_info["access_token"])


@app.route("/")
def index():
    return render_template("setup.html")


@app.route("/start", methods=["POST"])
def start_game():
    player_names = request.form.getlist("players")
    player_names = [name.strip() for name in player_names if name.strip()]
    if not player_names:
        return redirect(url_for("index"))

    playlist_url = request.form.get("playlist_url", "").strip()
    play_duration = int(request.form.get("play_duration", 5))
    random_start = request.form.get("random_start") == "1"

    session["players"] = {name: 0 for name in player_names}
    session["playlist_url"] = playlist_url
    session["play_duration"] = play_duration
    session["random_start"] = random_start
    session["current_song"] = None
    session["song_revealed"] = False

    return redirect(url_for("auth"))


@app.route("/auth")
def auth():
    sp_oauth = get_spotify_oauth()
    auth_url = sp_oauth.get_authorize_url()
    return redirect(auth_url)


@app.route("/callback")
def callback():
    sp_oauth = get_spotify_oauth()
    code = request.args.get("code")
    token_info = sp_oauth.get_access_token(code)
    session["token_info"] = token_info
    return redirect(url_for("game"))


@app.route("/game")
def game():
    if "players" not in session:
        return redirect(url_for("index"))

    token_info = session.get("token_info")
    access_token = token_info["access_token"] if token_info else None

    return render_template(
        "game.html",
        players=session["players"],
        current_song=session.get("current_song"),
        song_revealed=session.get("song_revealed", False),
        access_token=access_token,
        play_duration=session.get("play_duration", 5),
        random_start=session.get("random_start", False),
    )


@app.route("/update_score", methods=["POST"])
def update_score():
    data = request.get_json()
    player = data.get("player")
    change = data.get("change", 0)

    if player in session["players"]:
        players = session["players"]
        players[player] += change
        session["players"] = players

    return jsonify({"players": session["players"]})


@app.route("/get_playlist_tracks")
def get_playlist_tracks():
    sp = get_spotify_client()
    if not sp:
        return jsonify({"error": "Not authenticated"}), 401

    playlist_url = session.get("playlist_url", "")
    if not playlist_url:
        return jsonify({"error": "No playlist URL provided"}), 400

    try:
        # Extract playlist ID from URL
        if "playlist/" in playlist_url:
            playlist_id = playlist_url.split("playlist/")[1].split("?")[0]
        else:
            playlist_id = playlist_url

        tracks = []
        results = sp.playlist_tracks(playlist_id)

        while results:
            for item in results["items"]:
                track = item.get("track")
                if track and track.get("uri"):
                    tracks.append({
                        "uri": track["uri"],
                        "name": track["name"],
                        "artist": ", ".join(a["name"] for a in track["artists"]),
                        "duration_ms": track.get("duration_ms", 0),
                    })

            if results["next"]:
                results = sp.next(results)
            else:
                break

        return jsonify({"tracks": tracks})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/set_current_song", methods=["POST"])
def set_current_song():
    data = request.get_json()
    session["current_song"] = {
        "name": data.get("name"),
        "artist": data.get("artist"),
    }
    session["song_revealed"] = False
    return jsonify({"success": True})


@app.route("/reveal_song", methods=["POST"])
def reveal_song():
    session["song_revealed"] = True
    return jsonify({
        "song": session.get("current_song"),
        "revealed": True,
    })


@app.route("/reset")
def reset():
    session.clear()
    return redirect(url_for("index"))


def main():
    app.run(debug=True, port=5000, ssl_context="adhoc")


if __name__ == "__main__":
    main()
