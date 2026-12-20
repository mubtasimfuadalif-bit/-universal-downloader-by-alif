# ALIF CYBER ENGINE

Universal downloads for **Windows, Linux Mint/Ubuntu, and Android Termux**. Uses yt-dlp, aria2, FFmpeg, and required QuickJS.

## Install

Run the one-line command for your platform. Internet access is required; normal package-manager or administrator approval may be requested.

| Platform | Command |
|---|---|
| Linux Mint / Ubuntu / Debian | `curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.7/install.py" -o /tmp/alif-installer.py && python3 /tmp/alif-installer.py` |
| Windows PowerShell | `$ErrorActionPreference='Stop'; $p="$HOME\ALIF_CYBER.bat"; Invoke-WebRequest "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.7/ALIF.bat" -OutFile $p; & $p` |
| Android Termux | `pkg install -y python && curl -fsSL "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/refs/tags/v31.7/install.py" -o "$TMPDIR/alif-installer.py" && python "$TMPDIR/alif-installer.py"` |

Installers set up QuickJS and the current yt-dlp automatically. Linux uses `apt` for system tools and installs the official, SHA-256-verified yt-dlp binary for your user. Termux uses signed `pkg` repositories; Windows installs verified yt-dlp and QuickJS-NG binaries for your user.

## Use

- **Linux:** launch ALIF from the application menu or run `alif`.
- **Termux:** run `alif`.
- **Windows:** launch `%USERPROFILE%\ALIF_CYBER.bat`.

Use the interactive menus to download media, playlists, files, batches, and torrents; inspect formats; or manage settings and diagnostics. Linux also supports `alif --help`.

## Notes

- QuickJS is required for JavaScript challenges handled by supported yt-dlp extractors; it is not used for every download.
- Downloads and formats depend on site support. Follow applicable site rules; ALIF does not bypass DRM, access controls, or CAPTCHAs.
- ALIF checks the repository's versioned `main` branch and latest published release first, then checks yt-dlp independently on launch. A failure in one component does not skip checks for the others. Repository updates are fetched from a fixed commit and every updated Git file is verified against the Git tree; release archives and yt-dlp binaries use SHA-256 verification. Termux refreshes its signed package repository at most once per day. Settings and downloads are preserved. Automatic app/tool updates can be switched off in Settings.
- Automatic checks cover ALIF and yt-dlp. System packages such as aria2, FFmpeg, and QuickJS remain managed by the platform package manager; ALIF does not run privileged system upgrades in the background.
- Repository updates apply after changes are merged to `main` with a higher `version.txt`; unmerged pull requests are never installed. Existing v31.6 and earlier installations need the v31.7 release once to receive the repository-aware updater. After that, merged version bumps are discovered on launch without requiring a new installer.
- Update downloads are streamed and verified before installation. If an automatic update is interrupted with Ctrl+C, ALIF discards the incomplete download and continues with the installed version.
- Linux direct-file downloads use aria2 multi-connection resume/retry, retry with a URL-derived filename when needed, then fall back to resumable curl; media and fragments receive up to 10 retries.
- Linux installation adds `~/.local/bin` to common login/interactive Bash and Zsh startup files, including existing `.bash_profile`/`.zprofile`. Open a new terminal to use `alif`; in the current terminal run `export PATH="$HOME/.local/bin:$PATH"` or `~/.local/bin/alif`.
- Existing installations should run the v31.7 installer once; subsequent merged version bumps, published app releases, and yt-dlp updates are checked automatically.
- If installation fails, check internet access and package-manager permissions, then rerun the installer.

See [CHANGELOG.md](CHANGELOG.md) for release history.
