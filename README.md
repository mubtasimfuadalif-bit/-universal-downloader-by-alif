<div align="center">

# ⚡ ALIF CYBER ENGINE

### Universal Downloader · Main Branch Edition

**One Engine. Three Platforms. One Main Branch.**

[![Version](https://img.shields.io/badge/version-30.0-gold?style=for-the-badge)](version.txt)
[![Branch](https://img.shields.io/badge/branch-main-blue?style=for-the-badge)](https://github.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/tree/main)
[![Platforms](https://img.shields.io/badge/platforms-Windows%20%7C%20Linux%20%7C%20Termux-success?style=for-the-badge)](#-supported-platforms)

A multi-platform downloader built around **yt-dlp, aria2, FFmpeg and QuickJS**.

Install directly from GitHub using one command. No ZIP extraction, no Git tags, and no GitHub Releases required.

[**INSTALLATION**](#-one-line-installation) · [**FEATURES**](#-features) · [**UPDATES**](#-updating) · [**SECURITY**](#-security--integrity)

</div>

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Supported Platforms](#-supported-platforms)
- [One-Line Installation](#-one-line-installation)
- [Launch ALIF](#-launch-alif)
- [Features](#-features)
- [Download Engine](#-download-engine)
- [Updating](#-updating)
- [Configuration and Data](#-configuration-and-data)
- [Security and Integrity](#-security--integrity)
- [Troubleshooting](#-troubleshooting)
- [Project Structure](#-project-structure)
- [For Contributors](#-for-contributors)
- [Verification and Limitations](#-verification-and-limitations)

---

## 🚀 Overview

ALIF CYBER ENGINE is a universal downloader project designed for three environments:

| Platform | Application |
|---|---|
| Windows 10 / 11 | `ALIF.bat` |
| Linux Mint / Debian / Ubuntu | `platform/linux/alif.py` |
| Android Termux | `ALIF.sh` |

The universal installer automatically detects the operating system, downloads the required application files from the repository's `main` branch, verifies their SHA-256 hashes against `manifest.json`, and performs the platform-specific installation.

### Core principles

- One public GitHub repository.
- One active branch: `main`.
- No release-specific download URLs.
- No Git tags required.
- Platform-specific installation.
- Separate user data and application files.

---

## 💻 Supported Platforms

| Platform | Status / Installer |
|---|---|
| Windows 10 / 11 | `install.py` |
| Linux Mint | `install.py` |
| Debian / Ubuntu | `install.py` |
| Android Termux | `install.py` |

**Requirements:** An internet connection and the relevant platform package manager. Windows installation uses the Python launcher (`py`); dependency installation may require `winget`.

---

## ⚡ One-Line Installation

Choose the command for your device.

### 🐧 Linux Mint / Debian / Ubuntu

Open Terminal and paste:

```bash
python3 -c "import urllib.request; urllib.request.urlretrieve('https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/install.py','/tmp/alif-install.py')" && python3 /tmp/alif-install.py
```

The installer downloads the bootstrap script and starts the Linux installation.

### 📱 Android Termux

Open Termux and paste:

```bash
pkg install -y python && python -c "import urllib.request; urllib.request.urlretrieve('https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/install.py','install.py')" && python install.py
```

The installer prepares the Termux environment and installs the ALIF shell application.

If you want downloads saved in shared Android storage, run this once and approve Android's permission prompt:

```bash
termux-setup-storage
```

### 🪟 Windows 10 / 11

Open PowerShell and paste:

```powershell
$ErrorActionPreference='Stop'; $u='https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/install.py'; $p=Join-Path $env:TEMP 'alif-install.py'; Invoke-WebRequest -Uri $u -OutFile $p; py $p
```

The Windows installer uses the Python launcher and may use `winget` to install missing dependencies.

> **Important:** These commands execute the installer downloaded from this repository. Only run them if you trust the repository and its current source code.

---

## ▶️ Launch ALIF

After installation:

| Platform | How to launch |
|---|---|
| Linux Mint / Debian / Ubuntu | Run `alif` in Terminal |
| Android Termux | Run `alif` in Termux |
| Windows | Open the **ALIF CYBER** Desktop shortcut |

On Linux, the application is installed separately from your personal configuration and download history.

---

## ✨ Features

Features available through the platform applications and their supported download engines include:

- Media downloads.
- Playlist and channel downloads.
- Format selection.
- Batch download lists.
- Clip and subtitle options.
- Thumbnail handling.
- Live-stream support.
- Direct file downloads.
- Torrent and magnet tasks through aria2.
- Download history and user configuration.
- Automatic filename handling to reduce invalid or conflicting names.

Available options can vary by platform and by the source website.

---

## ⚙️ Download Engine

| Component | Purpose |
|---|---|
| **yt-dlp** | Media and supported website downloads |
| **aria2** | Direct downloads and torrent/magnet tasks |
| **FFmpeg** | Media merging and conversion |
| **QuickJS (`qjs`)** | Optional JavaScript runtime for yt-dlp |
| **Python** | Installer and Linux application support |

The application checks for required dependencies and follows the relevant platform installation workflow.

---

## 🔄 Updating

ALIF uses the repository's **moving `main` branch** as its update source.

### Linux

1. Open ALIF.
2. Use the dashboard's update option (`U`) to check for an application update.
3. Follow the displayed instructions.

You can also run the universal installer again to install the current main-branch version.

### Termux and Windows

Run the universal installer again using the one-line command for your platform when you want to install the current repository version.

### Update source

```text
https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/
```

No tag, release, or version-specific download URL is required.

---

## 🗂️ Configuration and Data

Application files and personal data are kept separate where supported.

- Linux application files: `~/.local/share/alif/`
- Termux application data: `~/.alif_engine/`
- Termux default download folder: `$HOME/ALIF_Downloads`
- Termux shared-storage download folder: `$HOME/storage/shared/ALIF_Downloads` when shared storage is available.

Existing user configuration and history should not be treated as disposable application files. Back up important personal data before major changes.

---

## 🔐 Security & Integrity

The project uses `manifest.json` to store SHA-256 hashes for installer-managed files.

The installer checks downloaded files against those hashes to help detect:

- Accidental file corruption.
- Unexpected file mismatches.
- Inconsistent project files.

**Important security distinction:** The manifest and the files are both downloaded from the same GitHub `main` branch over HTTPS. This is integrity checking, not an independent digital signature or proof of publisher authenticity.

No Ed25519 signature is claimed.

Review repository commits and source code before running installation commands.

---

## 🛠️ Troubleshooting

### `python3` or `python` not found

Install Python using your operating system's package manager, then retry the installation command.

### `py` is not recognized on Windows

Install Python with the Windows Python launcher enabled, then reopen PowerShell.

### `winget` is unavailable

The Windows installer may be unable to automatically install missing dependencies. Install the required dependencies through a supported method and retry.

### Termux cannot access shared storage

Run:

```bash
termux-setup-storage
```

Approve the Android permission prompt.

### `alif` command not found

Close and reopen the terminal. On Linux, check that `~/.local/bin` is included in your PATH.

### Installation fails

Check your internet connection and review the error printed by the installer. Do not delete existing configuration or download history as a first troubleshooting step.

---

## 📁 Project Structure

```text
.
├── ALIF.bat
├── ALIF.sh
├── ALIF.ico
├── install.py
├── inst.py
├── manifest.json
├── version.txt
├── README.md
├── CHANGELOG.md
├── RELEASE_NOTES.md
├── TEST_REPORT.md
├── MAIN_BRANCH_SETUP.md
├── DEPENDENCY_MAP.md
├── assets/
│   └── icons/
│       └── alif.svg
├── install/
│   ├── install_linux.py
│   └── uninstall_linux.py
├── platform/
│   └── linux/
│       └── alif.py
└── tests/
    └── test_linux_core.py
```

---

## 🧑‍💻 For Contributors

This project follows a **main-branch-only publishing workflow**.

1. Clone the repository.
2. Make the required changes.
3. Test the modified files.
4. Update `manifest.json` whenever a manifest-managed file changes.
5. Commit and push directly to `main`.

### Clone

```bash
git clone https://github.com/mubtasimfuadalif-bit/-universal-downloader-by-alif.git
cd -universal-downloader-by-alif
```

### Publish changes

```bash
git add .
git commit -m "Update ALIF CYBER ENGINE"
git push origin main
```

Upload the repository contents to the repository root. Do not upload an unnecessary outer ZIP folder.

---

## 🧪 Verification and Limitations

The project includes syntax checks, filename-handling tests, and manifest hash verification.

However:

- A successful syntax check does not prove every download workflow works.
- Native Windows and Termux installation should be tested on their actual platforms.
- Real download behavior depends on the source website and third-party tools.
- Linux dashboard appearance and mouse support depend on terminal size and terminal emulator.
- `main` is a moving branch; it is not a permanently pinned release.

See [`TEST_REPORT.md`](TEST_REPORT.md) and [`MAIN_BRANCH_SETUP.md`](MAIN_BRANCH_SETUP.md) for additional project information.

---

<div align="center">

### ⚡ ALIF CYBER ENGINE

**Intent Before Action. Focus With Purpose.**

Built around one repository. Updated through `main`.

<sub>Windows · Linux Mint · Android Termux</sub>

</div>
