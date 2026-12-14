"""Filesystem confinement and safe ZIP extraction."""

from __future__ import annotations

import os
import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class PathSecurityError(ValueError):
    """Raised when a path or archive member violates confinement rules."""


def safe_filename(name: str, fallback: str = "file") -> str:
    """Return a harmless basename derived from untrusted input."""

    base = os.path.basename(str(name).replace("\\", "/")).strip()
    base = base.replace("\x00", "")
    if base in {"", ".", ".."}:
        return fallback
    stem, dot, suffix = base.rpartition(".")
    if not dot:
        stem, suffix = base, ""
    stem = re.sub(r"[^A-Za-z0-9._ -]", "_", stem).strip(" .") or fallback
    suffix = re.sub(r"[^A-Za-z0-9.]", "", suffix)[:12]
    safe = f"{stem[:100]}.{suffix}" if suffix else stem[:100]
    return safe


def _raw_parts(path: Path) -> tuple[str, ...]:
    return tuple(part for part in path.parts if part not in {"", "."})


def ensure_within(base: Path, target: str | Path) -> Path:
    """Resolve ``target`` and ensure it stays inside ``base`` without symlinks."""

    base_path = Path(base)
    base_path.mkdir(parents=True, exist_ok=True)
    base_resolved = base_path.resolve()
    raw = Path(target)
    if raw.is_absolute():
        raise PathSecurityError("No se permiten rutas absolutas fuera del espacio de trabajo")
    if any(part == ".." for part in raw.parts):
        raise PathSecurityError("No se permite '..' en rutas de archivo")
    candidate = base_path / raw
    current = base_path
    for part in _raw_parts(raw):
        current = current / part
        if current.is_symlink():
            raise PathSecurityError("No se permiten enlaces simbólicos en el espacio de trabajo")
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(base_resolved):
        raise PathSecurityError("La ruta escapa del espacio de trabajo de la tarea")
    return resolved


def safe_join(base: Path, *parts: str) -> Path:
    """Join untrusted parts under ``base`` using :func:`ensure_within`."""

    relative = Path(*[safe_filename(part) for part in parts if part])
    return ensure_within(base, relative)


@dataclass(frozen=True)
class ZipMember:
    name: str
    file_size: int
    compress_size: int
    is_dir: bool


def _member_is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0o170000
    return mode == stat.S_IFLNK


def validate_zip_entries(
    zf: zipfile.ZipFile,
    *,
    max_entries: int,
    max_uncompressed_bytes: int,
    max_ratio: int,
) -> list[ZipMember]:
    """Validate every archive member before any extraction happens."""

    infos = zf.infolist()
    if len(infos) > max_entries:
        raise PathSecurityError(f"El ZIP supera el máximo de {max_entries} entradas")
    total_uncompressed = 0
    members: list[ZipMember] = []
    for info in infos:
        name = info.filename
        if not name or "\x00" in name:
            raise PathSecurityError("Entrada ZIP con nombre inválido")
        if info.flag_bits & 0x1:
            raise PathSecurityError("No se admiten entradas ZIP cifradas")
        if _member_is_symlink(info):
            raise PathSecurityError(f"Enlace simbólico rechazado en ZIP: {name}")
        normalized = name.replace("\\", "/")
        pure = PurePosixPath(normalized)
        if normalized.startswith("/") or pure.is_absolute() or ".." in pure.parts:
            raise PathSecurityError(f"Ruta insegura en ZIP: {name}")
        if any(part in {"", "."} for part in normalized.rstrip("/").split("/")):
            raise PathSecurityError(f"Ruta insegura en ZIP: {name}")
        is_dir = info.is_dir() or normalized.endswith("/")
        total_uncompressed += info.file_size
        if info.file_size > max_uncompressed_bytes or total_uncompressed > max_uncompressed_bytes:
            raise PathSecurityError("El ZIP supera el tamaño descomprimido máximo permitido")
        if info.file_size > 0 and info.compress_size > 0 and (info.file_size / info.compress_size) > max_ratio:
            raise PathSecurityError("El ZIP supera la ratio de compresión máxima (posible zip bomb)")
        if info.compress_size == 0 and info.file_size > 0:
            raise PathSecurityError("El ZIP contiene una entrada con ratio de compresión infinita")
        members.append(
            ZipMember(name=normalized, file_size=info.file_size, compress_size=info.compress_size, is_dir=is_dir)
        )
    return members


def extract_zip(
    archive: Path,
    dest: Path,
    *,
    members: set[str] | None = None,
    max_entries: int = 100,
    max_uncompressed_bytes: int = 50 * 1024 * 1024,
    max_ratio: int = 100,
) -> list[Path]:
    """Safely extract selected ZIP entries into ``dest`` and return written paths."""

    dest.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with zipfile.ZipFile(archive) as zf:
        validated = validate_zip_entries(
            zf, max_entries=max_entries, max_uncompressed_bytes=max_uncompressed_bytes, max_ratio=max_ratio
        )
        for member in validated:
            if members is not None and member.name not in members:
                continue
            target = ensure_within(dest, Path(member.name))
            if member.is_dir:
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            total = 0
            with zf.open(member.name) as source, target.open("wb") as sink:
                while True:
                    chunk = source.read(64 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_uncompressed_bytes:
                        raise PathSecurityError("Entrada ZIP que excede el tamaño máximo durante la extracción")
                    sink.write(chunk)
            written.append(target)
    return written
