# ALIF CYBER ENGINE

Universal downloads for **Windows, Linux Mint/Ubuntu, and Android Termux**. Powered by yt-dlp, aria2, FFmpeg, and required QuickJS.

## Install

Run the one-line command for your platform. Internet access is required; normal package-manager or administrator approval may be requested.

| Platform | Command |
|---|---|
| Linux Mint / Ubuntu / Debian | `curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.3/install.py" -o /tmp/alif-installer.py && python3 /tmp/alif-installer.py` |
| Windows PowerShell | `$ErrorActionPreference='Stop'; $p="$HOME\ALIF_CYBER.bat"; Invoke-WebRequest "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.3/ALIF.bat" -OutFile $p; & $p` |
| Android Termux | `pkg install -y python && curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.3/install.py" -o "$TMPDIR/alif-installer.py" && python "$TMPDIR/alif-installer.py"` |

Installers set up and verify QuickJS automatically. Linux uses `apt`, Termux uses `pkg`, and Windows installs QuickJS-NG for the current user.

## Use

- **Linux:** launch ALIF from the application menu or run `alif`.
- **Termux:** run `alif`.
- **Windows:** launch `%USERPROFILE%\ALIF_CYBER.bat`.

Use the interactive menus to download media, playlists, files, batches, and torrents; inspect formats; or manage settings and diagnostics. Linux also supports `alif --help`.

## Notes

- QuickJS is required for JavaScript challenges handled by supported yt-dlp extractors; it is not used for every download.
- Downloads and formats depend on site support. Follow applicable site rules; ALIF does not bypass DRM, access controls, or CAPTCHAs.
- Re-run the installer to update. Settings and download history are preserved.
- If installation fails, check internet access and package-manager permissions, then rerun the installer.

See [CHANGELOG.md](CHANGELOG.md) for release history.
