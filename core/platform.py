from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PlatformInfo:
    kind: str
    distro: str
    desktop: str
    architecture: str

    @classmethod
    def detect(cls) -> "PlatformInfo":
        if "TERMUX_VERSION" in os.environ or "/com.termux/" in str(Path.home()):
            kind, distro = "termux", "termux"
        elif os.name == "nt" or platform.system() == "Windows":
            kind, distro = "windows", "windows"
        elif platform.system() == "Linux":
            kind = "linux"
            os_release = Path("/etc/os-release")
            release = os_release.read_text(encoding="utf-8").lower() if os_release.is_file() else ""
            if "linux mint" in release:
                distro = "linux-mint"
            elif "ubuntu" in release:
                distro = "ubuntu"
            elif "debian" in release:
                distro = "debian"
            else:
                distro = "linux"
        else:
            kind, distro = platform.system().lower(), platform.system().lower()

        desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
        if "cinnamon" in desktop.lower():
            desktop = "Cinnamon"
        elif not desktop:
            desktop = "Unknown"

        return cls(kind, distro, desktop, platform.machine() or "unknown")
