# v31.0 Test Report

## Passed

- 13 Python unit tests covering URL validation, safe filenames, config defaults and malformed fallback, task storage, platform detection, version comparison, and SHA-256 verification
- Python compilation for shared core, Linux application, installer, uninstaller, tests, and combined installer
- Termux shell syntax after CRLF normalization
- Linux CLI `--version`
- Linux CLI `--diagnostics`
- Linux dependency and platform detection
- ZIP archive integrity check
- Final v31 ZIP contains 27 entries and passed integrity verification
- Secret-pattern source scan
- Git diff formatting checks

## Not Tested

- Real yt-dlp, aria2c, and FFmpeg downloads: those dependencies are absent in this environment
- QuickJS challenge execution: `qjs` is absent
- Cinnamon application-menu rendering and panel pinning
- Desktop launcher trust/double-click behavior
- Windows native execution
- Termux/Android native execution
- Linux Mint package installation and Cinnamon desktop integration

## Manual Verification Required

- Fresh Linux Mint installation and repair
- Cinnamon application menu and desktop shortcut
- Terminal launcher from outside the project directory
- Paths containing spaces
- Real media/direct/torrent/batch downloads
- Queue persistence across process restarts
- Update checking against the published v31.0 release
- Windows `.bat` installer and shortcut
- Termux `pkg` installer and `alif` wrapper

## Status Vocabulary

- **Passed:** verified in this execution environment
- **Failed:** reproduced in this execution environment
- **Not tested:** environment or dependency unavailable
- **Manual verification:** requires the target desktop or OS
