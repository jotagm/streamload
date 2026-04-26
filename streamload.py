#!/usr/bin/env python3

import sys
import os
import time
import requests
from pathlib import Path

QBIT_URL = "http://localhost:9000"
QBIT_USER = "admin"
QBIT_PASS = "123456"
DEFAULT_SAVE_PATH = "/mnt/hd/download-stremio/"


def extract_hash(stremio_url: str) -> str:
    parts = stremio_url.strip("/").split("/")
    for part in parts:
        if len(part) == 40 and all(c in "0123456789abcdefABCDEF" for c in part):
            return part.lower()
    raise ValueError(f"Hash não encontrado na URL: {stremio_url}")


def build_magnet(info_hash: str) -> str:
    return f"magnet:?xt=urn:btih:{info_hash}"


def qbit_login(session: requests.Session) -> None:
    resp = session.post(
        f"{QBIT_URL}/api/v2/auth/login",
        data={"username": QBIT_USER, "password": QBIT_PASS},
    )
    if resp.text != "Ok.":
        raise ConnectionError(f"Falha no login do qBittorrent: {resp.text}")


def qbit_add_torrent(session: requests.Session, magnet: str, save_path: str) -> None:
    resp = session.post(
        f"{QBIT_URL}/api/v2/torrents/add",
        data={"urls": magnet, "savepath": save_path},
    )
    if resp.text != "Ok.":
        raise RuntimeError(f"Erro ao adicionar torrent: {resp.text}")


def qbit_get_torrent(session: requests.Session, info_hash: str) -> dict | None:
    resp = session.get(f"{QBIT_URL}/api/v2/torrents/info?hashes={info_hash}")
    torrents = resp.json()
    return torrents[0] if torrents else None


def wait_for_completion(session: requests.Session, info_hash: str) -> str:
    print("\nAguardando download...")
    while True:
        torrent = qbit_get_torrent(session, info_hash)
        if not torrent:
            time.sleep(3)
            continue

        progress = torrent.get("progress", 0) * 100
        state = torrent.get("state", "")
        name = torrent.get("name", "")
        print(f"\r  [{state}] {name} — {progress:.1f}%", end="", flush=True)

        if progress >= 100.0:
            print("\n  Download concluído.")
            return torrent.get("save_path", DEFAULT_SAVE_PATH)

        time.sleep(5)


def find_video_file(save_path: str, info_hash: str) -> str | None:
    session_tmp = requests.Session()
    qbit_login(session_tmp)
    torrent = qbit_get_torrent(session_tmp, info_hash)
    if not torrent:
        return None

    name = torrent.get("name", "")
    base = Path(save_path) / name

    extensions = [".mkv", ".mp4", ".avi"]

    if base.is_file():
        return str(base)

    if base.is_dir():
        for ext in extensions:
            matches = sorted(base.glob(f"*{ext}"), key=lambda f: f.stat().st_size, reverse=True)
            if matches:
                return str(matches[0])

    for ext in extensions:
        matches = sorted(Path(save_path).glob(f"**/*{ext}"), key=lambda f: f.stat().st_size, reverse=True)
        if matches:
            return str(matches[0])

    return None


def download_subtitles(video_path: str) -> None:
    print(f"\nBaixando legendas PT-BR para: {video_path}")
    ret = os.system(f'subliminal download -l pt-BR "{video_path}"')
    if ret == 0:
        print("  Legenda baixada com sucesso.")
    else:
        print("  Não foi possível baixar a legenda automaticamente.")
        print("  Tente manualmente: https://www.opensubtitles.org")


def main() -> None:
    print("=== Stremio Downloader ===\n")

    stremio_url = input("Cole o link do Stremio (ex: http://127.0.0.1:11470/HASH/0): ").strip()

    save_path = input(f"Pasta de destino [{DEFAULT_SAVE_PATH}]: ").strip()
    if not save_path:
        save_path = DEFAULT_SAVE_PATH

    try:
        info_hash = extract_hash(stremio_url)
        print(f"\nHash extraído: {info_hash}")
    except ValueError as e:
        print(f"Erro: {e}")
        sys.exit(1)

    magnet = build_magnet(info_hash)
    print(f"Magnet: {magnet}")

    session = requests.Session()

    try:
        qbit_login(session)
        print("qBittorrent: autenticado.")
    except ConnectionError as e:
        print(f"Erro: {e}")
        sys.exit(1)

    try:
        qbit_add_torrent(session, magnet, save_path)
        print("Torrent adicionado ao qBittorrent.")
    except RuntimeError as e:
        print(f"Erro: {e}")
        sys.exit(1)

    time.sleep(3)

    final_save_path = wait_for_completion(session, info_hash)

    video_path = find_video_file(final_save_path, info_hash)

    if video_path:
        print(f"\nArquivo de vídeo: {video_path}")
        download_subtitles(video_path)
    else:
        print("\nNão foi possível localizar o arquivo de vídeo automaticamente.")
        print(f"Verifique manualmente em: {final_save_path}")

    print("\nFeito.")


if __name__ == "__main__":
    main()
