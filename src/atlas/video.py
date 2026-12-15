"""General-purpose public YouTube video analysis: download, sample frames, ask the vision model."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .config import Settings
from .multimodal import MultimodalError, analyze_image
from .security.executor import sanitized_executor_env

_ALLOWED_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}
MAX_VIDEO_DURATION_S = 300
MAX_VIDEO_FILESIZE_MB = 150
SHEET_COLS = 5
SHEET_ROWS = 6
SHEET_FRAMES = SHEET_COLS * SHEET_ROWS


class VideoError(RuntimeError):
    """Raised when a video cannot be downloaded or analysed."""


def validate_youtube_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise VideoError("URL de vídeo vacía")
    text = url.strip()
    parts = urlsplit(text)
    if parts.scheme not in {"http", "https"}:
        raise VideoError("Solo se admiten URLs http(s) de YouTube")
    if parts.username or parts.password:
        raise VideoError("No se permiten credenciales en la URL del vídeo")
    host = (parts.hostname or "").lower()
    if host not in _ALLOWED_YOUTUBE_HOSTS:
        raise VideoError(f"Host de vídeo no permitido: {host or '(vacío)'}. Solo YouTube público")
    return text


def _find_ffmpeg() -> str:
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg

        return str(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception as exc:
        raise VideoError("ffmpeg no está disponible para extraer fotogramas del vídeo") from exc


def download_video(
    url: str,
    workspace: Path,
    *,
    max_duration_s: int = MAX_VIDEO_DURATION_S,
    max_filesize_mb: int = MAX_VIDEO_FILESIZE_MB,
) -> dict[str, Any]:
    """Download a low-resolution public YouTube video into the task workspace."""

    validate_youtube_url(url)
    try:
        import yt_dlp
    except ImportError as exc:
        raise VideoError("yt-dlp no está instalado; instala la dependencia para analizar vídeos") from exc

    workspace.mkdir(parents=True, exist_ok=True)
    for old in workspace.glob("video.*"):
        if old.is_file():
            old.unlink()
    base_options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
    }
    try:
        with yt_dlp.YoutubeDL({**base_options, "skip_download": True}) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        raise VideoError(f"No se pudo consultar el vídeo: {exc}") from exc
    if not isinstance(info, dict):
        raise VideoError("yt-dlp no devolvió metadatos del vídeo")
    if info.get("_type") == "playlist":
        raise VideoError("Las listas de reproducción no están soportadas; usa un vídeo individual")
    duration = float(info.get("duration") or 0)
    if duration <= 0:
        raise VideoError("No se pudo determinar la duración del vídeo")
    if duration > max_duration_s:
        raise VideoError(f"El vídeo dura {duration:.0f}s y supera el máximo permitido de {max_duration_s}s")

    output_template = str(workspace / "video.%(ext)s")
    options: dict[str, Any] = {
        **base_options,
        "format": "bestvideo[height<=480][ext=mp4]/bestvideo[height<=480]/134/18/best",
        "outtmpl": output_template,
        "max_filesize": max_filesize_mb * 1024 * 1024,
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            downloaded = ydl.extract_info(url, download=True)
    except Exception as exc:
        raise VideoError(f"No se pudo descargar el vídeo: {exc}") from exc
    candidates = [
        path
        for pattern in ("video.mp4", "video.webm", "video.mkv", "video.*")
        for path in workspace.glob(pattern)
        if path.is_file()
    ]
    if not candidates:
        raise VideoError("yt-dlp no generó ningún archivo de vídeo")
    video_path = candidates[0]
    return {
        "path": video_path,
        "duration_s": duration,
        "title": str((downloaded or info).get("title", "") or info.get("title", "")),
        "size": video_path.stat().st_size,
    }


def build_contact_sheet(
    video_path: Path,
    out_path: Path,
    duration_s: float,
    *,
    cols: int = SHEET_COLS,
    rows: int = SHEET_ROWS,
) -> dict[str, Any]:
    """Sample up to cols*rows evenly spaced frames with ffmpeg into one labelled-order contact sheet."""

    frames = min(cols * rows, max(1, int(round(duration_s))))
    fps = frames / max(duration_s, 0.1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        _find_ffmpeg(),
        "-nostdin",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps:.6f},scale=320:-1,tile={cols}x{rows}",
        "-frames:v",
        "1",
        str(out_path),
    ]
    try:
        completed = subprocess.run(command, capture_output=True, timeout=120, check=False, env=sanitized_executor_env())
    except Exception as exc:
        raise VideoError(f"No se pudieron extraer fotogramas: {exc}") from exc
    if completed.returncode != 0 or not out_path.is_file():
        detail = completed.stderr.decode("utf-8", errors="replace")[:300]
        raise VideoError(f"ffmpeg no pudo crear la hoja de fotogramas: {detail}")
    return {
        "path": out_path,
        "frames": frames,
        "cols": cols,
        "rows": rows,
        "interval_s": round(duration_s / frames, 3),
    }


def analyze_video(settings: Settings, url: str, prompt: str, workspace: Path) -> dict[str, Any]:
    """Download a bounded low-resolution video, build a contact sheet and ask the vision model."""

    try:
        downloaded = download_video(url, workspace)
        sheet = build_contact_sheet(downloaded["path"], workspace / "video_sheet.jpg", downloaded["duration_s"])
        interval = sheet["interval_s"]
        vision_prompt = (
            f"This image is a contact sheet of {sheet['frames']} frames sampled evenly across a "
            f"{downloaded['duration_s']:.0f}-second video, read row-major ({sheet['cols']} columns x {sheet['rows']} rows). "
            f"Frame 1 (top-left) is at t=0s and each subsequent frame is about {interval:.1f}s later. "
            f"Task: {prompt}\n"
            "Some frames may show no relevant subject. Be precise and conservative. "
            "Return a concise JSON object with your answer and the supporting per-frame observations."
        )
        analysis = analyze_image(settings, sheet["path"], vision_prompt)
        return {
            "url": url,
            "title": downloaded["title"],
            "duration_s": round(downloaded["duration_s"], 2),
            "frames_analyzed": sheet["frames"],
            "interval_s": interval,
            "vision_model": analysis.get("model"),
            "analysis": analysis.get("text", ""),
        }
    except VideoError:
        raise
    except MultimodalError as exc:
        raise VideoError(str(exc)) from exc


__all__ = [
    "VideoError",
    "analyze_video",
    "build_contact_sheet",
    "download_video",
    "validate_youtube_url",
]
