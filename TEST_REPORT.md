# v31.3 Test Report

## Passed

- 47 Python tests covering URL validation, safe filenames/redaction, config validation, task storage, platform detection, version comparison, SHA-256 verification, failure classification, bounded retry policy, access-denial stop behavior, browser-cookie consent flow, QuickJS/client gating and installation, Linux/combined installer behavior, dashboard rendering, update messaging, and clean EOF handling
- Python compilation for shared core, Linux application, installer, uninstaller, tests, and combined installer
- Termux shell syntax after CRLF normalization
- Linux CLI `--version`
- Linux CLI `--diagnostics`
- Linux platform/dependency reporting and noninteractive boot/dashboard/exit
- User-level install/launch/uninstall smoke test with fake core tools and a home path containing spaces
- Uninstaller preserves user configuration/downloads and removes current and legacy ALIF icons
- Source ZIP integrity and required module inclusion; 33 files packaged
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
- Update checking against the published v31.3 release
- Windows `.bat` installer and shortcut
- Termux `pkg` installer and `alif` wrapper

The release archive checksum is distributed in `dist/Universal-Downloader-by-Alif-v31.3.zip.sha256`.

## Status Vocabulary

- **Passed:** verified in this execution environment
- **Failed:** reproduced in this execution environment
- **Not tested:** environment or dependency unavailable
- **Manual verification:** requires the target desktop or OS
