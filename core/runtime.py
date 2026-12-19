from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class DependencyStatus:
    name: str
    command: str
    installed: bool
    version: str


class RuntimeProbe:
    def dependencies(self) -> dict[str, DependencyStatus]:
        commands = (
            ("yt-dlp", "yt-dlp"),
            ("aria2", "aria2c"),
            ("ffmpeg", "ffmpeg"),
            ("quickjs", "qjs"),
            ("python", "python3"),
        )
        result: dict[str, DependencyStatus] = {}
        for name, command in commands:
            path = shutil.which(command)
            version = "missing"
            if path:
                try:
                    process = subprocess.run(
                        [command, "--version"],
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=False,
                    )
                    output = (process.stdout or process.stderr).strip()
                    version = output.splitlines()[0] if output else "ready"
                except (OSError, subprocess.TimeoutExpired):
                    version = "ready"
            result[name] = DependencyStatus(name, command, path is not None, version)
        return result
