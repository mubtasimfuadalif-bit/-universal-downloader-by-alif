# Dependency and Feature Map

## Before v30.0

| Dependency | Windows | Termux | Purpose |
|---|---|---|---|
| yt-dlp | Required | Required | Media extraction, playlists, formats, audio conversion, subtitles, thumbnails |
| aria2c | Required for files/torrents | Required for files/torrents | Multi-thread direct downloads and BitTorrent |
| FFmpeg | Optional/required for conversions | Optional/required for conversions | Merge, MP3/M4A, subtitle, thumbnail, and live-stream processing |
| QuickJS-NG (`qjs`) | Optional | Optional | `yt-dlp` JavaScript challenge runtime |
| Python 3 | Installer | Installer | Installer and package detection |
| curl/curl.exe | Installer and fallback | Installer and fallback | Downloads scripts and direct files |
| winget | Windows dependency installer | Not used | Installs Windows dependencies |
| pkg/apt under Termux | Not used | Dependency installer | Installs Termux dependencies |
| Termux API | Not used | Optional | Wake lock, clipboard, notifications, open-folder integration |

## After v30.0

| Dependency | Linux Mint | Purpose |
|---|---|---|
| Python 3 | Required | Installer and terminal application |
| yt-dlp | Required for media | Existing media capability equivalent |
| aria2c | Required for direct files/torrents | Existing direct-file and torrent capability |
| FFmpeg | Recommended/required for conversion | Merge and audio conversion |
| curl | Recommended | Direct-file fallback |
| QuickJS-NG (`qjs`) | Optional | Pass-through `yt-dlp` JavaScript runtime |
| Cinnamon/xdg desktop support | Recommended | Native application menu and desktop launcher |

## Removed

- No dependency was removed.
- No Deno dependency existed in the supplied repository, so no Deno implementation exists to remove or replace.

## Added

- Linux Python terminal application
- Linux JSON configuration
- Linux user-level installer and uninstaller
- Linux XDG `.desktop` and icon integration

## Changed

- Project version: `29.2` -> `30.0`
- README expanded to Linux, Windows, and Termux workflows
- Added Linux release notes and test report
