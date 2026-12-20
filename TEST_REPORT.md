# v31.7 Test Report

## Passed

- 80 Python tests covering URL validation, safe filenames/redaction, config validation, shell PATH setup and idempotency, installed `alif` command execution from interactive Bash and outside the source directory, task storage, platform detection, version comparison, SHA-256/Git-object verification, streamed update retry/cancellation cleanup, independent app/downloader checks, repository snapshot updates for Linux/Windows/Termux and tamper rejection, bounded archive extraction, failure classification, bounded recovery, access-denial stop behavior, browser-cookie consent, QuickJS verification, Linux/combined installers, verified update assets and rollback, direct-file aria2/curl fallback, playlist routing, dashboard behavior, and clean EOF handling
- Python compilation for shared core, Linux application, installer, uninstaller, tests, and combined installer
- Termux shell syntax after CRLF normalization
- Linux CLI `--version`
- Linux CLI `--diagnostics`
- Installed Linux `alif --version` from a working directory outside the project; login/interactive shell PATH additions and uninstaller cleanup
- Local HTTP integration: direct file saved successfully; HTTP 404 correctly remained a failure
- Verified updater architecture selection, release URL/digest checks, yt-dlp startup/version checks, archive path checks, and preservation of existing app/config files
- Live GitHub `main` metadata and current v31.5 source archive passed Git-tree object-hash verification
- Updater cancellation returns a clean status without traceback, removes partial temporary assets, and does not replace existing binaries; Linux parent process treats Ctrl+C as nonfatal during auto-update
- Direct-file HTTP failure handling and custom playlist format/clip argument routing
- Linux platform/dependency reporting and noninteractive boot/dashboard/exit
- User-level install/launch/uninstall smoke test with fake core tools and a home path containing spaces
- Uninstaller preserves user configuration/downloads and removes current and legacy ALIF icons
- Source ZIP integrity and required module inclusion; 35 files packaged
- Secret-pattern source scan
- Whitespace checks for LF-normalized source files; the Windows batch and Termux shell files retain their existing CRLF line endings

## Not Tested

- Real yt-dlp, aria2c, and FFmpeg downloads: those dependencies are absent in this environment
- Actual QuickJS engine startup on Windows/Linux/Termux: target runtime/platform binaries are unavailable in this environment
- Cinnamon application-menu rendering and panel pinning
- Desktop launcher trust/double-click behavior
- Windows native execution
- Termux/Android native execution
- Linux Mint package installation and Cinnamon desktop integration

## Manual Verification Required

- Fresh Linux Mint installation and repair
- Cinnamon application menu and desktop shortcut
- Terminal launcher from outside the project directory
- Real media/direct/torrent/batch downloads
- Queue persistence across process restarts
- End-to-end live upgrade to v31.7; the repository currently has no v31.7 release or merged `main` version bump
- Windows `.bat` installer and shortcut
- Termux `pkg` installer and `alif` wrapper

The release archive checksum is distributed in `dist/Universal-Downloader-by-Alif-v31.7.zip.sha256`.

## Status Vocabulary

- **Passed:** verified in this execution environment
- **Failed:** reproduced in this execution environment
- **Not tested:** environment or dependency unavailable
- **Manual verification:** requires the target desktop or OS
