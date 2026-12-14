"""Multimodal model calls: image analysis and audio transcription via configurable APIs."""

from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any

import httpx

from .config import Settings, audio_target, vision_target


class MultimodalError(RuntimeError):
    pass


def analyze_image(
    settings: Settings,
    path: Path,
    prompt: str,
    *,
    transport: httpx.BaseTransport | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    model, base, key = vision_target(settings)
    if not key:
        raise MultimodalError("Modelo multimodal no configurado: falta ATLAS_VISION_API_KEY o ATLAS_API_KEY")
    if not base or not model:
        raise MultimodalError("Modelo multimodal no configurado: faltan modelo o endpoint")
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}},
                ],
            }
        ],
        "temperature": 0,
        "max_tokens": min(settings.max_tokens, 2048),
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "User-Agent": settings.user_agent,
        "x-opencode-session": f"atlas-vision-{path.stem[:32]}",
    }
    url = f"{base}/chat/completions"
    owns = client is None
    http = client or httpx.Client(timeout=settings.gaia_timeout_s, transport=transport, follow_redirects=True)
    try:
        response = http.post(url, json=payload, headers=headers)
        if response.status_code >= 400:
            raise MultimodalError(f"El modelo multimodal respondió HTTP {response.status_code}")
        data = response.json()
        content = data["choices"][0]["message"].get("content", "")
        if isinstance(content, list):
            content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
        return {"model": model, "text": str(content).strip(), "prompt": prompt}
    except MultimodalError:
        raise
    except Exception as exc:
        raise MultimodalError(f"Fallo al invocar el modelo multimodal: {exc}") from exc
    finally:
        if owns:
            http.close()


def transcribe_audio(
    settings: Settings,
    path: Path,
    *,
    language: str | None = None,
    transport: httpx.BaseTransport | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    if settings.audio_backend == "disabled":
        raise MultimodalError("La transcripción de audio está deshabilitada (ATLAS_AUDIO_BACKEND=disabled)")
    model, base, key = audio_target(settings)
    if not key:
        raise MultimodalError("Backend de audio no configurado: falta ATLAS_AUDIO_API_KEY o HF_TOKEN")
    if not base or not model:
        raise MultimodalError("Backend de audio no configurado: faltan endpoint o modelo")
    url = f"{base}/audio/transcriptions"
    headers = {"Authorization": f"Bearer {key}", "User-Agent": settings.user_agent}
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    data: dict[str, str] = {"model": model}
    chosen_language = language or settings.audio_language
    if chosen_language:
        data["language"] = chosen_language
    owns = client is None
    http = client or httpx.Client(
        timeout=max(settings.gaia_timeout_s, 60.0), transport=transport, follow_redirects=True
    )
    try:
        with path.open("rb") as handle:
            files = {"file": (path.name, handle, mime)}
            response = http.post(url, data=data, files=files, headers=headers)
        if response.status_code >= 400:
            raise MultimodalError(f"El backend de audio respondió HTTP {response.status_code}")
        payload = response.json()
        text = payload.get("text") if isinstance(payload, dict) else None
        if not isinstance(text, str):
            raise MultimodalError("Respuesta de transcripción sin campo 'text'")
        return {"backend": "openai_compatible", "model": model, "language": chosen_language, "text": text}
    except MultimodalError:
        raise
    except Exception as exc:
        raise MultimodalError(f"Fallo al invocar el backend de audio: {exc}") from exc
    finally:
        if owns:
            http.close()


def json_compact(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)
