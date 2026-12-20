# ALIF CYBER ENGINE — Universal Downloader

**Release: v31.1**

ALIF CYBER ENGINE is a cross-platform terminal downloader for Windows, Android/Termux, and Linux desktops. It uses `yt-dlp` for media and playlists, `aria2c` for direct files and torrents, and FFmpeg for conversion and merging.

## Features

- YouTube, Facebook, Instagram, TikTok, X, Reddit, Vimeo, SoundCloud, and supported `yt-dlp` sites
- Video quality presets from 144p through 4K
- MP3 320 kbps, M4A, and Opus output
- Playlists and selected playlist items
- Direct-file and resumable downloads
- Magnet links and torrent files
- Batch URL lists
- Time-range clips
- Subtitle, thumbnail, metadata, chapter, and live-stream tools
- Proxies, cookies, browser impersonation, rate limiting, IPv4 forcing, and SponsorBlock
- English/Banglish interface on existing Windows and Termux builds
- Linux Mint/Cinnamon native application menu and desktop launchers
- Persistent download queue and task history
- Validated configuration with atomic JSON writes
- Safe URL and output filename validation
- JSON diagnostic report
- GitHub API release update checks
- Standard-library unit tests and GitHub Actions CI
- Windows-style Linux dashboard, dependency boot status, and advanced settings
- Failure-aware bounded recovery with explicit browser-cookie consent
- Safe stop guidance for CAPTCHA, access-denied, rate-limited, and unavailable content

## Linux Mint / Ubuntu Installation

Requirements:

- Linux with Python 3
- Desktop environment with an XDG application launcher
- Internet access

The simplest installation is the same style as the Windows installer:

```bash
curl -sL "https://tinyurl.com/dawnloader-by-alif" -o inst.py
python3 inst.py
```

For a local source checkout, run:

```bash
python3 install/install_linux.py
```

The installer:

- detects Linux Mint and compatible Debian-based distributions
- checks `yt-dlp`, `aria2c`, and `ffmpeg`
- offers to install missing packages with `apt`
- creates `~/.local/share/alif/alif.py`
- creates `~/.local/bin/alif`
- creates `~/.local/share/applications/alif-cyber.desktop`
- creates a desktop launcher when `~/Desktop` exists
- does not overwrite `~/.config/alif/config.json`
- does not require root for normal application use

Install QuickJS-NG separately where the distribution provides it:

```bash
sudo apt install quickjs
```

Package names vary by distribution. QuickJS is optional: media downloads continue without it.

Open a new terminal and run:

```bash
alif
```

Or select **ALIF CYBER Engine** from the Cinnamon application menu.

### Linux command-line examples

```bash
alif --download "https://youtu.be/example" --quality 4
alif --download "https://youtu.be/playlist" --playlist --quality 1
alif --file "https://example.com/file.iso"
alif --torrent "magnet:?xt=urn:btih:..."
alif --batch ~/links.txt --batch-mode media
alif --diagnose
alif --check-update
alif --config
alif --diagnostics
alif --queue
alif --version
```

Quality values are `1` through `8` for 144p–4K/Best, `9` for MP3, `a` for M4A, and `o` for Opus.

### Linux paths

- Application: `~/.local/share/alif/alif.py`
- Shared core: `~/.local/share/alif/core/`
- Terminal command: `~/.local/bin/alif`
- Launcher: `~/.local/share/applications/alif-cyber.desktop`
- Configuration: `~/.config/alif/config.json`
- History: `~/.config/alif/history.log`
- Downloads: `~/Downloads/ALIF/` by default

The save directory can be changed in the application settings.

## Windows Installation

Run in PowerShell:

```powershell
curl.exe -sL "https://tinyurl.com/dawnloader-by-alif" -o inst.py
python inst.py
```

The existing `ALIF.bat` remains the Windows implementation. It creates a desktop shortcut and installs `yt-dlp`, `aria2`, and FFmpeg.

## Termux Installation

Run in Termux:

```bash
pkg install python -y
curl -sL "https://tinyurl.com/dawnloader-by-alif" -o inst.py
python inst.py
```

Start with:

```bash
alif
```

## Update Management

```bash
alif --check-update
```

The Linux application checks the official GitHub `version.txt` and reports the official release page. It never executes downloaded installer code automatically.

Existing Windows and Termux auto-updaters retain their established behavior.

## Uninstall Linux

From the extracted project directory:

```bash
python3 install/uninstall_linux.py
```

The uninstaller:

- removes ALIF-owned application files
- removes the terminal command
- removes application-menu and desktop launchers
- removes configuration only if explicitly requested
- never deletes the download directory or unrelated user files

## Dependencies

| Dependency | Purpose | Linux package example |
|---|---|---|
| Python 3 | Linux application and installer | `python3` |
| yt-dlp | Media extraction and playlists | `yt-dlp` |
| aria2c | Direct files and torrents | `aria2` |
| ffmpeg | Audio conversion and merging | `ffmpeg` |
| QuickJS-NG (`qjs`) | Optional `yt-dlp` JavaScript challenge runtime | Distribution package named `quickjs` or `quickjs-ng` |
| curl | Network and final direct-file fallback | `curl` |

## QuickJS Migration

No Deno dependency existed in the supplied baseline repository. Deno-specific responsibilities were therefore not present to migrate.

The existing Windows and Termux implementations already send QuickJS as the `yt-dlp` JavaScript runtime:

```text
--no-js-runtimes --js-runtimes quickjs --remote-components ejs:github
```

The Linux implementation detects `qjs` and enables the same `yt-dlp` arguments. QuickJS does not expose Deno APIs automatically; this project does not add a fake compatibility layer.

## Troubleshooting

### `yt-dlp: missing`

Install it with:

```bash
sudo apt update
sudo apt install yt-dlp
```

### `aria2c: missing`

```bash
sudo apt install aria2
```

### Application menu launcher does not appear

Log out and back in, or run:

```bash
update-desktop-database ~/.local/share/applications
```

### `alif` is not found

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Add `~/.local/bin` to `PATH` in `~/.profile` if it is not already present.

### Desktop shortcut is not trusted

Cinnamon may ask for confirmation the first time a launcher is run. Allow executing it, or start the application from the application menu.

## Compatibility

The Windows `.bat` and Termux `.sh` implementations remain in the repository. v31.1 preserves their existing behavior and updates their version identifier. The Linux redesign has automated CLI/core coverage, but Mint/Cinnamon desktop behavior still requires manual verification on that desktop.

Windows and Termux require manual verification in their native environments. Do not treat generic Linux CI as a substitute for Linux Mint/Cinnamon desktop verification.
