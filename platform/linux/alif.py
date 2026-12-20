#!/usr/bin/env python3
"""ALIF CYBER ENGINE Linux/Termux-compatible terminal client."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlsplit

app_root = Path(__file__).resolve().parent
user_bin = Path.home() / ".local" / "bin"
os.environ["PATH"] = str(user_bin) + os.pathsep + os.environ.get("PATH", "")
sys.path.insert(0, str(app_root))
sys.path.insert(0, str(app_root.parents[1] if app_root.name == "linux" else app_root))
from core.configuration import Config as SharedConfig, ConfigError
from core.history import TaskStore
from core.runtime import RuntimeProbe
from core.utilities import redact_url, safe_output_path, safe_filename, validate_url
from core.diagnostics import diagnostic_report
from core.recovery import classify_failure, recovery_steps
from core.runtime import RuntimeProbe
from ui import TerminalUI


VERSION = "31.6"
UI = TerminalUI(VERSION)


def xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


class Config(SharedConfig):
    def dir(self, name: str) -> Path:
        return self.directory(name)


class Engine:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._dependency_cache = None
        self.history = xdg_config_home() / "alif" / "history.log"
        self.history.parent.mkdir(parents=True, exist_ok=True)
        self.tasks = TaskStore(xdg_config_home() / "alif" / "tasks.json")

    def dependencies(self, refresh: bool = False) -> dict[str, tuple[bool, str]]:
        if self._dependency_cache is not None and not refresh:
            return self._dependency_cache
        statuses = RuntimeProbe().dependencies()
        self._dependency_cache = {
            name: (status.installed, status.version)
            for name, status in statuses.items()
        }
        return self._dependency_cache

    def log(self, kind: str, status: str, url: str) -> None:
        from datetime import datetime

        with self.history.open("a", encoding="utf-8") as handle:
            handle.write(
                f"{datetime.now().isoformat(timespec='seconds')} "
                f"[{status}] [{kind}] {redact_url(url)}\n"
            )

    def open_folder(self, path: Path) -> None:
        for command in ("xdg-open", "termux-open"):
            if shutil.which(command):
                subprocess.Popen(
                    [command, str(path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return

    def net_args(self) -> list[str]:
        args: list[str] = []
        if self.config.data["proxy"]:
            args += ["--proxy", str(self.config.data["proxy"])]
        if self.config.data["cookies"]:
            cookie = Path(str(self.config.data["cookies"])).expanduser()
            if cookie.is_file():
                args += ["--cookies", str(cookie)]
        if self.config.data["rate"]:
            args += ["--limit-rate", str(self.config.data["rate"])]
        if self.config.data["force_ipv4"]:
            args.append("--force-ipv4")
        return args

    def extra_args(self) -> list[str]:
        args = [
            "--no-mtime",
            "--retries",
            "10",
            "--fragment-retries",
            "10",
            "--socket-timeout",
            "30",
            "--concurrent-fragments",
            str(self.config.data["fragments"]),
            "--buffer-size",
            "16M",
        ]
        if self.config.data["metadata"]:
            args.append("--embed-metadata")
        if self.config.data["thumbnail"]:
            args.append("--embed-thumbnail")
        if self.config.data["chapters"]:
            args.append("--embed-chapters")
        if self.config.data["subs"]:
            args += ["--embed-subs", "--sub-langs", "en.*,bn"]
        if self.config.data["sponsorblock"]:
            args += ["--sponsorblock-remove", "sponsor,selfpromo,interaction"]
        if self.config.data["archive"]:
            args += ["--download-archive", str(Path(self.config.data["main_dir"]) / "archive.txt")]
        if self.config.data["sleep"]:
            args += ["--sleep-requests", str(self.config.data["sleep"])]
        return args

    @staticmethod
    def run_backend(command: list[str]) -> tuple[int, str]:
        output: list[str] = []
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            assert process.stdout is not None
            for line in process.stdout:
                print(line, end="")
                output.append(line)
                if len(output) > 160:
                    del output[:40]
            return process.wait(), "".join(output)
        except KeyboardInterrupt:
            if "process" in locals() and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            return 130, "".join(output)
        except OSError as exc:
            return 127, str(exc)

    @staticmethod
    def is_youtube(url: str) -> bool:
        host = urlsplit(url).hostname or ""
        host = host.lower()
        return host == "youtu.be" or host.endswith((".youtube.com", ".youtube-nocookie.com"))

    def run_media_pass(self, command: list[str]) -> tuple[int, str]:
        return self.run_backend(command)

    def explain_failure(self, failure) -> None:
        UI.message(f"[X] {failure.summary}", "error")
        UI.message(f"    {failure.guidance}", "warning")

    def mark_interrupted(self, task_id: str, kind: str, source: str) -> int:
        UI.message("\n[!] Download interrupted; partial files are left for backend resume.", "warning")
        self.log(kind, "INTERRUPTED", source)
        self.tasks.update(task_id, status="interrupted", exit_code=130)
        return 130

    def media(
        self,
        url: str,
        fmt: str,
        mode: str,
        playlist: bool = False,
        playlist_items: str = "",
        clip_args: Iterable[str] = (),
    ) -> int:
        try:
            url = validate_url(url)
        except ValueError as exc:
            print(f"[ALIF] ERROR: {exc}")
            return 2
        if not shutil.which("yt-dlp"):
            print("[ALIF] ERROR: yt-dlp is missing.")
            print("Install it with: sudo apt install yt-dlp")
            return 127

        target = self.config.dir("Audios" if mode in ("mp3", "m4a", "opus") else "Videos")
        task = self.tasks.create("media", url, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
        tag = {"mp3": "[MP3]", "m4a": "[M4A]", "opus": "[Audio]"}.get(mode, "")
        if playlist:
            template = str(target / "%(playlist_title|Playlist)s" / "%(playlist_index)03d - %(title).120s %(ext)s")
        else:
            template = str(target / f"%(title).120s {tag}.%(ext)s")

        base = [
            "yt-dlp",
            "--yes-playlist" if playlist else "--no-playlist",
            "-f",
            fmt,
            "-o",
            template,
        ]
        if playlist_items:
            base += ["--playlist-items", playlist_items]
        base += list(clip_args)
        base += self.extra_args()
        base += self.net_args()

        if mode == "mp3":
            base += ["-x", "--audio-format", "mp3", "--audio-quality", "320K"]
        elif mode == "m4a":
            base += ["-x", "--audio-format", "m4a", "--audio-quality", "0"]
        elif self.config.data["compat"] and shutil.which("ffmpeg"):
            base += ["--merge-output-format", "mp4"]

        print(f"\n[*] Download target: {target}")
        print("[*] Initial attempt: yt-dlp default extractor and selected format.")
        last_rc, output = self.run_media_pass(base + [url])
        if last_rc == 130:
            return self.mark_interrupted(task["id"], f"media/{mode}", url)

        youtube = self.is_youtube(url)
        qjs_available = RuntimeProbe().dependencies()["quickjs"].installed
        transient_retries = 0
        quickjs_attempted = False
        client_attempts = 0
        browser_cookie_attempted = False
        while last_rc != 0:
            failure = classify_failure(output, last_rc)
            steps = recovery_steps(
                failure,
                is_youtube=youtube,
                quickjs_available=qjs_available,
                retry_count=transient_retries,
                quickjs_attempted=quickjs_attempted,
                client_attempt=client_attempts,
            )
            if not steps:
                break

            next_action = steps[0]
            if next_action.action == "retry":
                transient_retries += 1
                UI.message(
                    f"\n[!] Temporary failure; retry {transient_retries}/2 in {next_action.delay}s.",
                    "warning",
                )
                try:
                    time.sleep(next_action.delay)
                except KeyboardInterrupt:
                    return self.mark_interrupted(task["id"], f"media/{mode}", url)
                command = base + ["--retries", "10", "--fragment-retries", "10", url]
                last_rc, output = self.run_media_pass(command)
                if last_rc == 130:
                    return self.mark_interrupted(task["id"], f"media/{mode}", url)
                continue

            if next_action.action == "quickjs":
                quickjs_attempted = True
                UI.message("\n[*] JavaScript challenge reported; trying yt-dlp with detected QuickJS.", "info")
                js_args = [
                    "--no-js-runtimes",
                    "--js-runtimes",
                    "quickjs",
                    "--remote-components",
                    "ejs:github",
                ]
                last_rc, output = self.run_media_pass(base + js_args + [url])
                if last_rc == 130:
                    return self.mark_interrupted(task["id"], f"media/{mode}", url)
                continue

            if next_action.action == "client":
                client_attempts += 1
                client_args = [
                    "--extractor-args",
                    f"youtube:player_client={next_action.client}",
                ]
                UI.message(
                    f"\n[*] Extractor compatibility error; trying supported YouTube client {next_action.client}.",
                    "info",
                )
                last_rc, output = self.run_media_pass(base + client_args + [url])
                if last_rc == 130:
                    return self.mark_interrupted(task["id"], f"media/{mode}", url)
                continue

            if next_action.action == "ask_cookies":
                if browser_cookie_attempted:
                    self.explain_failure(failure)
                    break
                browser_cookie_attempted = True
                UI.message(
                    "\n[!] This media may require an authorized signed-in session. "
                    "Only continue for an account and content you are authorized to access.",
                    "warning",
                )
                browser = str(self.config.data["cookies_browser"])
                try:
                    consent = ask(
                        f"Read your {browser} cookies for this one download? "
                        "The browser will not be closed. [y/N]: "
                    ).lower()
                except KeyboardInterrupt:
                    UI.message("\n[!] Download cancelled before reading browser cookies.", "warning")
                    self.log(f"media/{mode}", "INTERRUPTED", url)
                    self.tasks.update(task["id"], status="interrupted", exit_code=130)
                    return 130
                if consent not in ("y", "yes"):
                    break
                command = base + [
                    "--cookies-from-browser",
                    browser,
                    "--impersonate",
                    str(self.config.data["impersonate"]),
                    url,
                ]
                last_rc, output = self.run_media_pass(command)
                if last_rc == 130:
                    return self.mark_interrupted(task["id"], f"media/{mode}", url)
                continue

        if last_rc != 0:
            failure = classify_failure(output, last_rc)
            self.explain_failure(failure)
        else:
            print(f"\n[ALIF] Download completed successfully.\nSaved in: {target}")
            self.log(f"media/{mode}", "OK", url)
            self.tasks.update(task["id"], status="completed", exit_code=0)
            if self.config.data["auto_open"]:
                self.open_folder(target)
        if last_rc != 0:
            self.tasks.update(task["id"], status="failed", exit_code=last_rc)
        return last_rc

    def direct_file(self, url: str, filename: str = "") -> int:
        try:
            url = validate_url(url)
        except ValueError as exc:
            print(f"[ALIF] ERROR: {exc}")
            return 2
        aria2 = shutil.which("aria2c")
        target = self.config.dir("Files")
        task = self.tasks.create("file", url, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
        requested_name = safe_filename(filename) if filename else ""
        path_name = Path(unquote(urlsplit(url).path)).name
        fallback_name = safe_filename(path_name)
        aria_rc = 127
        if aria2:
            aria_args = [
                aria2,
                "-x",
                str(self.config.data["threads"]),
                "-s",
                str(self.config.data["splits"]),
                "-k",
                "1M",
                "-c",
                "--max-tries=3",
                "--retry-wait=3",
                "--file-allocation=none",
                "--console-log-level=warn",
                "--summary-interval=1",
                "--content-disposition-default-utf8=true",
                "-d",
                str(target),
                "-U",
                "Mozilla/5.0",
            ]
            if self.config.data["proxy"]:
                aria_args.append(f"--all-proxy={self.config.data['proxy']}")
            if self.config.data["rate"]:
                aria_args.append(f"--max-overall-download-limit={self.config.data['rate']}")
            args = list(aria_args)
            if requested_name:
                args += ["-o", requested_name]
            args.append(url)
            try:
                aria_rc = subprocess.run(args).returncode
            except KeyboardInterrupt:
                return self.mark_interrupted(task["id"], "file", url)
            except OSError as exc:
                print(f"[!] aria2c could not start: {exc}")
            if aria_rc == 0:
                self.log("file", "OK", url)
                self.tasks.update(task["id"], status="completed", exit_code=0)
                if self.config.data["auto_open"]:
                    self.open_folder(target)
                return 0
            if fallback_name != requested_name:
                print("[!] aria2c failed; retrying with the filename from the URL.")
                retry_args = aria_args + ["-o", fallback_name, url]
                try:
                    aria_rc = subprocess.run(retry_args).returncode
                except KeyboardInterrupt:
                    return self.mark_interrupted(task["id"], "file", url)
                except OSError as exc:
                    print(f"[!] aria2c filename retry could not start: {exc}")
                if aria_rc == 0:
                    self.log("file", "OK", url)
                    self.tasks.update(task["id"], status="completed", exit_code=0)
                    if self.config.data["auto_open"]:
                        self.open_folder(target)
                    return 0
            print("[!] aria2c failed after its filename retry; falling back to curl.")

        curl = shutil.which("curl")
        if not curl:
            if aria2:
                print("[ALIF] ERROR: aria2c failed and curl fallback is unavailable.")
            else:
                print("[ALIF] ERROR: neither aria2c nor curl is available.")
            exit_code = aria_rc if aria2 else 127
            self.tasks.update(task["id"], status="failed", exit_code=exit_code)
            self.log("file", "FAIL", url)
            return exit_code
        output = requested_name or fallback_name
        output_path = safe_output_path(target, output)
        curl_args = [
            curl,
            "--fail",
            "--show-error",
            "--location",
            "--continue-at",
            "-",
            "--retry",
            "5",
            "--retry-connrefused",
            "--retry-delay",
            "2",
            "--connect-timeout",
            "30",
            "--user-agent",
            "Mozilla/5.0",
            "--output",
            str(output_path),
        ]
        if self.config.data["proxy"]:
            curl_args += ["--proxy", str(self.config.data["proxy"])]
        if self.config.data["rate"]:
            curl_args += ["--limit-rate", str(self.config.data["rate"])]
        curl_args.append(url)
        try:
            rc = subprocess.run(curl_args).returncode
        except KeyboardInterrupt:
            return self.mark_interrupted(task["id"], "file", url)
        except OSError as exc:
            print(f"[ALIF] ERROR: curl could not start: {exc}")
            rc = 127
        status = "OK" if rc == 0 else "FAIL"
        self.log("file", status, url)
        self.tasks.update(task["id"], status="completed" if rc == 0 else "failed", exit_code=rc)
        if rc == 0:
            print(f"\n[ALIF] Download completed successfully.\nSaved in: {target}")
            if self.config.data["auto_open"]:
                self.open_folder(target)
        return rc

    def torrent(self, source: str) -> int:
        if source.startswith("magnet:?") or source.lower().startswith(("http://", "https://")):
            try:
                source = validate_url(source)
            except ValueError as exc:
                print(f"[ALIF] ERROR: {exc}")
                return 2
        else:
            path = Path(source).expanduser()
            if not path.is_file():
                print(f"[ALIF] ERROR: torrent file not found: {path}")
                return 2
            source = str(path.resolve())
        aria2 = shutil.which("aria2c")
        if not aria2:
            print("[ALIF] ERROR: aria2c is required for torrents.")
            return 127
        target = self.config.dir("Torrents")
        task = self.tasks.create("torrent", source, str(target))
        self.tasks.update(task["id"], status="running", attempts=1)
        args = [
            aria2,
            "--seed-time=0",
            "--bt-max-peers=100",
            "--enable-dht=true",
            "--enable-peer-exchange=true",
            "--file-allocation=none",
            "-d",
            str(target),
        ]
        if self.config.data["rate"]:
            args.append(f"--max-overall-download-limit={self.config.data['rate']}")
        args.append(source)
        try:
            rc = subprocess.run(args).returncode
        except KeyboardInterrupt:
            return self.mark_interrupted(task["id"], "torrent", source)
        self.log("torrent", "OK" if rc == 0 else "FAIL", source)
        self.tasks.update(task["id"], status="completed" if rc == 0 else "failed", exit_code=rc)
        return rc

    def batch(self, path: str, media_mode: bool) -> int:
        batch_file = Path(path).expanduser()
        if not batch_file.is_file():
            print(f"[ALIF] ERROR: batch file not found: {batch_file}")
            return 2
        if media_mode:
            if not shutil.which("yt-dlp"):
                print("[ALIF] ERROR: yt-dlp is required for media batch downloads.")
                return 127
            fmt = "bv*+ba/b"
            target = self.config.dir("Videos")
            template = str(target / "%(title).120s.%(ext)s")
            args = [
                "yt-dlp",
                "-a",
                str(batch_file),
                "-f",
                fmt,
                "--merge-output-format",
                "mp4",
                "-o",
                template,
            ] + self.extra_args() + self.net_args()
            try:
                rc = subprocess.run(args).returncode
            except KeyboardInterrupt:
                self.log("batch", "INTERRUPTED", str(batch_file))
                return 130
        else:
            aria2 = shutil.which("aria2c")
            if not aria2:
                print("[ALIF] ERROR: aria2c is required for batch file downloads.")
                return 127
            target = self.config.dir("Files")
            args = [
                aria2,
                "-x",
                str(self.config.data["threads"]),
                "-s",
                str(self.config.data["splits"]),
                "-j",
                "3",
                "-i",
                str(batch_file),
                "-d",
                str(target),
            ]
            try:
                rc = subprocess.run(args).returncode
            except KeyboardInterrupt:
                self.log("batch", "INTERRUPTED", str(batch_file))
                return 130
        self.log("batch", "OK" if rc == 0 else "FAIL", str(batch_file))
        return rc


def ask(prompt: str) -> str:
    return input(prompt).strip()


def ask_url(prompt: str = "Target URL: ") -> str:
    value = ask(prompt)
    if value.lower() == "v":
        for command in (["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"]):
            executable = shutil.which(command[0])
            if executable:
                try:
                    value = subprocess.run(
                        [executable, *command[1:]],
                        capture_output=True,
                        text=True,
                        timeout=3,
                        check=True,
                    ).stdout.strip()
                    break
                except (OSError, subprocess.SubprocessError):
                    continue
        if not value:
            UI.message("[!] Clipboard unavailable; install wl-clipboard or xclip.", "warning")
            return ""
    if value.startswith("?") and len(value) > 1:
        value = f"ytsearch1:{value[1:]}"
    return value


def quality_menu(
    engine: Engine,
    url: str,
    playlist: bool = False,
    clip_args: Iterable[str] = (),
) -> int:
    presets = {
        "1": ("bv*+ba/b", "video"),
        "2": ("bv*[height<=2160]+ba/b", "video"),
        "3": ("bv*[height<=1440]+ba/b", "video"),
        "4": ("bv*[height<=1080]+ba/b", "video"),
        "5": ("bv*[height<=720]+ba/b", "video"),
        "6": ("bv*[height<=480]+ba/b", "video"),
        "7": ("bv*[height<=360]+ba/b", "video"),
        "8": ("bv*[height<=144]+ba/b", "video"),
        "9": ("ba/b", "mp3"),
        "a": ("ba[ext=m4a]/ba/b", "m4a"),
        "o": ("ba/b", "opus"),
    }
    while True:
        UI.clear()
        UI.title("SELECT FORMAT AND QUALITY")
        UI.panel(
            "VIDEO",
            ("[1] Best available", "[2] 4K UHD (2160p)", "[3] 2K QHD (1440p)",
             "[4] 1080p Full HD", "[5] 720p HD", "[6] 480p SD", "[7] 360p", "[8] 144p"),
            "AUDIO / OPTIONS",
            ("[9] MP3 320 kbps", "[A] M4A / AAC", "[O] Opus",
             "[L] List source formats", "[C] Custom yt-dlp format", "[B] Back"),
        )
        choice = ask("\nQuality choice: ").lower()
        if choice == "b":
            return 0
        if choice == "l":
            if require_tool("yt-dlp", "format discovery"):
                subprocess.run(["yt-dlp", "--no-playlist", "--list-formats", url])
            continue
        if choice == "c":
            custom = ask("Raw yt-dlp format string: ")
            if not custom:
                continue
            playlist_items = ask("Playlist items (blank = all): ") if playlist else ""
            return engine.media(url, custom, "video", playlist, playlist_items, clip_args)
        if choice not in presets:
            UI.message("[ALIF] Invalid quality selection.", "warning")
            continue

        fmt, mode = presets[choice]
        playlist_items = ask("Playlist items (blank = all): ") if playlist else ""
        return engine.media(url, fmt, mode, playlist, playlist_items, clip_args)


def check_dependencies(engine: Engine) -> None:
    UI.clear()
    UI.title("SYSTEM CHECK / DIAGNOSTICS")
    values = engine.dependencies(refresh=True)
    UI.status_line(values)
    for name, (installed, version) in values.items():
        if not installed:
            UI.message(f"[!] {name} is missing; install it from your distribution package manager.", "warning")


def show_boot(engine: Engine) -> None:
    UI.clear()
    UI.title("SYSTEM CHECK")
    UI.status_line(engine.dependencies(refresh=True))
    print()
    UI.message(f"  WELCOME TO ALIF CYBER ENGINE V{VERSION}", "success")
    print(f"  Download vault: {engine.config.data['main_dir']}")
    print(f"  Configuration : {engine.config.path}")
    if not shutil.which("yt-dlp"):
        UI.message("  yt-dlp is required for media downloads. Use Diagnose / Repair to install it.", "warning")


def diagnose(engine: Engine) -> None:
    check_dependencies(engine)
    print("\n  [U] Install verified ALIF / yt-dlp updates")
    print("  [W] Install missing core tools")
    print("  [N] Test HTTPS connection")
    print("  [F] Open ALIF config directory")
    print("  [H] Clear history")
    print("  [X] Return")
    choice = ask("Repair action: ").lower()
    if choice in ("u", "w"):
        if choice == "u":
            run_verified_updates()
            return
        if not shutil.which("apt-get"):
            UI.message("[X] apt-get is required for this repair action.", "error")
            return
        privilege = [] if os.geteuid() == 0 else ["sudo"]
        if privilege and not shutil.which("sudo"):
            UI.message("[X] sudo is required to install system packages.", "error")
            return
        if choice == "u":
            packages = ["yt-dlp"]
        else:
            dependencies = engine.dependencies(refresh=True)
            packages = [
                package
                for package, dependency in (
                    ("yt-dlp", "yt-dlp"),
                    ("aria2", "aria2"),
                    ("ffmpeg", "ffmpeg"),
                    ("quickjs", "quickjs"),
                )
                if not dependencies[dependency][0]
            ]
        if not packages:
            UI.message("[OK] All core tools are installed.", "success")
            return
        if ask(f"Use sudo apt to install/upgrade {', '.join(packages)}? [y/N]: ").lower() not in ("y", "yes"):
            UI.message("[!] Repair cancelled.", "warning")
            return
        if subprocess.run([*privilege, "apt-get", "update"]).returncode != 0:
            UI.message("[X] apt package index update failed.", "error")
            return
        if subprocess.run([*privilege, "apt-get", "install", "-y", *packages]).returncode != 0:
            UI.message("[X] Package installation failed.", "error")
            return
        UI.message("[OK] Package repair completed.", "success")
        if choice == "u":
            UI.message("  Restart ALIF or run `yt-dlp --version` to confirm the installed version.", "info")
    elif choice == "n":
        try:
            request = urllib.request.Request(
                "https://www.youtube.com/generate_204",
                headers={"User-Agent": f"ALIF-Diagnostics/{VERSION}"},
            )
            with urllib.request.urlopen(request, timeout=8) as response:
                UI.message(f"[OK] HTTPS reachable; response status {response.status}.", "success")
        except (OSError, urllib.error.URLError) as exc:
            UI.message(f"[X] HTTPS check failed: {exc}", "error")
    elif choice == "f":
        opener = shutil.which("xdg-open")
        if opener:
            subprocess.Popen([opener, str(engine.history.parent)], start_new_session=True)
        else:
            UI.message(f"Config directory: {engine.history.parent}", "info")
    elif choice == "h":
        if ask("Clear ALIF history only? Download files and queue are untouched. [y/N]: ").lower() in ("y", "yes"):
            engine.history.write_text("", encoding="utf-8")
            UI.message("[OK] History cleared.", "success")


def run_verified_updates() -> int:
    updater = app_root / "updater.py"
    if not updater.is_file() and app_root.name == "linux":
        updater = app_root.parent / "updater.py"
    if not updater.is_file():
        UI.message(f"[X] Verified updater is missing: {updater}", "error")
        return 1
    command = [
        sys.executable,
        str(updater),
        "--platform",
        "linux",
        "--app-version",
        VERSION,
        "--yt-dlp-dir",
        str(user_bin),
    ]
    installed_app = (app_root / "core").is_dir() and (app_root / "ui.py").is_file()
    if installed_app:
        command += ["--app-root", str(app_root)]
    else:
        command.append("--skip-app")
    try:
        result = subprocess.run(command, check=False)
    except KeyboardInterrupt:
        UI.message("[!] Update cancelled; continuing with the installed ALIF version.", "warning")
        return 130
    except OSError as exc:
        UI.message(f"[X] Could not start verified updater: {exc}", "error")
        return 1
    if result.returncode == 10:
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]])
    if result.returncode != 0:
        if result.returncode == 130:
            UI.message("[!] Update cancelled; continuing with the installed ALIF version.", "warning")
        else:
            UI.message(
                "[!] Verified automatic update failed; the installed app and downloader were kept.",
                "warning",
            )
    return result.returncode


def check_update() -> int:
    result = run_verified_updates()
    if result == 0:
        UI.message("[OK] Verified update check completed.", "success")
    return result


def maybe_auto_update(config: Config) -> None:
    if config.data["auto_update"]:
        result = run_verified_updates()
        if result == 130:
            UI.message("[i] Update check cancelled; continuing to the dashboard.", "info")


def save_setting(config: Config, key: str, value: object) -> bool:
    previous = config.data[key]
    config.data[key] = value
    try:
        config.save()
    except (ConfigError, OSError) as exc:
        config.data[key] = previous
        UI.message(f"[X] Could not save setting: {exc}", "error")
        return False
    return True


def require_tool(command: str, purpose: str) -> bool:
    if shutil.which(command):
        return True
    UI.message(f"[X] {command} is required for {purpose}. Use Diagnose / Repair to install it.", "error")
    return False


def settings(config: Config) -> None:
    UI.clear()
    UI.title("ADVANCED SETTINGS")
    values = [
        f"[1] Save directory ........... {config.data['main_dir']}",
        f"[2] aria2 threads ............ {config.data['threads']}",
        f"[3] aria2 splits ............. {config.data['splits']}",
        f"[4] yt-dlp fragments ......... {config.data['fragments']}",
        f"[5] Proxy .................... {config.data['proxy'] or 'none'}",
        f"[6] Cookies.txt .............. {config.data['cookies'] or 'none'}",
        f"[7] Browser cookies source ... {config.data['cookies_browser']}",
        f"[8] Browser impersonation .... {config.data['impersonate']}",
        f"[9] Rate limit ............... {config.data['rate'] or 'none'}",
        f"[A] Force IPv4 ............... {'ON' if config.data['force_ipv4'] else 'OFF'}",
        f"[B] Sleep between requests .. {config.data['sleep']} sec",
        f"[C] MP4 compatibility ....... {'ON' if config.data['compat'] else 'OFF'}",
        f"[D] Embed subtitles ......... {'ON' if config.data['subs'] else 'OFF'}",
        f"[E] Embed metadata .......... {'ON' if config.data['metadata'] else 'OFF'}",
        f"[F] Embed thumbnail ......... {'ON' if config.data['thumbnail'] else 'OFF'}",
        f"[G] Embed chapters .......... {'ON' if config.data['chapters'] else 'OFF'}",
        f"[H] SponsorBlock ............ {'ON' if config.data['sponsorblock'] else 'OFF'}",
        f"[I] Download archive ........ {'ON' if config.data['archive'] else 'OFF'}",
        f"[J] Open folder after done .. {'ON' if config.data['auto_open'] else 'OFF'}",
        f"[K] UI language ............. {config.data['language']}",
        f"[L] Auto-update on launch ... {'ON' if config.data['auto_update'] else 'OFF'}",
    ]
    for value in values:
        print("  " + value)
    print("\n  [R] Reset defaults    [X] Return")
    choice = ask("Select setting: ").lower()
    previous = dict(config.data)
    fields = {
        "1": ("main_dir", "New directory"),
        "2": ("threads", "aria2 threads"),
        "3": ("splits", "aria2 splits"),
        "4": ("fragments", "fragment count"),
        "5": ("proxy", "Proxy URL"),
        "6": ("cookies", "Cookies.txt path"),
        "7": ("cookies_browser", "Browser (chrome/chromium/firefox/edge/brave/opera/vivaldi)"),
        "8": ("impersonate", "Impersonate target"),
    }
    fields["9"] = ("rate", "Rate limit (e.g. 5M)")
    if choice in fields:
        key, prompt = fields[choice]
        value = ask(f"{prompt}: ")
        if choice in ("2", "3", "4"):
            try:
                value = int(value)
            except ValueError:
                print("[ALIF] Invalid number.")
                return
        if choice == "7":
            value = value.lower()
        if key in ("main_dir", "cookies") and value:
            value = str(Path(value).expanduser())
        config.data[key] = value
    toggles = {
        "a": "force_ipv4", "c": "compat", "d": "subs", "e": "metadata",
        "f": "thumbnail", "g": "chapters", "h": "sponsorblock",
        "i": "archive", "j": "auto_open", "l": "auto_update",
    }
    if choice in toggles:
        key = toggles[choice]
        config.data[key] = not config.data[key]
    if choice == "b":
        try:
            config.data["sleep"] = int(ask("Sleep seconds [0-60]: "))
        except ValueError:
            print("[ALIF] Invalid number.")
            return
    if choice == "k":
        config.data["language"] = "BN" if config.data["language"] == "EN" else "EN"
    if choice == "r":
        from core.configuration import DEFAULTS
        from copy import deepcopy

        config.data = deepcopy(DEFAULTS)
        config.data["main_dir"] = str(Path.home() / "Downloads" / "ALIF")
    if choice not in ("x", ""):
        try:
            config.save()
            UI.message("[OK] Setting saved.", "success")
        except (ConfigError, OSError) as exc:
            config.data = previous
            UI.message(f"[X] Invalid setting: {exc}", "error")


def main_menu(engine: Engine) -> int:
    config = engine.config
    while True:
        UI.clear()
        UI.title(
            "BANGLISH COMMAND DASHBOARD"
            if config.data["language"] == "BN"
            else "UNIVERSAL COMMAND DASHBOARD"
        )
        UI.status_line(engine.dependencies())
        left_menu = [
            "[1] Media Download (Video/Audio)",
            "[2] Playlist / Channel Download",
            "[3] Direct File (ISO/ZIP/Any)",
            "[4] Batch Download (URL List)",
            "[5] Inspect Available Formats",
            "[K] Clip Download (Time Range)",
            "[T] Torrent / Magnet Downloader",
            "[E] Extras (Subs/Thumb/Info/Live)",
        ]
        right_menu = [
            "[6] Change Vault Location",
            "[7] Diagnose / Repair Engine",
            "[8] View Download History",
            "[9] Open Download Vault",
            "[Q] Download Queue",
            "[D] System Diagnostics",
            "[S] Settings  [U] Update Now",
            "[L] Language  [C] Contact  [0] Exit",
        ]
        if config.data["language"] == "BN":
            left_menu = [
                "[1] Video/Audio Download",
                "[2] Playlist / Channel Download",
                "[3] Direct File Download",
                "[4] Batch Download",
                "[5] Format O Quality Dekhun",
                "[K] Clip Download (Somoy range)",
                "[T] Torrent / Magnet",
                "[E] Extras",
            ]
            right_menu = [
                "[6] Download Folder Change",
                "[7] System Diagnostic",
                "[8] History Dekhun",
                "[9] Folder Khulun",
                "[Q] Download Queue",
                "[D] System Diagnostics",
                "[S] Settings  [U] Update Now",
                "[L] Language  [C] Developer  [0] Exit",
            ]
        UI.panel("DOWNLOAD CENTER", left_menu, "SYSTEM / OPTIONS", right_menu)
        choice = ask("\n[ALIF] command: ").strip().upper()

        if choice == "0":
            return 0
        if choice in ("1", "2"):
            url = ask_url("Target URL (?words = search, V = clipboard): ")
            if url:
                quality_menu(engine, url, playlist=(choice == "2"))
        elif choice == "3":
            url = ask_url("Direct URL (V = clipboard): ")
            if url:
                filename = ask("Custom filename (blank = auto): ")
                engine.direct_file(url, filename)
        elif choice == "4":
            path = ask("Path to .txt batch file: ")
            mode = ask("Media [M] or Files [F]: ").upper()
            if mode in ("M", "F"):
                if mode != "M" or require_tool("yt-dlp", "media batch downloads"):
                    engine.batch(path, mode == "M")
        elif choice == "5":
            url = ask_url("Target URL (?words = search, V = clipboard): ")
            if url and require_tool("yt-dlp", "format discovery"):
                subprocess.run(["yt-dlp", "--no-playlist", "--list-formats", url])
        elif choice == "K":
            url = ask_url("Target URL (?words = search, V = clipboard): ")
            start = ask("Start time: ")
            end = ask("End time: ")
            if url and start and end:
                quality_menu(
                    engine,
                    url,
                    playlist=False,
                    clip_args=[
                        "--download-sections",
                        f"*{start}-{end}",
                        "--force-keyframes-at-cuts",
                    ],
                )
        elif choice == "6":
            path = ask("New save directory: ")
            if path:
                save_setting(config, "main_dir", str(Path(path).expanduser()))
        elif choice == "7":
            diagnose(engine)
        elif choice == "8":
            try:
                print(engine.history.read_text(encoding="utf-8")[-20000:])
            except OSError:
                print("[ALIF] No download history.")
        elif choice == "9":
            engine.open_folder(Path(config.data["main_dir"]).expanduser())
        elif choice == "T":
            source = ask("Magnet link, torrent URL or local path: ")
            if source:
                engine.torrent(source)
        elif choice == "E":
            print("  [1] Video info  [2] Subtitles  [3] Thumbnail  [4] Live stream")
            extra_choice = ask("Select: ")
            url = ask_url("Target URL (?words = search, V = clipboard): ")
            if url and extra_choice in ("1", "2", "3", "4") and require_tool("yt-dlp", "media extras"):
                target = engine.config.dir("Videos")
                if extra_choice == "1":
                    subprocess.run(["yt-dlp", "--no-warnings", "--print", "%(title)s", url])
                elif extra_choice == "2":
                    lang = ask("Subtitle languages (blank = en.*): ") or "en.*"
                    subprocess.run(["yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", lang, "--convert-subs", "srt", "-o", str(target / "Subtitles" / "%(title)s.%(ext)s"), url])
                elif extra_choice == "3":
                    subprocess.run(["yt-dlp", "--skip-download", "--write-thumbnail", "--convert-thumbnails", "jpg", "-o", str(target / "Thumbnails" / "%(title)s.%(ext)s"), url])
                else:
                    subprocess.run(["yt-dlp", "--live-from-start", "--wait-for-video", "30", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", str(target / "Live" / "%(title)s.%(ext)s"), url])
        elif choice == "S":
            settings(config)
        elif choice == "U":
            check_update()
            ask("Press ENTER to return to the dashboard...")
        elif choice == "Q":
            tasks = engine.tasks.list()
            if not tasks:
                print("[ALIF] Download queue is empty.")
            else:
                for task in tasks[-20:]:
                    print(f"{task['status']:<10} {task['kind']:<8} {task['source']} -> {task['destination']}")
        elif choice == "D":
            UI.title("SYSTEM DIAGNOSTICS")
            print(json.dumps(diagnostic_report(VERSION), indent=2))
        elif choice == "C":
            print("Telegram: @Mubtasim_Fuad_Alif")
            print("Facebook: https://web.facebook.com/mubtasim.fuad.alif.2027")
        elif choice == "L":
            language = "BN" if config.data["language"] == "EN" else "EN"
            save_setting(config, "language", language)
        else:
            print("[ALIF] Invalid command.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"ALIF CYBER ENGINE v{VERSION}")
    parser.add_argument("--download", metavar="URL", help="Download a media URL")
    parser.add_argument("--file", metavar="URL", help="Download a direct file URL")
    parser.add_argument("--torrent", metavar="SOURCE", help="Download a magnet link or torrent")
    parser.add_argument("--batch", metavar="PATH", help="Process a media or direct-file URL list")
    parser.add_argument("--batch-mode", choices=("media", "files"), default="media")
    parser.add_argument("--quality", default="1", help="Preset: 1-9, a=M4A, o=Opus")
    parser.add_argument("--playlist", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--check-update", action="store_true")
    parser.add_argument("--config", action="store_true", help="Print configuration path")
    parser.add_argument("--diagnostics", action="store_true", help="Print safe diagnostic information")
    parser.add_argument("--queue", action="store_true", help="Show persisted download queue")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = Config()
    except (ConfigError, OSError) as exc:
        UI.message(f"[ALIF] Configuration error: {exc}", "error")
        return 2
    for warning in config.warnings:
        UI.message(f"[ALIF] Warning: {warning}", "warning")
    engine = Engine(config)

    if not any((args.config, args.diagnostics, args.diagnose, args.check_update)):
        maybe_auto_update(config)

    if args.config:
        print(config.path)
        return 0
    if args.diagnostics:
        print(json.dumps(diagnostic_report(VERSION), indent=2))
        return 0
    if args.queue:
        tasks = engine.tasks.list()
        if not tasks:
            print("[ALIF] Download queue is empty.")
            return 0
        for task in tasks[-50:]:
            print(json.dumps(task, ensure_ascii=False))
        return 0
    if args.check_update:
        return check_update()
    if args.diagnose:
        check_dependencies(engine)
        return 0
    if args.download:
        fmt_map = {
            "1": ("bv*+ba/b", "video"),
            "2": ("bv*[height<=2160]+ba/b", "video"),
            "3": ("bv*[height<=1440]+ba/b", "video"),
            "4": ("bv*[height<=1080]+ba/b", "video"),
            "5": ("bv*[height<=720]+ba/b", "video"),
            "6": ("bv*[height<=480]+ba/b", "video"),
            "7": ("bv*[height<=360]+ba/b", "video"),
            "8": ("bv*[height<=144]+ba/b", "video"),
            "9": ("ba/b", "mp3"),
            "a": ("ba[ext=m4a]/ba/b", "m4a"),
            "o": ("ba/b", "opus"),
        }
        fmt, mode = fmt_map.get(args.quality.lower(), fmt_map["1"])
        return engine.media(args.download, fmt, mode, args.playlist)
    if args.file:
        return engine.direct_file(args.file)
    if args.torrent:
        return engine.torrent(args.torrent)
    if args.batch:
        return engine.batch(args.batch, args.batch_mode == "media")
    show_boot(engine)
    ask("Press ENTER to open the dashboard...")
    return main_menu(engine)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n[ALIF] Interrupted.")
        raise SystemExit(130)
    except EOFError:
        print("\n[ALIF] Input closed; exiting.")
        raise SystemExit(0)
