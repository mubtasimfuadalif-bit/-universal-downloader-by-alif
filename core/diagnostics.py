from __future__ import annotations

import platform
import sys
from .platform import PlatformInfo
from .runtime import RuntimeProbe


def diagnostic_report(version: str) -> dict[str, object]:
    platform_info = PlatformInfo.detect()
    return {
        "application": "Universal Downloader by Alif",
        "version": version,
        "platform": platform_info.kind,
        "distro": platform_info.distro,
        "desktop": platform_info.desktop,
        "architecture": platform_info.architecture,
        "python": sys.version.split()[0],
        "os": platform.platform(),
        "dependencies": {
            name: {
                "installed": status.installed,
                "command": status.command,
                "version": status.version,
            }
            for name, status in RuntimeProbe().dependencies().items()
        },
    }
