# Universal Downloader by Alif v31.0

## Added

- Native Linux terminal application and command-line interface
- Linux Mint/Cinnamon `.desktop` launcher
- Desktop launcher creation
- `~/.local/bin/alif` terminal command
- XDG configuration under `~/.config/alif`
- Idempotent user-level Linux installer
- Safe Linux uninstaller
- Linux dependency detection and guided apt recovery
- Linux update check using the official repository
- JSON configuration preserving existing settings across reinstalls
- QuickJS detection and pass-through to `yt-dlp`
- Shared Python core modules
- Persistent queue/task history
- Validated and atomic JSON configuration
- URL and output path validation
- JSON diagnostics and queue CLI
- GitHub API release update checks
- Unit tests and GitHub Actions CI

## Changed

- Project version updated from `30.0` to `31.0`
- README expanded for Linux Mint, Windows, and Termux
- Existing Windows and Termux scripts retain their original implementations

## QuickJS/Deno Audit

- No Deno dependency or Deno-specific source operation exists in the extracted baseline.
- QuickJS is used as an optional `yt-dlp` JavaScript runtime in the Windows and Termux implementations.
- Linux uses the same runtime argument set only when `qjs` is available.
- No Deno API compatibility layer was added.

## Compatibility

- Windows: existing implementation preserved; native execution requires Windows verification.
- Termux: existing implementation preserved; native execution requires Termux verification.
- Linux Mint: implemented and testable in a Linux desktop environment.

## Known Limitations

- Real downloads were not executed in this Linux environment because `yt-dlp`, `aria2c`, and FFmpeg are not installed.
- Cinnamon rendering, panel pinning, desktop launch trust, Windows execution, and Termux execution require manual verification on their native platforms.
- QuickJS is optional and is used only through supported `yt-dlp` runtime arguments.
- Deno was not present in the baseline and no Deno compatibility layer was invented.
- The repository has no license file.

## Release Artifact

- ZIP: `dist/Universal-Downloader-by-Alif-v31.0.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.0.zip.sha256`

## Public Installer

- Gist: `https://gist.github.com/mubtasimfuadalif-bit/7a163d89fdb4c58f73a1d4ffd4155fc4`
- One-line Linux command: `curl -sL "https://tinyurl.com/dawnloader-by-alif" -o inst.py && python3 inst.py`
- The Gist installer now detects Windows, Termux, Linux Mint, Debian, Ubuntu, and other Linux separately.
