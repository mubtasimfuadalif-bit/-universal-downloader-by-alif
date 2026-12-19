from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse


def validate_url(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("URL must not be empty")
    if value.startswith("magnet:?"):
        return value
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https", "ftp", "file") or not parsed.netloc:
        raise ValueError("Only HTTP, HTTPS, FTP, file, and magnet URLs are accepted")
    return value


def safe_filename(value: str, fallback: str = "ALIF_Download.bin") -> str:
    value = value.strip()
    if not value:
        return fallback
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value)
    value = value.rstrip(". ")
    if not value or value in (".", ".."):
        return fallback
    return value[:240]


def safe_output_path(directory: Path, filename: str) -> Path:
    directory = directory.resolve()
    filename = safe_filename(filename)
    candidate = (directory / filename).resolve()
    if directory not in candidate.parents:
        raise ValueError("output filename escapes the download directory")
    return candidate
