from __future__ import annotations

import os
import re
import shutil
import sys
from collections.abc import Sequence


_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class TerminalUI:
    def __init__(self, version: str = "unknown") -> None:
        self.version = version
        self.enabled = (
            sys.stdout.isatty()
            and os.environ.get("NO_COLOR") is None
            and os.environ.get("TERM", "") not in ("", "dumb")
        )
        self.width = min(max(shutil.get_terminal_size((100, 30)).columns, 72), 140)
        self.cyan = "\033[96m" if self.enabled else ""
        self.blue = "\033[94m" if self.enabled else ""
        self.green = "\033[92m" if self.enabled else ""
        self.yellow = "\033[93m" if self.enabled else ""
        self.red = "\033[91m" if self.enabled else ""
        self.white = "\033[97m" if self.enabled else ""
        self.dim = "\033[90m" if self.enabled else ""
        self.reset = "\033[0m" if self.enabled else ""

    def clear(self) -> None:
        if self.enabled:
            print("\033[2J\033[H", end="")
        else:
            print()

    def title(self, subtitle: str = "UNIVERSAL DOWNLOADER") -> None:
        line = "=" * self.width
        print(f"{self.cyan}{line}{self.reset}")
        print(f"{self.cyan}  ALIF CYBER ENGINE{self.reset} {self.dim}//{self.reset} {self.white}V{self.version}{self.reset}")
        print(f"{self.dim}  {subtitle}{self.reset}")
        print(f"{self.cyan}{line}{self.reset}")

    @staticmethod
    def _visible_width(value: str) -> int:
        return len(_ANSI.sub("", value))

    def _fit(self, value: str, width: int) -> str:
        visible = self._visible_width(value)
        if visible > width:
            plain = _ANSI.sub("", value)
            return plain[: max(width - 1, 0)] + "~"
        return value + (" " * (width - visible))

    def panel(self, left_title: str, left: Sequence[str], right_title: str, right: Sequence[str]) -> None:
        content_width = self.width - 5
        left_width = content_width // 2
        right_width = content_width - left_width
        print(f"{self.cyan}+{'-' * (left_width + 1)}+{'-' * (right_width + 1)}+{self.reset}")
        print(
            f"{self.cyan}| {self.white}{self._fit(left_title, left_width)}"
            f"{self.cyan}| {self.white}{self._fit(right_title, right_width)}{self.cyan}|{self.reset}"
        )
        print(f"{self.cyan}+{'-' * (left_width + 1)}+{'-' * (right_width + 1)}+{self.reset}")
        rows = max(len(left), len(right))
        for index in range(rows):
            lvalue = left[index] if index < len(left) else ""
            rvalue = right[index] if index < len(right) else ""
            print(
                f"{self.cyan}| {self._fit(lvalue, left_width)}"
                f"{self.cyan}| {self._fit(rvalue, right_width)}{self.cyan}|{self.reset}"
            )
        print(f"{self.cyan}+{'-' * (left_width + 1)}+{'-' * (right_width + 1)}+{self.reset}")

    def status_line(self, values: dict[str, tuple[bool, str]]) -> None:
        segments: list[str] = []
        for name, (available, version) in values.items():
            if available:
                match = re.search(r"\d+(?:\.\d+)+(?:[-+][\w.-]+)?", version)
                state = match.group(0) if match else "ready"
                color = self.green
            elif name == "quickjs":
                state = "optional"
                color = self.dim
            else:
                state = "MISSING"
                color = self.red
            segments.append(f"{color}{name}: {state}{self.reset}")

        line = "  "
        for segment in segments:
            separator = " | " if line.strip() else ""
            if self._visible_width(line + separator + segment) > self.width:
                print(line.rstrip())
                line = "  " + segment
            else:
                line += separator + segment
        if line.strip():
            print(line.rstrip())

    def message(self, text: str, kind: str = "info") -> None:
        color = {
            "success": self.green,
            "warning": self.yellow,
            "error": self.red,
            "info": self.cyan,
        }.get(kind, "")
        print(f"{color}{text}{self.reset}")
