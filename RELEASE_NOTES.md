# Universal Downloader by Alif v31.2

## Dashboard, update, and one-line installer fixes

- Dependency status lines now show concise version values and wrap to terminal width; missing QuickJS is clearly optional.
- Dashboard version labels are tied to the application version.
- The **Update Check** action now says it checks the ALIF application only, explains the separate tool-update path, and waits for acknowledgement.
- Missing `yt-dlp` no longer causes format discovery, extras, or media batch actions to raise an unhandled process error.
- Linux and Termux installers install missing core tools without a second package confirmation and fail clearly if installation does not succeed.
- Windows installer now checks `winget` results and shortcut creation rather than displaying a false success message.
- Added installation and UI regression tests and one-line PowerShell, Mint/Ubuntu, and Termux install commands.

## Verification

- Standard-library test suite, source compilation, shell syntax, Linux CLI and install smoke checks, archive integrity and SHA-256 verification.
- Windows, Android/Termux, real downloads, and Cinnamon visual integration still require native device verification.
- The one-line setup may request the device's ordinary package-manager administrator authorization; this cannot be safely suppressed.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.2.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.2.zip.sha256`

## v31.1 Linux Mint dashboard and recovery redesign

- Recreated the Windows-style cyber terminal dashboard, boot status, two-column menu, quality menu, and advanced settings for Linux.
- Implemented explicit, bounded retry handling for transient network problems.
- Runs YouTube client fallbacks only when yt-dlp reports a relevant client compatibility issue on a YouTube URL.
- Uses QuickJS only when yt-dlp reports a JavaScript challenge and `qjs` is available.
- Offers a one-download browser-cookie prompt for authenticated media you are authorized to access; it does not close the browser or store cookies in config.
- Stops on CAPTCHA, access denial, rate limiting, unsupported URLs, and unavailable/private media, with clear next steps. It does not automate or bypass these restrictions.
- Adds network/repair diagnostics, clipboard input, YouTube search shorthand, queue display, and sensitive query redaction in history.
- Adds tests for recovery policy, menu layout, installer cleanup, IPv6 redaction, and retry independence.

## Compatibility and limitations

- Windows and Termux implementations remain intact; version markers are updated to 31.1.
- 29 standard-library tests cover core configuration, queue, safety, recovery, installer cleanup, and dashboard handling.
- Windows, Android/Termux, real downloads, and Cinnamon graphical launcher behavior require native/manual verification; they were not run in this environment.
- No Deno dependency exists. QuickJS remains optional through yt-dlp's documented interface.

## Release asset

- Historical v31.1 assets remain available in the v31.1 GitHub release.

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
