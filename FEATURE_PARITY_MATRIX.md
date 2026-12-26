# ALIF CYBER ENGINE v29.2 — Windows-to-Linux Feature Parity Matrix

Reference: `ALIF.bat` from the v29.2 master archive. Linux implementation: `ALIF-Linux.sh`.

This release ports the Windows feature set to Linux using native Linux equivalents. The implementation is not a byte-for-byte translation: Windows Batch/PowerShell/winget APIs are replaced with Bash, APT/pipx, desktop utilities and Linux process/network tools.

| Windows feature / routine | Linux implementation | Status |
|---|---|---|
| Auto-update engine (`version.txt`, `ALIF.bat`) | Downloads `ALIF-Linux.sh`, validates with `bash -n`, keeps a previous copy, restarts | Implemented with Linux-native updater |
| System probe / boot screen | yt-dlp, aria2c, FFmpeg, QuickJS, PO-Token port, Python and free disk checks | Implemented |
| EN / BN(Banglish) language engine | EN and Banglish dashboard labels | Implemented |
| Main dashboard | All Windows menu actions retained | Implemented |
| Media download | Best, 4K, 2K, 1080p, 720p, 480p, 360p, 144p, MP3, M4A, Opus, custom format | Implemented |
| Playlist / channel | Full playlist and validated item ranges | Implemented |
| YouTube search (`?words`) | `ytsearch1:` conversion | Implemented |
| Clipboard paste (`V`) | wl-paste, xclip or xsel | Implemented |
| Format inspector | yt-dlp `--list-formats` | Implemented |
| Five-pass anti-block workflow | Standard, TV/mweb, Android VR, QuickJS EJS, browser cookies + impersonation | Implemented; depends on extractor/site support |
| Cookies file / browser cookies | yt-dlp cookies file and browser-cookie extraction with close-browser confirmation | Implemented; browser support varies |
| Clip download | `--download-sections` and keyframe cuts; time input validation | Implemented; FFmpeg required |
| Extras: video info | yt-dlp metadata print fields | Implemented |
| Extras: subtitles | Manual + automatic subtitles, language filter, SRT conversion | Implemented |
| Extras: thumbnail | Thumbnail-only download and JPG conversion | Implemented |
| Extras: live stream | Live-from-start recording with wait-for-video | Implemented; site/live availability dependent |
| Torrent / magnet | aria2 BitTorrent, DHT, LPD and peer exchange | Implemented |
| Direct file downloader | aria2 multi-connection, retry/name retry, curl resume fallback | Implemented |
| Batch media | yt-dlp URL-list mode and quality presets | Implemented |
| Batch files | aria2 concurrent jobs; curl fallback | Implemented |
| Vault path | Persistent configurable Linux path and directory creation | Implemented |
| Advanced settings | Threads, splits, fragments, proxy, cookies, browser, impersonation, rate, IPv4, sleep, aria2 integration, compatibility, embeds, SponsorBlock, archive, open, notify, auto-update, channel, boot animation | Implemented |
| Diagnostics / repair | yt-dlp update, APT/pipx dependency repair, PO-Token plugin, curl_cffi, QuickJS, network test, config folder, history clear | Implemented |
| Daily yt-dlp update | Stable / nightly / master update channels | Implemented for pipx-managed yt-dlp |
| Download history | Timestamped OK/FAIL log and history viewer | Implemented |
| Download completion | Notification, sound when supported, open destination folder | Implemented with desktop-service fallback |
| Cancel / retry / resume | Ctrl+C handler and retry/resume menu for media, file, torrent, batch file and extras | Implemented |
| README manual / developer contact | Linux manual and Telegram/Facebook links | Implemented |
| Windows-only shell functions | PowerShell, winget, Notepad, `start`, drive-letter free-space APIs replaced by Linux-native equivalents | Native equivalents |

## Platform-specific differences

- Linux does not use Windows `--windows-filenames`; yt-dlp applies platform-appropriate filename handling.
- Windows `winget` is replaced by APT for system packages and pipx for yt-dlp/Python tools.
- PowerShell clipboard access is replaced by wl-paste/xclip/xsel.
- Windows process handling is replaced by Linux `pgrep`/`pkill`; browser termination is only attempted after confirmation.
- Linux desktop notifications and sound depend on the desktop session and installed notification/audio services.
- QuickJS is installed from APT when available, otherwise the installer attempts a source build.

"Feature parity" means equivalent user-facing capabilities and workflow, not identical operating-system internals or identical pixel rendering.
