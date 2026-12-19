from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class UpdateCheck:
    current: str
    latest: str
    available: bool
    url: str


def version_tuple(value: str) -> tuple[int, ...]:
    cleaned = value.strip().lower().lstrip("v")
    parts: list[int] = []
    for item in cleaned.split("."):
        digits = "".join(char for char in item if char.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def check_github_release(owner_repo: str, current: str, timeout: float = 8.0) -> UpdateCheck:
    url = f"https://api.github.com/repos/{owner_repo}/releases/latest"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    latest = str(data.get("tag_name", current)).strip().lstrip("v")
    release_url = str(data.get("html_url", f"https://github.com/{owner_repo}/releases/latest"))
    return UpdateCheck(current, latest, version_tuple(latest) > version_tuple(current), release_url)


def verify_sha256(path: Path, expected: str) -> bool:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().lower() == expected.strip().lower()
