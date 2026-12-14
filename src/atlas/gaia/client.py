"""HTTP client for the official GAIA evaluation API."""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from .errors import (
    GaiaAccessDeniedError,
    GaiaAPIError,
    GaiaConnectionError,
    GaiaFileTooLargeError,
    GaiaNotFoundError,
    GaiaRetriesExhausted,
    GaiaServerError,
    GaiaTimeoutError,
    GaiaValidationError,
)
from .schemas import Question, SchemaError, ScoreResponse, SubmissionRequest

_TASK_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class DownloadedFile:
    path: Path
    size: int
    content_type: str
    task_id: str


class GaiaClient:
    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 30.0,
        max_retries: int = 2,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.sleep = sleep
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self.base_url, timeout=timeout, transport=transport, follow_redirects=True
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> GaiaClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @staticmethod
    def _detail(response: httpx.Response) -> str:
        try:
            payload = response.json()
            if isinstance(payload, dict) and "detail" in payload:
                detail = payload["detail"]
                return detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)[:500]
        except Exception:
            pass
        return response.text[:300]

    def _raise_for_status(self, response: httpx.Response, *, attempts: int) -> None:
        status = response.status_code
        detail = self._detail(response)
        if status == 403:
            raise GaiaAccessDeniedError(f"Acceso denegado (403): {detail}")
        if status == 404:
            raise GaiaNotFoundError(f"Recurso no encontrado (404): {detail}")
        if status == 422:
            raise GaiaValidationError(f"Solicitud inválida (422): {detail}")
        if status in _RETRYABLE_STATUS or status >= 500:
            raise GaiaServerError(f"Error del servidor ({status}): {detail}", status_code=status)
        raise GaiaAPIError(f"Error de API ({status}): {detail}", status_code=status)

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        last_error: Exception | None = None
        total_attempts = self.max_retries + 1
        for attempt in range(total_attempts):
            try:
                response = self._client.request(method, path, **kwargs)
                if response.status_code in _RETRYABLE_STATUS or response.status_code >= 500:
                    self._raise_for_status(response, attempts=attempt + 1)
                if response.status_code >= 400:
                    self._raise_for_status(response, attempts=attempt + 1)
                return response
            except httpx.TimeoutException as exc:
                last_error = GaiaTimeoutError(f"Tiempo de espera agotado en {method} {path}")
                last_error.__cause__ = exc
            except httpx.TransportError as exc:
                last_error = GaiaConnectionError(f"Error de conexión en {method} {path}: {exc}")
            except GaiaServerError as exc:
                last_error = exc
            if attempt + 1 >= total_attempts:
                break
            self.sleep(min(2.0 * (2**attempt), 8.0))
        if isinstance(last_error, GaiaTimeoutError | GaiaConnectionError):
            raise last_error
        if isinstance(last_error, GaiaServerError):
            raise GaiaRetriesExhausted(
                f"{last_error} (tras {total_attempts} intentos)",
                attempts=total_attempts,
                status_code=last_error.status_code or 503,
            )
        raise GaiaConnectionError("Fallo de red desconocido")

    def _json(self, response: httpx.Response) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            raise GaiaValidationError("La API no devolvió JSON válido") from exc

    def get_questions(self) -> list[Question]:
        data = self._json(self._request("GET", "/questions"))
        if not isinstance(data, list):
            raise GaiaValidationError("La lista de preguntas debe ser un array JSON")
        try:
            return [Question.from_dict(item) for item in data]
        except SchemaError as exc:
            raise GaiaValidationError(f"Esquema de pregunta inválido: {exc}") from exc

    def get_random_question(self) -> Question:
        data = self._json(self._request("GET", "/random-question"))
        try:
            return Question.from_dict(data)
        except SchemaError as exc:
            raise GaiaValidationError(f"Esquema de pregunta inválido: {exc}") from exc

    def download_file_to(self, task_id: str, dest_path: Path, *, max_bytes: int) -> DownloadedFile:
        if not _TASK_ID_RE.match(task_id or ""):
            raise GaiaValidationError("task_id con formato inválido para descarga")
        dest_path = Path(dest_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        total_attempts = self.max_retries + 1
        last_error: Exception | None = None
        for attempt in range(total_attempts):
            try:
                with self._client.stream("GET", f"/files/{task_id}") as response:
                    status = response.status_code
                    if status in _RETRYABLE_STATUS or status >= 500:
                        body = response.read()
                        synthetic = httpx.Response(status, content=body, request=response.request)
                        try:
                            self._raise_for_status(synthetic, attempts=attempt + 1)
                        except GaiaServerError as exc:
                            last_error = exc
                    elif status >= 400:
                        body = response.read()
                        synthetic = httpx.Response(status, content=body, request=response.request)
                        self._raise_for_status(synthetic, attempts=attempt + 1)
                    else:
                        content_type = (
                            response.headers.get("content-type", "application/octet-stream")
                            .split(";")[0]
                            .strip()
                            .lower()
                        )
                        announced = response.headers.get("content-length")
                        if announced and announced.isdigit() and int(announced) > max_bytes:
                            raise GaiaFileTooLargeError(
                                f"El archivo anunciado ({int(announced)} bytes) supera el máximo de {max_bytes} bytes"
                            )
                        tmp_path = dest_path.with_name(dest_path.name + ".part")
                        size = 0
                        try:
                            with tmp_path.open("wb") as handle:
                                for chunk in response.iter_bytes():
                                    size += len(chunk)
                                    if size > max_bytes:
                                        raise GaiaFileTooLargeError(f"El archivo supera el máximo de {max_bytes} bytes")
                                    handle.write(chunk)
                            os.replace(tmp_path, dest_path)
                        except BaseException:
                            tmp_path.unlink(missing_ok=True)
                            raise
                        return DownloadedFile(path=dest_path, size=size, content_type=content_type, task_id=task_id)
            except httpx.TimeoutException as exc:
                last_error = GaiaTimeoutError(f"Tiempo de espera agotado descargando el archivo de {task_id}")
                last_error.__cause__ = exc
            except httpx.TransportError as exc:
                last_error = GaiaConnectionError(f"Error de conexión descargando el archivo de {task_id}: {exc}")
            if attempt + 1 >= total_attempts:
                break
            self.sleep(min(2.0 * (2**attempt), 8.0))
        if isinstance(last_error, GaiaTimeoutError | GaiaConnectionError):
            raise last_error
        if isinstance(last_error, GaiaServerError):
            raise GaiaRetriesExhausted(
                f"{last_error} (tras {total_attempts} intentos)",
                attempts=total_attempts,
                status_code=last_error.status_code or 503,
            )
        raise GaiaConnectionError("No se pudo descargar el archivo")

    def submit(self, submission: SubmissionRequest) -> ScoreResponse:
        response = self._request("POST", "/submit", json=submission.to_dict(), timeout=max(self.timeout, 60.0))
        try:
            return ScoreResponse.from_dict(self._json(response))
        except SchemaError as exc:
            raise GaiaValidationError(f"Respuesta de puntuación inválida: {exc}") from exc
