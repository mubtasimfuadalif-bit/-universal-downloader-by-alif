# ALIF CYBER ENGINE

Universal downloads for **Windows, Linux Mint/Ubuntu, and Android Termux**. Uses yt-dlp, aria2, FFmpeg, and required QuickJS.

## Install

Run the one-line command for your platform. Internet access is required; normal package-manager or administrator approval may be requested.

| Platform | Command |
|---|---|
| Linux Mint / Ubuntu / Debian | `curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.5/install.py" -o /tmp/alif-installer.py && python3 /tmp/alif-installer.py` |
| Windows PowerShell | `$ErrorActionPreference='Stop'; $p="$HOME\ALIF_CYBER.bat"; Invoke-WebRequest "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.5/ALIF.bat" -OutFile $p; & $p` |
| Android Termux | `pkg install -y python && curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.5/install.py" -o "$TMPDIR/alif-installer.py" && python "$TMPDIR/alif-installer.py"` |

Installers set up QuickJS and the current yt-dlp automatically. Linux uses `apt` for system tools and installs the official, SHA-256-verified yt-dlp binary for your user. Termux uses signed `pkg` repositories; Windows installs verified yt-dlp and QuickJS-NG binaries for your user.

## Use

- **Linux:** launch ALIF from the application menu or run `alif`.
- **Termux:** run `alif`.
- **Windows:** launch `%USERPROFILE%\ALIF_CYBER.bat`.

Use the interactive menus to download media, playlists, files, batches, and torrents; inspect formats; or manage settings and diagnostics. Linux also supports `alif --help`.

## Notes

- QuickJS is required for JavaScript challenges handled by supported yt-dlp extractors; it is not used for every download.
- Downloads and formats depend on site support. Follow applicable site rules; ALIF does not bypass DRM, access controls, or CAPTCHAs.
- ALIF checks for stable app and yt-dlp updates on launch. It verifies release-archive and binary SHA-256 digests, then tests yt-dlp before replacing the current copy. Termux refreshes its signed package repository at most once per day. Settings and downloaded files are preserved. Automatic updates can be switched off in Settings.
- Update downloads are streamed and verified before installation. If an automatic update is interrupted with Ctrl+C, ALIF discards the incomplete download and continues with the installed version.
- Existing v31.3/v31.4 Linux, Windows, and Termux installs need to rerun this installer once to receive the cancellation-safe updater; subsequent app and yt-dlp updates are automatic.
- If installation fails, check internet access and package-manager permissions, then rerun the installer.

See [CHANGELOG.md](CHANGELOG.md) for release history.
