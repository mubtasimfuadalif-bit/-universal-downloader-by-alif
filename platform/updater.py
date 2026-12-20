#!/usr/bin/env python3
"""Verify and install ALIF and yt-dlp releases without replacing user data."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


ALIF_REPO = "mubtasimfuadalif-bit/-universal-downloader-by-alif"
YTDLP_REPO = "yt-dlp/yt-dlp"
USER_AGENT = "ALIF-Verified-Updater"
TIMEOUT = 20
DOWNLOAD_CHUNK_SIZE = 64 * 1024
DOWNLOAD_ATTEMPTS = 3
MAX_REPOSITORY_ARCHIVE_SIZE = 64 * 1024 * 1024
MAX_ARCHIVE_UNCOMPRESSED_SIZE = 64 * 1024 * 1024


def version_key(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", value))


def request_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError(f"Unexpected JSON response from {url}")
    return result


def request_bytes(url: str, allowed_prefix: str, max_size: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        if not response.geturl().startswith(allowed_prefix):
            raise ValueError("Download redirected away from its expected GitHub host/path")
        payload = response.read(max_size + 1)
    if len(payload) > max_size:
        raise ValueError("GitHub response exceeds the allowed size")
    return payload


def git_blob_sha(payload: bytes) -> str:
    header = f"blob {len(payload)}\0".encode("ascii")
    return hashlib.sha1(header + payload, usedforsecurity=False).hexdigest()


def repository_head_version() -> tuple[str, str, str]:
    commit = request_json(f"https://api.github.com/repos/{ALIF_REPO}/commits/main")
    commit_sha = str(commit.get("sha", ""))
    tree = commit.get("commit", {}).get("tree", {})
    tree_sha = str(tree.get("sha", "")) if isinstance(tree, dict) else ""
    if not re.fullmatch(r"[0-9a-f]{40}", commit_sha) or not re.fullmatch(r"[0-9a-f]{40}", tree_sha):
        raise ValueError("GitHub repository returned an invalid commit or tree identifier")

    raw_version_url = f"https://raw.githubusercontent.com/{ALIF_REPO}/{commit_sha}/version.txt"
    version_payload = request_bytes(
        raw_version_url,
        f"https://raw.githubusercontent.com/{ALIF_REPO}/{commit_sha}/",
        1024,
    )
    version = version_payload.decode("ascii").strip()
    if not re.fullmatch(r"\d+(?:\.\d+)*", version):
        raise ValueError("GitHub repository version is missing or invalid")
    return version, commit_sha, tree_sha


def repository_application_members(
    commit_sha: str,
    tree_sha: str,
    platform_name: str,
) -> dict[str, bytes]:
    tree_result = request_json(
        f"https://api.github.com/repos/{ALIF_REPO}/git/trees/{tree_sha}?recursive=1"
    )
    if tree_result.get("truncated") is True or not isinstance(tree_result.get("tree"), list):
        raise ValueError("GitHub repository tree is incomplete")

    if platform_name == "linux":
        required = {
            "platform/linux/alif.py",
            "platform/linux/ui.py",
            "platform/updater.py",
            "version.txt",
            "core/__init__.py",
            "core/configuration.py",
            "core/diagnostics.py",
            "core/history.py",
            "core/recovery.py",
            "core/runtime.py",
            "core/utilities.py",
        }
    else:
        required = {
            "ALIF.bat" if platform_name == "windows" else "ALIF.sh",
            "platform/updater.py",
            "version.txt",
        }
    for entry in tree_result["tree"]:
        if not isinstance(entry, dict):
            raise ValueError("GitHub repository tree contains an invalid entry")
        path = str(entry.get("path", ""))
        if path.startswith("core/") and path.count("/") == 1 and path.endswith(".py"):
            required.add(path)
    tree_blobs = {
        str(entry.get("path")): str(entry.get("sha"))
        for entry in tree_result["tree"]
        if isinstance(entry, dict)
        and str(entry.get("path")) in required
        and entry.get("type") == "blob"
        and entry.get("mode") in ("100644", "100755")
    }
    if not required.issubset(tree_blobs):
        raise ValueError("GitHub repository is missing required application files")

    archive_url = f"https://codeload.github.com/{ALIF_REPO}/zip/{commit_sha}"
    payload = request_bytes(
        archive_url,
        archive_url,
        MAX_REPOSITORY_ARCHIVE_SIZE,
    )

    archive = archive_members(payload)
    roots = {PurePosixPath(name).parts[0] for name in archive if PurePosixPath(name).parts}
    if len(roots) != 1:
        raise ValueError("GitHub repository archive has an unexpected root layout")
    root = roots.pop() + "/"
    normalized = {
        name[len(root):]: content
        for name, content in archive.items()
        if name.startswith(root) and name[len(root):]
    }
    selected: dict[str, bytes] = {}
    for name in required:
        content = normalized.get(name)
        if content is None or git_blob_sha(content) != tree_blobs[name]:
            raise ValueError(f"GitHub repository file failed Git object verification: {name}")
        selected[name] = content
    if selected["version.txt"].decode("ascii").strip() == "":
        raise ValueError("GitHub repository version file is empty")
    return selected


def official_asset(release: dict[str, Any], repo: str, name: str) -> tuple[str, str]:
    tag = str(release.get("tag_name", "")).strip()
    if not tag or not re.fullmatch(r"[A-Za-z0-9._-]+", tag):
        raise ValueError("Release tag is missing or invalid")
    for asset in release.get("assets", []):
        if asset.get("name") != name:
            continue
        url = str(asset.get("browser_download_url", ""))
        digest = str(asset.get("digest", ""))
        expected_prefix = f"https://github.com/{repo}/releases/download/{tag}/"
        if not url.startswith(expected_prefix):
            raise ValueError(f"Release asset URL is not from the official {repo} release")
        if not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
            raise ValueError(f"Release asset {name} has no trusted SHA-256 digest")
        return url, digest.removeprefix("sha256:").lower()
    raise ValueError(f"Release {tag} has no {name} asset")


def fetch_verified(url: str, expected_digest: str, temp_dir: Path | None = None) -> bytes:
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_digest):
        raise ValueError("Expected asset digest is not a valid SHA-256 value")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        temporary: Path | None = None
        try:
            digest = hashlib.sha256()
            downloaded = 0
            next_progress = 10 * 1024 * 1024
            print(
                f"[ALIF] Downloading update asset (attempt {attempt}/{DOWNLOAD_ATTEMPTS})...",
                file=sys.stderr,
                flush=True,
            )
            with tempfile.NamedTemporaryFile(
                prefix=".alif-download-",
                dir=temp_dir,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                    while chunk := response.read(DOWNLOAD_CHUNK_SIZE):
                        stream.write(chunk)
                        digest.update(chunk)
                        downloaded += len(chunk)
                        if downloaded >= next_progress:
                            print(
                                f"[ALIF] Downloaded {downloaded / (1024 * 1024):.0f} MiB...",
                                file=sys.stderr,
                                flush=True,
                            )
                            next_progress = downloaded + 10 * 1024 * 1024
            if digest.hexdigest() != expected_digest.lower():
                raise ValueError("Downloaded release asset failed SHA-256 verification")
            print("[ALIF] Update asset SHA-256 verified.", file=sys.stderr, flush=True)
            return temporary.read_bytes()
        except KeyboardInterrupt:
            raise
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            http.client.IncompleteRead,
        ) as exc:
            retryable = (
                not isinstance(exc, urllib.error.HTTPError)
                or exc.code in (408, 425, 429)
                or 500 <= exc.code < 600
            )
            if not retryable or attempt == DOWNLOAD_ATTEMPTS:
                raise
            print(
                f"[ALIF] Update download temporarily failed; retrying "
                f"({attempt + 1}/{DOWNLOAD_ATTEMPTS}).",
                file=sys.stderr,
            )
            time.sleep(min(2 ** (attempt - 1), 4))
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    raise RuntimeError("Update download attempts were exhausted")


def atomic_write(path: Path, payload: bytes, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if executable:
            temporary.chmod(temporary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def installed_ytdlp_version(target: Path) -> str:
    candidates = [target]
    found = shutil.which("yt-dlp") or shutil.which("yt-dlp.exe")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            result = subprocess.run(
                [str(candidate), "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if result.returncode == 0:
            return (result.stdout or result.stderr).strip().splitlines()[0]
    return ""


def ytdlp_asset_name(platform_name: str, machine: str) -> tuple[str, bool]:
    architecture = machine.lower()
    if platform_name == "windows":
        if architecture in ("arm64", "aarch64"):
            return "yt-dlp_arm64.exe", False
        if architecture in ("x86", "i386", "i686"):
            return "yt-dlp_x86.exe", False
        if architecture in ("amd64", "x86_64"):
            return "yt-dlp.exe", False
    elif platform_name == "linux":
        if architecture in ("x86_64", "amd64"):
            return "yt-dlp_linux", False
        if architecture in ("aarch64", "arm64"):
            return "yt-dlp_linux_aarch64", False
        if architecture in ("armv7l", "armv7"):
            return "yt-dlp_linux_armv7l.zip", True
    raise ValueError(f"Official yt-dlp binary is not published for {platform_name}/{machine}")


def update_ytdlp_binary(platform_name: str, target_dir: Path) -> bool:
    asset_name, is_zip = ytdlp_asset_name(platform_name, platform.machine())
    release = request_json(f"https://api.github.com/repos/{YTDLP_REPO}/releases/latest")
    tag = str(release.get("tag_name", "")).lstrip("v")
    target = target_dir / ("yt-dlp.exe" if platform_name == "windows" else "yt-dlp")
    current = installed_ytdlp_version(target)
    if current and version_key(current) >= version_key(tag):
        print(f"[ALIF] yt-dlp {current} is current.")
        return False

    url, digest = official_asset(release, YTDLP_REPO, asset_name)
    payload = fetch_verified(url, digest)
    if is_zip:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            if archive.testzip() is not None:
                raise ValueError("Official yt-dlp ZIP failed its integrity check")
            member = next(
                (
                    name for name in archive.namelist()
                    if PurePosixPath(name).name == "yt-dlp_linux_armv7l"
                ),
                None,
            )
            if member is None:
                raise ValueError("Official ARMv7 release ZIP has no expected executable")
            payload = archive.read(member)

    target_dir.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".yt-dlp-verify-", dir=target_dir)
    temporary = Path(temp_name)
    os.close(fd)
    try:
        temporary.write_bytes(payload)
        if platform_name == "linux":
            temporary.chmod(temporary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        result = subprocess.run(
            [str(temporary), "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        actual_version = (result.stdout or result.stderr).strip().splitlines()
        if result.returncode != 0 or not actual_version or actual_version[0].lstrip("v") != tag:
            raise ValueError(f"Verified yt-dlp executable failed version check for {tag}")
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"[ALIF] yt-dlp updated to {tag} and verified at {target}.")
    return True


def update_termux_ytdlp(cache_dir: Path, force: bool = False) -> bool:
    cache_dir.mkdir(parents=True, exist_ok=True)
    marker = cache_dir / "termux-ytdlp-update"
    try:
        last_update = int(marker.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        last_update = 0
    now = int(time.time())
    if not force and now - last_update < 86400:
        print("[ALIF] Termux package update check was completed in the last 24 hours.")
        return False
    for command in (["pkg", "update", "-y"], ["pkg", "install", "yt-dlp", "-y"]):
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"Termux package command failed: {' '.join(command)}")
    atomic_write(marker, f"{now}\n".encode("ascii"))
    print("[ALIF] Termux yt-dlp package checked/updated through signed pkg repositories.")
    return True


def archive_members(payload: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        infos = archive.infolist()
        if sum(info.file_size for info in infos) > MAX_ARCHIVE_UNCOMPRESSED_SIZE:
            raise ValueError("ALIF release ZIP exceeds the allowed uncompressed size")
        if archive.testzip() is not None:
            raise ValueError("ALIF release ZIP failed its integrity check")
        members: dict[str, bytes] = {}
        for info in infos:
            path = PurePosixPath(info.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("ALIF release ZIP contains an unsafe path")
            members[info.filename] = archive.read(info.filename)
    return members


def update_linux_app(members: dict[str, bytes], app_root: Path) -> None:
    updates: dict[Path, bytes] = {}
    for name, payload in members.items():
        path = PurePosixPath(name)
        if path.parts == ("platform", "linux", "alif.py"):
            updates[app_root / "alif.py"] = payload
        elif path.parts == ("platform", "linux", "ui.py"):
            updates[app_root / "ui.py"] = payload
        elif len(path.parts) == 2 and path.parts[0] == "core" and path.suffix == ".py":
            updates[app_root / "core" / path.name] = payload
        elif path.parts == ("platform", "updater.py"):
            updates[app_root / "updater.py"] = payload
    required = {app_root / "alif.py", app_root / "ui.py", app_root / "updater.py"}
    if not required.issubset(updates):
        raise ValueError("ALIF release ZIP is missing required Linux application files")
    for path, payload in updates.items():
        if path.suffix == ".py":
            compile(payload.decode("utf-8"), str(path), "exec")
    replace_files_transactionally(updates)


def replace_files_transactionally(updates: dict[Path, bytes]) -> None:
    if not updates:
        raise ValueError("No application files were selected for update")
    for destination in updates:
        destination.parent.mkdir(parents=True, exist_ok=True)
    roots = {path.parent for path in updates}
    common = Path(os.path.commonpath([str(root) for root in roots]))
    with tempfile.TemporaryDirectory(prefix=".alif-update-", dir=common) as directory:
        stage = Path(directory)
        originals: dict[Path, tuple[bytes, int] | None] = {}
        staged: dict[Path, Path] = {}
        for index, (destination, payload) in enumerate(updates.items()):
            originals[destination] = (
                (destination.read_bytes(), stat.S_IMODE(destination.stat().st_mode))
                if destination.is_file()
                else None
            )
            staged_path = stage / str(index)
            staged_path.write_bytes(payload)
            mode = stat.S_IMODE(destination.stat().st_mode) if destination.exists() else (0o755 if destination.suffix == ".sh" else 0o644)
            staged_path.chmod(mode)
            staged[destination] = staged_path
        replaced: list[Path] = []
        try:
            for destination, staged_path in staged.items():
                replaced.append(destination)
                os.replace(staged_path, destination)
        except (OSError, KeyboardInterrupt):
            for destination in reversed(replaced):
                original = originals[destination]
                if original is None:
                    destination.unlink(missing_ok=True)
                else:
                    original_bytes, original_mode = original
                    atomic_write(destination, original_bytes)
                    destination.chmod(original_mode)
            raise


def update_application(
    platform_name: str,
    current_version: str,
    target: Path,
    app_root: Path | None,
    updater_target: Path | None,
    secondary_target: Path | None = None,
) -> bool:
    current_key = version_key(current_version)
    if not current_key:
        raise ValueError(f"Installed application version is invalid: {current_version}")

    release: dict[str, Any] | None = None
    release_tag = ""
    release_key: tuple[int, ...] = ()
    release_error: Exception | None = None
    print(f"[ALIF] Checking the latest published release from {ALIF_REPO}.")
    try:
        release = request_json(f"https://api.github.com/repos/{ALIF_REPO}/releases/latest")
        release_tag = str(release.get("tag_name", "")).strip()
        release_key = version_key(release_tag.lstrip("v"))
        if not release_key:
            raise ValueError("Latest application release has no valid version")
    except (
        OSError,
        ValueError,
        RuntimeError,
        urllib.error.URLError,
        json.JSONDecodeError,
        http.client.HTTPException,
        TimeoutError,
    ) as exc:
        release_error = exc
        print(f"[ALIF] Published release check failed: {exc}", file=sys.stderr)

    repository_version = ""
    repository_key: tuple[int, ...] = ()
    commit_sha = ""
    tree_sha = ""
    repository_error: Exception | None = None
    print(f"[ALIF] Checking {ALIF_REPO} main for versioned repository updates.")
    try:
        repository_version, commit_sha, tree_sha = repository_head_version()
        repository_key = version_key(repository_version)
    except (
        OSError,
        ValueError,
        RuntimeError,
        urllib.error.URLError,
        json.JSONDecodeError,
        http.client.HTTPException,
        TimeoutError,
    ) as exc:
        repository_error = exc
        print(f"[ALIF] Repository source check failed: {exc}", file=sys.stderr)

    release_is_newer = bool(release_key and release_key > current_key)
    repository_is_newer = bool(repository_key and repository_key > current_key)
    if not release_is_newer and not repository_is_newer:
        if release_error or repository_error:
            raise RuntimeError(
                f"Could not confirm all application update sources "
                f"(published release: {release_error or 'checked'}; "
                f"repository source: {repository_error or 'checked'})"
            )
        print(
            f"[ALIF] Installed application v{current_version}; latest published "
            f"release is {release_tag or 'unavailable'} and repository main is "
            f"{repository_version or 'unavailable'}. No newer version is available."
        )
        return False

    if repository_is_newer and (not release_is_newer or repository_key > release_key):
        members = repository_application_members(commit_sha, tree_sha, platform_name)
        version_file = members.pop("version.txt").decode("ascii").strip()
        if version_key(version_file) != repository_key:
            raise ValueError("Repository archive version does not match verified repository metadata")
        version = version_file
        source = f"verified repository commit {commit_sha[:12]}"
    else:
        assert release is not None
        archive_name = f"Universal-Downloader-by-Alif-{release_tag}.zip"
        url, digest = official_asset(release, ALIF_REPO, archive_name)
        members = archive_members(fetch_verified(url, digest))
        version = release_tag.lstrip("v")
        source = f"published release {release_tag}"

    if platform_name == "linux":
        if app_root is None:
            raise ValueError("Linux updates require an application directory")
        update_linux_app(members, app_root)
    else:
        member = "ALIF.bat" if platform_name == "windows" else "ALIF.sh"
        if member not in members:
            raise ValueError(f"ALIF update is missing {member}")
        updates = {target: members[member]}
        if updater_target is not None and "platform/updater.py" in members:
            updates[updater_target] = members["platform/updater.py"]
        if secondary_target is not None:
            updates[secondary_target] = members[member]
        replace_files_transactionally(updates)
    print(
        f"[ALIF] Application updated to {version} from the {source}; "
        "user settings and downloads were not changed."
    )
    return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install verified ALIF and yt-dlp updates")
    parser.add_argument("--platform", required=True, choices=("linux", "windows", "termux"))
    parser.add_argument("--app-version", required=True)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--app-root", type=Path)
    parser.add_argument("--updater-target", type=Path)
    parser.add_argument("--secondary-target", type=Path)
    parser.add_argument("--yt-dlp-dir", type=Path, required=True)
    parser.add_argument("--termux-cache", type=Path)
    parser.add_argument("--skip-app", action="store_true")
    parser.add_argument("--skip-yt-dlp", action="store_true")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    app_updated = False
    failures: list[str] = []

    if not args.skip_app:
        try:
            if args.target is None and args.platform != "linux":
                raise ValueError("Windows and Termux updates require --target")
            app_updated = update_application(
                args.platform,
                args.app_version,
                args.target or Path(),
                args.app_root,
                args.updater_target,
                args.secondary_target,
            )
        except KeyboardInterrupt:
            print("[ALIF] Application update cancelled; the installed version was kept.", file=sys.stderr)
            return 130
        except (
            OSError,
            ValueError,
            RuntimeError,
            urllib.error.URLError,
            json.JSONDecodeError,
            http.client.HTTPException,
            TimeoutError,
            zipfile.BadZipFile,
            subprocess.SubprocessError,
        ) as exc:
            message = f"application update failed: {exc}"
            print(f"[ALIF] {message}; checking remaining components.", file=sys.stderr)
            failures.append(message)

    if not args.skip_yt_dlp:
        try:
            if args.platform == "termux":
                cache = args.termux_cache or Path.home() / ".cache" / "alif"
                update_termux_ytdlp(cache, force=args.force)
            else:
                update_ytdlp_binary(args.platform, args.yt_dlp_dir)
        except KeyboardInterrupt:
            print("[ALIF] Update cancelled while checking the downloader; the installed version was kept.", file=sys.stderr)
            return 10 if app_updated else 130
        except (
            OSError,
            ValueError,
            RuntimeError,
            urllib.error.URLError,
            json.JSONDecodeError,
            http.client.HTTPException,
            TimeoutError,
            zipfile.BadZipFile,
            subprocess.SubprocessError,
        ) as exc:
            message = f"downloader update failed: {exc}"
            print(f"[ALIF] {message}; application update status is unaffected.", file=sys.stderr)
            failures.append(message)

    if failures:
        print("[ALIF] Update check finished with issues: " + "; ".join(failures), file=sys.stderr)
    return 10 if app_updated else 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
