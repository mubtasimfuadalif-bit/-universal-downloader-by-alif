# ALIF CYBER ENGINE — Master Edition v29.2

One project, three environments: Windows 10/11, Android/Termux, and Linux Mint / Ubuntu-based Linux.

## Files

- `ALIF.bat` — Windows engine (original v29.2 source)
- `ALIF.sh` — Android / Termux engine (original v29.2 source)
- `ALIF-Linux.sh` — Linux Mint engine with Windows feature parity layer
- `install.py` — cross-platform bootstrap installer
- `install-linux.sh` — Linux desktop installer (prefers `ALIF-Linux.sh` when both shell scripts are present)
- `ALIF.ico` — Windows icon
- `version.txt` — project version
- `FEATURE_PARITY_MATRIX.md` — Windows-to-Linux feature mapping
- `TEST_REPORT.md` — checks actually performed and limitations

## Install

### Windows PowerShell

```powershell
curl.exe -fsSL "https://tinyurl.com/dawnloader-by-alif" -o inst.py; py inst.py
```

### Android Termux

```bash
pkg install python curl -y && curl -fsSL "https://tinyurl.com/dawnloader-by-alif" -o inst.py && python inst.py
```

### Linux Mint

```bash
curl -fsSL "https://tinyurl.com/dawnloader-by-alif" -o inst.py && python3 inst.py
```

After installation, launch from the terminal with `alif` or open **ALIF CYBER ENGINE** from the application menu.

## GitHub repository root layout

```text
ALIF.bat
ALIF.sh
ALIF-Linux.sh
ALIF.ico
install.py
install-linux.sh
version.txt
README.md
```

Keep `ALIF.sh` (Termux) and `ALIF-Linux.sh` (Linux Mint) separate. The Linux engine updater downloads the exact `ALIF-Linux.sh` filename.

## Feature parity and testing

See `FEATURE_PARITY_MATRIX.md` and `TEST_REPORT.md`. Linux uses native replacements for Windows-only tools such as PowerShell, winget, Notepad and `start`. The package passed Bash/Python syntax checks and mocked menu/workflow tests; live website and real Linux Mint desktop tests remain necessary.
