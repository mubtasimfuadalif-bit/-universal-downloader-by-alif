# ALIF CYBER ENGINE — Main Branch Edition

**One repository branch (`main`); no Git tags or GitHub Releases are required.**

This package contains:
- Windows launcher/application: `ALIF.bat`
- Termux launcher/application: `ALIF.sh`
- Linux Mint / Debian / Ubuntu terminal application: `platform/linux/alif.py`
- Universal platform installer: `install.py` (`inst.py` is kept as an identical compatibility copy)
- Linux user-level installer and uninstaller helpers
- `manifest.json` with SHA-256 hashes for downloaded project files

## Quick install

### Windows 10 / 11
```powershell
py install.py
```

### Termux
```bash
python install.py
```

### Linux Mint / Debian / Ubuntu
```bash
python3 install.py
```

The installer detects the platform, reads the manifest from `main`, downloads the required files, checks SHA-256 hashes, and installs the relevant application. Missing system dependencies are installed only through the platform package manager after the installer requests/uses the required platform workflow.

## Main-branch publishing

1. Keep the repository public and the default branch named `main`.
2. Extract this ZIP and upload the **contents** of `alif-main-branch-package` to the repository root (not the outer folder).
3. Commit the files directly to `main`.
4. Run `install.py` on the target device to install/update.
5. On Linux, open ALIF and select `U` to check for an app update from `main`.

No tag, release, or version-specific download URL is used.

Raw-file base:
```text
https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/
```

## Download engine

- Media downloads, playlists/channels, format selection, batch lists, clips, subtitles, thumbnails, and live streams through yt-dlp.
- Direct files and torrent/magnet tasks through aria2; curl is used as a direct-file fallback on Linux.
- FFmpeg for merging/conversion.
- QuickJS (`qjs`) is optional and passed to yt-dlp when present.
- User configuration, history, and download folders are kept separate from the application files.

## Filename handling

The Linux app sanitizes custom direct-file names, prevents path components from being used as filenames, limits UTF-8 filename bytes, preserves extensions, avoids overwriting existing files, and trims yt-dlp-generated media names. Windows and Termux media commands also request yt-dlp filename trimming. Termux direct-file custom names are passed as quoted aria2 arguments, bounded, and sanitized; Windows direct-file names are reduced to a basename and bounded. Both use aria2's no-overwrite/auto-rename behavior.

## Integrity and security notes

`manifest.json` lets the installer and Linux self-updater detect accidental corruption or a mismatched file using SHA-256. The manifest and files are both fetched from the same public GitHub `main` branch over HTTPS. **This is integrity checking, not an independent digital signature or proof of publisher authenticity.** No Ed25519 signature is claimed because this package does not include a separately managed private signing key. Review commits and repository access controls remain important.

The Linux updater stages and syntax-checks the app before replacement and keeps a timestamped backup. If replacement fails, it attempts to restore the previous app. Existing config and download history are not part of the update operation.

## Limitations and verification

- `main` is a moving branch: the exact installed build is identified by its file hashes, not by a release tag.
- Real downloads and native Windows/Termux installation were not executed in this build environment.
- Linux dashboard appearance and mouse support depend on the terminal emulator and terminal dimensions.
- Torrent and media behavior depend on third-party tools and the source service.
- This package is syntax-checked and archive-checked, but it is not represented as fully production-certified on all operating systems.

See `TEST_REPORT.md` and `MAIN_BRANCH_SETUP.md` before publishing.
