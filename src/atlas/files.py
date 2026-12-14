"""Task context and confined file management."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import Settings
from .security.path_guard import PathSecurityError, ensure_within, safe_filename


@dataclass
class TaskContext:
    task_id: str
    question: str
    file_name: str
    workspace: Path

    def ensure_workspace(self) -> Path:
        self.workspace.mkdir(parents=True, exist_ok=True)
        return self.workspace


class FileManager:
    """All file access is confined to the workspace of the current task."""

    def __init__(self, run_root: Path) -> None:
        self.run_root = Path(run_root)

    def workspace_for(self, run_id: str, task_id: str) -> Path:
        safe_task = safe_filename(task_id, fallback="task")
        safe_run = safe_filename(run_id, fallback="run")
        return self.run_root / safe_run / "workspaces" / safe_task

    def new_context(self, run_id: str, task_id: str, question: str, file_name: str = "") -> TaskContext:
        context = TaskContext(
            task_id=task_id, question=question, file_name=file_name or "", workspace=self.workspace_for(run_id, task_id)
        )
        context.ensure_workspace()
        return context

    @staticmethod
    def resolve(context: TaskContext, relative_path: str) -> Path:
        return ensure_within(context.workspace, relative_path)

    @staticmethod
    def list_workspace(context: TaskContext) -> list[dict[str, object]]:
        context.ensure_workspace()
        files: list[dict[str, object]] = []
        for path in sorted(context.workspace.rglob("*")):
            if path.is_symlink():
                continue
            if path.is_file():
                files.append({"name": str(path.relative_to(context.workspace)), "size": path.stat().st_size})
        return files


def inbox_file_for(settings: Settings, context: TaskContext) -> Path | None:
    """Return a legitimate pre-staged task input file, if configured and present."""

    if settings.local_task_files_dir is None or not context.file_name:
        return None
    inbox = Path(settings.local_task_files_dir)
    if not inbox.is_dir():
        return None
    safe_task = safe_filename(context.task_id, fallback="task")
    safe_name = safe_filename(context.file_name, fallback="file")
    candidates = [inbox / f"{safe_task}__{safe_name}", inbox / safe_task / safe_name]
    base_resolved = inbox.resolve()
    for candidate in candidates:
        if not candidate.is_file() or candidate.is_symlink():
            continue
        resolved = candidate.resolve()
        if resolved.is_relative_to(base_resolved):
            return resolved
    return None


def copy_inbox_file(settings: Settings, context: TaskContext) -> Path | None:
    source = inbox_file_for(settings, context)
    if source is None:
        return None
    destination = ensure_within(context.workspace, safe_filename(context.file_name or source.name, fallback="file"))
    shutil.copyfile(source, destination)
    return destination


def read_text_limited(path: Path, max_chars: int) -> tuple[str, bool]:
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    truncated = len(text) > max_chars
    return text[:max_chars], truncated


__all__ = [
    "FileManager",
    "PathSecurityError",
    "TaskContext",
    "copy_inbox_file",
    "inbox_file_for",
    "read_text_limited",
]
