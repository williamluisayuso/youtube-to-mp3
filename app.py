"""YouTube to MP3: a small web app that runs only on this computer."""

import atexit
import re
import shutil
import tempfile
import threading
import time
import uuid
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import imageio_ffmpeg
import yt_dlp
from flask import Flask, jsonify, render_template, request, send_file

HOST = "127.0.0.1"
PORT = 5005
MP3_KBPS = "320"
KEEP_SECONDS = 60 * 60  # converted files are deleted after an hour

WORK_DIR = Path(tempfile.mkdtemp(prefix="yt-mp3-"))
atexit.register(shutil.rmtree, WORK_DIR, ignore_errors=True)

app = Flask(__name__)
app.config["TRUSTED_HOSTS"] = [HOST, "localhost"]

jobs = {}
jobs_lock = threading.Lock()


def video_id_from(link):
    """Return the 11-character video id in a YouTube link, or None."""
    link = link.strip()
    if "://" not in link:
        link = "https://" + link
    try:
        url = urlparse(link)
        host = (url.hostname or "").lower()
    except ValueError:
        return None

    parts = [p for p in url.path.split("/") if p]
    candidate = None
    if host in ("youtu.be", "www.youtu.be"):
        candidate = parts[0] if parts else None
    elif host == "youtube.com" or host.endswith(".youtube.com"):
        if parts == ["watch"]:
            candidate = parse_qs(url.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in ("shorts", "embed", "live", "v"):
            candidate = parts[1]

    if candidate and re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        return candidate
    return None


def update(job_id, **changes):
    with jobs_lock:
        jobs[job_id].update(changes)


def remove_old_jobs():
    cutoff = time.time() - KEEP_SECONDS
    with jobs_lock:
        old = [
            job_id
            for job_id, job in jobs.items()
            if job["state"] in ("done", "error") and job["finished"] < cutoff
        ]
        for job_id in old:
            del jobs[job_id]
    for job_id in old:
        shutil.rmtree(WORK_DIR / job_id, ignore_errors=True)


def convert(job_id, video_id):
    folder = WORK_DIR / job_id
    folder.mkdir()

    def on_download(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                percent = min(100, round(d["downloaded_bytes"] / total * 100))
                update(job_id, state="downloading", percent=percent)

    def on_postprocess(d):
        if d["status"] == "started":
            update(job_id, state="converting")

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(folder / "audio.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "js_runtimes": {"deno": {}, "node": {}},
        "match_filter": yt_dlp.utils.match_filter_func("!is_live"),
        "progress_hooks": [on_download],
        "postprocessor_hooks": [on_postprocess],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": MP3_KBPS,
            },
            {"key": "FFmpegMetadata"},
        ],
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}")
        path = folder / "audio.mp3"
        if not path.exists():
            raise RuntimeError("No MP3 was produced. Live streams can't be converted.")
        title = (info or {}).get("title") or video_id
        # Drop characters Windows does not allow in file names.
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title).strip(" .")[:150]
        update(
            job_id,
            state="done",
            title=title,
            filename=f"{name or video_id}.mp3",
            path=path,
            size=path.stat().st_size,
            finished=time.time(),
        )
    except Exception as exc:
        app.logger.exception("Conversion failed")
        message = re.sub(r"\x1b\[[0-9;]*m", "", str(exc))
        message = re.sub(r"^ERROR:\s*(\[[^\]]+\]\s*\S+:\s*)?", "", message)
        update(job_id, state="error", error=message, finished=time.time())


@app.get("/")
def index():
    return render_template("index.html", kbps=MP3_KBPS)


@app.post("/api/convert")
def start_conversion():
    data = request.get_json()
    link = data.get("url") if isinstance(data, dict) else None
    video_id = video_id_from(link) if isinstance(link, str) else None
    if not video_id:
        return jsonify(error="That doesn't look like a YouTube video link."), 400

    remove_old_jobs()
    job_id = uuid.uuid4().hex
    with jobs_lock:
        jobs[job_id] = {"state": "starting", "percent": 0}
    threading.Thread(target=convert, args=(job_id, video_id), daemon=True).start()
    return jsonify(id=job_id)


@app.get("/api/status/<job_id>")
def status(job_id):
    with jobs_lock:
        job = dict(jobs.get(job_id) or {})
    if not job:
        return jsonify(error="This conversion has expired. Convert it again."), 404
    job.pop("path", None)
    return jsonify(job)


@app.get("/download/<job_id>")
def download(job_id):
    with jobs_lock:
        job = dict(jobs.get(job_id) or {})
    if job.get("state") != "done":
        return "This file has expired. Go back and convert the video again.", 404
    return send_file(
        job["path"],
        mimetype="audio/mpeg",
        as_attachment=True,
        download_name=job["filename"],
    )


if __name__ == "__main__":
    address = f"http://{HOST}:{PORT}"
    print(f"\n  YouTube to MP3 is running at {address}")
    print("  Keep this window open while you use it. Close it to stop.\n")
    threading.Timer(1, webbrowser.open, args=(address,)).start()
    app.run(host=HOST, port=PORT, threaded=True)
