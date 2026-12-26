# Changelog

## Main-branch installer package

- Removed tag/release-specific installer URLs.
- Standardized installer source to the GitHub `main` branch.
- Added atomic/retry downloads and Linux application syntax validation.
- Preserved the supplied Windows, Termux, and Linux application sources.
- Added repository publishing instructions and Gist-vs-repository explanation.

## Integrated main-branch hardening

- Added an interactive Linux two-column dashboard with keyboard and mouse selection.
- Added a main-branch self-updater that checks a SHA-256 manifest, stages updates, and retains backups.
- Added portable filename sanitization, UTF-8 byte-length bounds, collision-safe direct-file naming, and yt-dlp filename trimming on Linux.
- Added manifest-based SHA-256 checks for the universal installer's downloaded platform files.
- Kept `main` as the only update source; no tags or GitHub Releases are used.
