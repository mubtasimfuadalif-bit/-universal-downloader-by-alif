# ALIF CYBER ENGINE — Validation Report

## Automated checks run for this package

- `install.py`, `inst.py`, Linux app, Linux installer, Linux uninstaller, and regression tests: Python compilation PASS
- `install.py` and `inst.py` byte-for-byte identical: PASS
- `ALIF.sh`: `bash -n` syntax check PASS
- Linux filename regression tests: 4/4 PASS
  - path traversal and invalid-character cleanup
  - UTF-8 byte-length bound
  - Windows reserved-name handling
  - duplicate-name suffixing
- Linux app `--config` smoke test with isolated HOME: PASS
- Manifest schema and SHA-256/size verification for every listed file: PASS
- Main-branch manifest required-file coverage: PASS
- Mocked Linux self-updater test (verified fetch, staged replacement, backup retained): PASS
- Mocked installer download hash test (correct file accepted, tampered file rejected without replacing destination): PASS

## Functional checks not performed

- No real Windows installation or PowerShell shortcut test.
- No real Termux installation.
- No full Linux Mint desktop install test from a clean machine.
- No actual media, direct-file, playlist, or torrent transfer.
- No live GitHub `main` branch push or remote updater run.
- No terminal-emulator-specific rendering test; mouse behavior depends on terminal support.

## Security/integrity boundary

SHA-256 values in `manifest.json` detect mismatches between downloaded files and the manifest. Since both manifest and files are hosted in the same GitHub repository, this is not an independent digital signature. No Ed25519 signature is included.

## Status

**Prepared and syntax-validated source package; native end-to-end tests remain necessary.**
