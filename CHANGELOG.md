# Changelog

## v31.7

- Check the versioned GitHub `main` branch and latest release before yt-dlp; validate repository archive files against the exact Git tree at the resolved commit.
- Check application and downloader updates independently so an error in one component no longer prevents checking the other.
- Automatically apply merged version bumps from `main`; existing v31.6 and earlier installations require the published v31.7 release once to receive the repository-aware updater.
- Added regression coverage for partial update failures and changed the project, installers, launchers, CI archive, and install commands to v31.7.

## v31.6

- Fixed Linux terminal command setup by adding `~/.local/bin` to login and interactive Bash/Zsh startup files; made PATH edits idempotent and removable by uninstall.
- Linux installers now explain that a new terminal is needed for startup-file PATH changes and show working commands for the current terminal.
- Matched Windows media/fragment retry counts at 10 and restored the Windows direct-file fallback sequence: resumable aria2, URL-derived filename retry, then resumable curl.
- Linux curl fallback now preserves configured proxy/rate limits, emits consistent success/history/task state, and continues to treat HTTP failures as failed downloads.
- Added tests proving the installed `alif` wrapper works outside the project directory and for shell PATH setup/uninstall plus download fallback behavior.

## v31.5

- Streamed verified update assets in chunks, retry temporary network failures with a bounded policy, and discard incomplete temporary files.
- Handle Ctrl+C during update downloads without a Python traceback; Linux, Windows, and Termux launchers continue with installed versions after automatic update cancellation.
- Fixed Windows launch/update handling so only a successful app replacement exits for restart; cancellation no longer looks like a successful update.
- Existing v31.4 Linux/Windows/Termux installations should rerun the v31.5 installer once to receive the cancellation-safe updater.

## v31.4

- Fixed Linux direct-file downloads falsely treating HTTP error responses as successful transfers.
- Replaced stale distro yt-dlp installs with official, SHA-256-verified Linux/Windows release binaries; Termux updates yt-dlp through signed packages.
- Added verified automatic ALIF updates on launch across Linux, Windows, and Termux, with staged file replacement and rollback on failure.
- Fixed Linux custom playlist formats losing playlist selections, stopped recursive quality-menu failures, and use real QuickJS startup status before JS recovery.
- Added regression tests for download HTTP failures, update verification/rollback, app-file preservation, architecture assets, and playlist format routing.

## v31.3

- Made QuickJS a required, persistent runtime on Windows, Linux, and Termux; installers validate that `qjs` starts before reporting completion.
- Linux and Termux setup now installs QuickJS with other core dependencies; Windows verifies the official QuickJS-NG release asset SHA-256 before installing it.
- Changed the Linux dependency dashboard and diagnostics to identify QuickJS as required rather than optional.
- Replaced the README with a compact three-platform install guide and clear QuickJS, security, troubleshooting, and platform notes.

## v31.2

- Fixed terminal dependency status overflow by rendering concise versions and wrapping to the terminal width.
- Marked missing QuickJS as optional and made the dashboard version label use the application version.
- Clarified that Update Check checks ALIF itself, not yt-dlp or system tools; added a return prompt after the result.
- Prevented missing yt-dlp tools from crashing format discovery, extras, and media batch actions.
- Made Linux and Termux dependency installation automatic and explicit about failures; Windows setup now stops instead of reporting success when winget installation or shortcut creation fails.
- Improved settings-save error handling and added focused dashboard/installer regression tests.
- Documented one-line platform-specific installation commands.

## v31.1

- Rebuilt the Linux terminal dashboard to match the Windows cyber-engine layout and status boot.
- Expanded Linux settings to cover network, media, archive, and behavior controls.
- Added yt-dlp failure classification and bounded exponential retry for transient network failures.
- Restricted YouTube client fallback to explicit extractor compatibility failures on YouTube URLs.
- Restricted QuickJS fallback to reported JavaScript challenge failures.
- Added explicit, one-download consent before reading the selected browser's own cookies; the browser is never force-closed.
- Added clear stop guidance for CAPTCHA, access-denied, rate-limited, unavailable, and unsupported media.
- Added diagnostic repair actions and safe URL/query redaction for history and task listings.
- Added clipboard paste and `?search terms` input shortcuts.
- Added focused recovery and terminal layout tests.

## v31.0

- Added a shared Python core for configuration, runtime detection, URL/path validation, task history, update checks, and diagnostics.
- Added persistent download queue and task state.
- Added strict configuration validation and atomic JSON writes.
- Added safe URL and output filename validation.
- Added structured Linux diagnostics and queue CLI commands.
- Added GitHub release API update checks.
- Fixed Linux standalone installation to install shared core modules with the application.
- Added unit tests and GitHub Actions CI.
- Updated Windows and Termux version identifiers to v31.0.
- Preserved existing Windows and Termux download implementations.

## v30.0

- Added Linux Mint/Cinnamon-native application support.
- Added Linux terminal command `alif`.
- Added Linux XDG desktop launcher and icon integration.
- Added Linux idempotent installer and safe uninstaller.
- Added JSON configuration and Linux download/history paths.
- Added Linux dependency diagnostics and update checking.
- Added QuickJS runtime detection for `yt-dlp` JavaScript challenge handling.
- Preserved existing Windows `ALIF.bat` and Termux `ALIF.sh` implementations.
- Updated project version to `30.0`.
