# Main Branch Publishing Guide

## 1. Create/use a GitHub repository

Use the repository:

`mubtasimfuadalif-bit/-universal-downloader-by-alif`

Make sure its default branch is `main` and visibility is Public.

## 2. Upload this ZIP's contents

Extract the ZIP and upload the **contents** of the `alif-main-branch-package` folder to the repository root. Do not upload the outer folder as an extra nested directory.

The repository root must contain at least:

- `install.py`
- `ALIF.bat`
- `ALIF.sh`
- `ALIF.ico`
- `version.txt`
- `manifest.json`
- `platform/linux/alif.py`
- `assets/icons/alif.svg`

Keep `install/install_linux.py` and `install/uninstall_linux.py` too.

## 3. Keep the Gist as a bootstrap entry point (optional)

Your screenshot shows a Gist named `install.py`. A Gist is not the same as a repository branch.

You may keep the Gist, but copy the exact same `install.py` content into it. The installer then fetches the actual Windows/Termux/Linux files from the repository's `main` branch.

Whenever you change `install.py`, update the Gist copy too if users download the installer from the Gist. Keep `manifest.json` regenerated after every source-file change.

## 4. Update the project

For each update:
1. Edit the relevant source file.
2. Commit/push to `main`.
3. Users rerun the installer.

No release or tag is needed.

## 5. Verify the raw URLs

Open these in a browser after uploading:

- `https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/version.txt`
- `https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/ALIF.bat`
- `https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/ALIF.sh`
- `https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/platform/linux/alif.py`
- `https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/assets/icons/alif.svg`

If any URL returns 404, check the exact spelling and capitalization of the path in the repository.
