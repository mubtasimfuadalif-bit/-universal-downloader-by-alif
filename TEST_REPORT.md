# v30.0 Test Report

## Passed

- Python 3 syntax compilation for `platform/linux/alif.py`, `install/install_linux.py`, and `install/uninstall_linux.py`
- Termux shell syntax after CRLF normalization
- `git diff --check` for the newly added files; existing CRLF `.bat` and `.sh` files preserve their native line endings
- Linux platform detection
- Repeated Linux installation with a temporary `HOME`
- Linux application, terminal wrapper, application-menu launcher, icon, and desktop shortcut creation
- Executable permissions for application and terminal wrapper
- Desktop Entry required-key validation
- Configuration persistence across repeated installation
- Safe uninstall with configuration retained
- Safe uninstaller behavior for application-owned files
- Linux dependency diagnosis
- Combined installer Python syntax compilation
- Combined installer platform detection as `debian-linux` in this Debian-derived Linux environment
- Gist updated with the combined installer

## Not Tested

- Real media downloads: this environment has no `yt-dlp`, `aria2c`, or `ffmpeg` installation
- Cinnamon application-menu rendering and panel pinning: requires a Linux Mint/Cinnamon desktop
- Desktop launcher double-click behavior: requires a graphical desktop session
- `desktop-file-validate`: package was unavailable
- Windows `.bat` execution: requires Windows
- Termux runtime and Termux API functions: requires Termux/Android

## Manual Verification Required

- Linux Mint fresh installation with `apt`
- Cinnamon application menu refresh and panel pinning
- Desktop shortcut trust/execution
- Real-time yt-dlp downloads
- aria2 direct-file and torrent downloads
- FFmpeg conversion
- Optional QuickJS pass-through
- Windows installer and downloader
- Termux installer and downloader

## Status Vocabulary

- **Passed:** verified in this execution environment
- **Failed:** reproduced in this execution environment
- **Not tested:** environment or dependency unavailable
- **Manual verification:** requires the target desktop or OS

No Windows or Android/Termux download can be claimed as passed in this Linux environment.
