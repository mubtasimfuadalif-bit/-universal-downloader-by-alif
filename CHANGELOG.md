# Changelog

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
