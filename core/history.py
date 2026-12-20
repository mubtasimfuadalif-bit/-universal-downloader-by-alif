from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4
from .utilities import redact_url


class TaskStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            return value if isinstance(value, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def create(self, kind: str, source: str, destination: str) -> dict[str, Any]:
        if source.startswith(("http://", "https://", "ftp://", "magnet:?")):
            source = redact_url(source)
        tasks = self._read()
        task = {
            "id": uuid4().hex,
            "kind": kind,
            "source": source,
            "destination": destination,
            "status": "queued",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "attempts": 0,
            "exit_code": None,
        }
        tasks.append(task)
        self._write(tasks)
        return task

    def update(self, task_id: str, **changes: Any) -> None:
        tasks = self._read()
        for task in tasks:
            if task["id"] == task_id:
                task.update(changes)
                task["updated_at"] = datetime.now(timezone.utc).isoformat()
                break
        self._write(tasks)

    def list(self) -> list[dict[str, Any]]:
        return self._read()

    def _write(self, tasks: list[dict[str, Any]]) -> None:
        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)
