# Linux parity update — v29.2

- Audited the Windows v29.2 `ALIF.bat` menu, settings, downloader paths and helper routines.
- Reworked the Linux engine around Bash argument arrays to preserve spaces and avoid unsafe word-splitting in downloader arguments.
- Added playlist item ranges, `?` YouTube search, clipboard `V`, format inspector, clip validation, media presets and custom format.
- Added the full five-pass extractor fallback, browser cookie confirmation, QuickJS/EJS, proxy/cookies/rate/IPv4/sleep/archive/SponsorBlock/metadata options.
- Added Windows-equivalent extras, direct-file retry/curl resume, batch modes, torrent controls, history, completion actions and retry/resume menu.
- Added full settings validation, stable/nightly/master update selection, Linux diagnostics and native dependency repair.
- Hardened the Linux self-updater with timeout, syntax validation and previous-version backup.
- Fixed the Linux installer to prefer `ALIF-Linux.sh` in the multi-platform master archive while retaining support for Linux-only `ALIF.sh` packages.
