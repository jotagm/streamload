How it works
Extracts the torrent hash from a Stremio URL, adds it to qBittorrent via REST API, waits for completion, and runs subliminal to fetch subtitles.
Requirements

Python 3.10+
qBittorrent with Web UI enabled (default: localhost:9000)
subliminal installed (pip install subliminal)

Usage
bashpython3 streamload.py
