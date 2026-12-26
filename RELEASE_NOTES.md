# ALIF CYBER ENGINE — Main Branch Package

## Integrated

- Universal main-branch installer for Windows, Termux, and Debian-family Linux.
- Linux two-column interactive dashboard with keyboard navigation and mouse selection.
- Linux main-branch self-updater with manifest SHA-256 verification, staged replacement, and retained backup.
- Linux direct-file custom filename sanitization, UTF-8 byte-length bounds, and collision avoidance.
- Linux media custom output filename prompt and yt-dlp filename trimming.
- Windows and Termux media filename trimming through yt-dlp.
- SHA-256 manifest verification for installer-downloaded platform files.
- Config and history remain under the user's configuration directory and are not removed by normal application updates.

## Version and update source

The application version remains `30.0`. The Linux updater compares content hashes, so a changed `main` branch build can be installed even when the displayed version remains the same.

The only update branch is `main`; this package does not use Git tags or GitHub Releases.

## Verification boundary

Python and Bash syntax checks pass. Native Windows and Termux execution, full Linux desktop behavior, live GitHub update, and real downloads still require testing on those systems.
