# ALIF CYBER ENGINE — Main Branch Package

**Branch-based installer. No Git tags or GitHub Releases are required.**

This repository package contains the cross-platform ALIF CYBER ENGINE sources for Windows, Termux, and Linux Mint / Debian / Ubuntu.

## Repository layout

```text
.
├── install.py                 # Universal main-branch installer
├── inst.py                    # Backward-compatible duplicate installer
├── ALIF.bat                   # Windows application
├── ALIF.sh                    # Termux application
├── ALIF.ico                   # Windows icon
├── version.txt                # Branch package marker
├── assets/icons/alif.svg      # Linux icon
├── platform/linux/alif.py    # Linux application
├── install/
│   ├── install_linux.py       # Local/manual Linux installer
│   └── uninstall_linux.py    # Linux uninstaller
└── documentation...
```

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

The installer detects the operating system, installs missing required dependencies where supported, downloads the relevant application file from this repository's `main` branch, and creates launchers.

## Main-branch update workflow

1. Keep this repository **Public**.
2. Keep the default branch named `main`.
3. Upload/replace the project files in the repository root using the structure above.
4. Commit changes directly to `main`.
5. Users run `install.py` again to download the latest branch contents.

No Git tag, release, version-specific URL, or release asset is used by the universal installer.

The installer fetches the current branch's raw files using:

```text
https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/
```

`version.txt` is used only as a simple connectivity/branch-existence check by the bootstrap installer. It is not a release selector.

## Gist versus Repository

A GitHub Gist is suitable for hosting the small bootstrap `install.py` file. It is not the project repository and does not provide the multi-folder `main` branch structure expected by the installer.

Recommended arrangement:

- Keep the complete project files in the GitHub repository's `main` branch.
- Keep a copy of `install.py` in your Gist as a convenient entry point.
- The Gist installer downloads the platform files from the repository's `main` branch.

When updating the installer itself, update both the repository's `install.py` and the Gist copy if you continue distributing the Gist URL.

## Dependencies

| Platform | Required tools |
|---|---|
| Windows | Python, yt-dlp, aria2, FFmpeg; winget is used for missing dependencies |
| Termux | Python, yt-dlp, aria2, FFmpeg |
| Linux | Python 3, yt-dlp, aria2, FFmpeg; APT/sudo for missing packages |

QuickJS-NG and Termux:API are optional on Termux. Linux package names may vary by distribution.

## Important notes

- The repository must be public for unauthenticated raw-file downloads.
- The installer uses the `main` branch, not a tag or release.
- The Linux application source is currently a single file: `platform/linux/alif.py`. This package does not invent separate `ui.py` or `core/` modules.
- The installer uses temporary downloads and syntax validation before replacing the Linux application.
- Real installation testing on Windows, Termux, and Linux Mint is still required before calling a release production-verified.
