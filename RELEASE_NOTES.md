# Universal Downloader by Alif v31.7

## Automatic repository updates

- Check the GitHub repository's `main` version and latest published release before checking yt-dlp; one failed component check no longer prevents the others.
- Apply higher-version updates from merged `main` commits without waiting for a release asset. The updater pins one commit and verifies each installed file against that commit's Git tree before replacement.
- Continue to verify published-release archives and yt-dlp executables with SHA-256 before installation.
- Existing v31.6 and earlier installations need the v31.7 release once to receive the repository-aware updater. Later merged version bumps are discovered on launch.

## Verification

- Added regression tests for checking both update components after partial failure, and for installing a repository snapshot only after Git object verification.
- Full-suite and package verification results are recorded in `TEST_REPORT.md`.

## v31.7 package

- ZIP: `dist/Universal-Downloader-by-Alif-v31.7.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.7.zip.sha256`

## Previous v31.6 Linux terminal and download reliability

- Installer configures `~/.local/bin` for login and interactive Bash/Zsh shells. PATH edits are idempotent, guarded against duplicate entries, and removed cleanly by the uninstaller.
- Installer output distinguishes new-terminal use from the current terminal and gives both a PATH export command and a direct `~/.local/bin/alif` launch command.
- Verified the installed command from outside the source/project directory.
- Linux media and fragment retries now match Windows at 10. Direct-file downloads use resumable aria2 multi-connection retries, a safe URL-filename retry, and resumable curl fallback.
- Curl fallback honors configured proxy/rate limits and records completion/failure consistently.
- Existing v31.3-v31.5 users should rerun the v31.6 installer once. No user config or downloaded files are removed.

## Verification

- Full unit suite, Python compilation, Termux shell syntax, installer PATH/idempotency/uninstall tests, wrapper-from-other-directory smoke test, and local HTTP success/404 tests passed.
- Native Windows, Termux, and Linux Mint/Cinnamon execution remain for target devices.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.6.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.6.zip.sha256`

## Previous v31.5 reliable and interruptible updater downloads

## Reliable and interruptible updater downloads

- Update assets now download in bounded chunks to temporary files, with SHA-256 verification before any replacement is staged.
- Temporary network failures use bounded retries and backoff; incomplete downloads are removed on errors or Ctrl+C.
- The updater reports cancellation cleanly with exit code 130 instead of a Python traceback.
- Linux catches interruption of the updater subprocess and continues to the dashboard with the installed version. Windows recognizes cancellation separately from the successful-update restart code; Termux continues startup after a cancelled automatic update.
- Existing v31.4 installations should rerun the v31.5 installer once to replace their older updater.

## Verification

- Focused regression tests cover interrupted downloads, temporary-file cleanup, bounded retries, no-traceback cancellation, and nonfatal Linux startup cancellation.
- Full tests, compile/shell checks, release archive checksum, hosted CI, and published-release updater smoke checks are performed before publication.
- Native Windows, Termux, and Linux Mint/Cinnamon execution still require target devices.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.5.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.5.zip.sha256`

## Previous v31.4 Linux download repairs and verified automatic updates

## Linux download repairs and verified automatic updates

- Linux installs the official yt-dlp release matching x86_64, ARM64, or ARMv7 instead of relying on stale distro versions; SHA-256 and executable version are checked before replacement.
- Windows installs the official verified yt-dlp binary into ALIF's user bin. Termux refreshes signed package metadata and updates only yt-dlp at most daily.
- Linux, Windows, and Termux check the latest stable ALIF release automatically when auto-update is enabled. Release ZIP digests are verified before app files are staged; failed updates keep the previous files.
- Linux app files are atomically staged with rollback and configuration/download data are left untouched.
- Direct-file curl now fails on HTTP errors instead of recording an HTML error page as a successful download.
- Fixed Linux custom playlist formats, non-terminating invalid quality selections, and QuickJS runtime health detection.
- Added regressions for download error handling, updater digest checks, rollback/preservation, platform assets, and playlist flow.

## Verification

- Standard-library tests, Python compilation, Termux shell syntax, Linux CLI/diagnostics, updater checksum and archive fixtures passed.
- Windows, Termux, live download, and Linux Mint/Cinnamon native execution need validation on their target devices.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.4.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.4.zip.sha256`

## Previous v31.3 required QuickJS runtime and streamlined setup

## Required QuickJS runtime and streamlined cross-platform setup

- QuickJS is installed and validated as a required runtime on Windows, Debian-based Linux, and Termux.
- Linux installs the `quickjs` package and verifies `qjs -e '1+1'`; Termux installs `quickjs-ng` and runs the same check.
- Windows obtains the matching official QuickJS-NG executable, verifies its GitHub release SHA-256 digest, runs a startup check, then stores it under the ALIF user configuration directory.
- Failed or missing QuickJS now stops installation rather than reporting success or describing the runtime as optional.
- Rebuilt the README around exactly three compact one-line install commands, one per supported platform, and clearer beginner-focused usage/security/update instructions.
- Added regression tests for Linux QuickJS dependency installation and Windows asset integrity handling.

## Verification

- Standard-library unit/integration tests, Python compilation, Termux shell syntax, Linux CLI, source archive integrity, and checksum.
- Actual Windows and Android/Termux execution, live downloads, and Cinnamon desktop visuals require native devices and were not available here.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.3.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.3.zip.sha256`

## Historical v31.2 dashboard, update, and installer fixes

## Dashboard, update, and one-line installer fixes

- Dependency status lines now show concise version values and wrap to terminal width; missing QuickJS is clearly optional.
- Dashboard version labels are tied to the application version.
- The **Update Check** action now says it checks the ALIF application only, explains the separate tool-update path, and waits for acknowledgement.
- Missing `yt-dlp` no longer causes format discovery, extras, or media batch actions to raise an unhandled process error.
- Linux and Termux installers install missing core tools without a second package confirmation and fail clearly if installation does not succeed.
- Windows installer now checks `winget` results and shortcut creation rather than displaying a false success message.
- Added installation and UI regression tests and one-line PowerShell, Mint/Ubuntu, and Termux install commands.

## Verification

- Standard-library test suite, source compilation, shell syntax, Linux CLI and install smoke checks, archive integrity and SHA-256 verification.
- Windows, Android/Termux, real downloads, and Cinnamon visual integration still require native device verification.
- The one-line setup may request the device's ordinary package-manager administrator authorization; this cannot be safely suppressed.

## Release asset

- ZIP: `dist/Universal-Downloader-by-Alif-v31.2.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.2.zip.sha256`

## v31.1 Linux Mint dashboard and recovery redesign

- Recreated the Windows-style cyber terminal dashboard, boot status, two-column menu, quality menu, and advanced settings for Linux.
- Implemented explicit, bounded retry handling for transient network problems.
- Runs YouTube client fallbacks only when yt-dlp reports a relevant client compatibility issue on a YouTube URL.
- Uses QuickJS only when yt-dlp reports a JavaScript challenge; v31.3 now installs and validates `qjs` as a required runtime.
- Offers a one-download browser-cookie prompt for authenticated media you are authorized to access; it does not close the browser or store cookies in config.
- Stops on CAPTCHA, access denial, rate limiting, unsupported URLs, and unavailable/private media, with clear next steps. It does not automate or bypass these restrictions.
- Adds network/repair diagnostics, clipboard input, YouTube search shorthand, queue display, and sensitive query redaction in history.
- Adds tests for recovery policy, menu layout, installer cleanup, IPv6 redaction, and retry independence.

## Compatibility and limitations

- Windows and Termux implementations remain intact; version markers are updated to 31.1.
- 29 standard-library tests cover core configuration, queue, safety, recovery, installer cleanup, and dashboard handling.
- Windows, Android/Termux, real downloads, and Cinnamon graphical launcher behavior require native/manual verification; they were not run in this environment.
- No Deno dependency exists. v31.1 originally treated QuickJS as optional; v31.3 makes it a required installed runtime.

## Release asset

- Historical v31.1 assets remain available in the v31.1 GitHub release.

## Added

- Native Linux terminal application and command-line interface
- Linux Mint/Cinnamon `.desktop` launcher
- Desktop launcher creation
- `~/.local/bin/alif` terminal command
- XDG configuration under `~/.config/alif`
- Idempotent user-level Linux installer
- Safe Linux uninstaller
- Linux dependency detection and guided apt recovery
- Linux update check using the official repository
- JSON configuration preserving existing settings across reinstalls
- QuickJS detection and pass-through to `yt-dlp`
- Shared Python core modules
- Persistent queue/task history
- Validated and atomic JSON configuration
- URL and output path validation
- JSON diagnostics and queue CLI
- GitHub API release update checks
- Unit tests and GitHub Actions CI

## Changed

- Project version updated from `30.0` to `31.0`
- README expanded for Linux Mint, Windows, and Termux
- Existing Windows and Termux scripts retain their original implementations

## QuickJS/Deno Audit

- No Deno dependency or Deno-specific source operation exists in the extracted baseline.
- QuickJS is used as an optional `yt-dlp` JavaScript runtime in the Windows and Termux implementations.
- Linux uses the same runtime argument set only when `qjs` is available.
- No Deno API compatibility layer was added.

## Compatibility

- Windows: existing implementation preserved; native execution requires Windows verification.
- Termux: existing implementation preserved; native execution requires Termux verification.
- Linux Mint: implemented and testable in a Linux desktop environment.

## Known Limitations

- Real downloads were not executed in this Linux environment because `yt-dlp`, `aria2c`, and FFmpeg are not installed.
- Cinnamon rendering, panel pinning, desktop launch trust, Windows execution, and Termux execution require manual verification on their native platforms.
- At v31.0 QuickJS was optional; v31.3 installs it as a required runtime and uses only the supported `yt-dlp` integration.
- Deno was not present in the baseline and no Deno compatibility layer was invented.
- The repository has no license file.

## Release Artifact

- ZIP: `dist/Universal-Downloader-by-Alif-v31.0.zip`
- SHA-256 sidecar: `dist/Universal-Downloader-by-Alif-v31.0.zip.sha256`

## Public Installer

- Gist: `https://gist.github.com/mubtasimfuadalif-bit/7a163d89fdb4c58f73a1d4ffd4155fc4`
- One-line Linux command: `curl -sL "https://tinyurl.com/dawnloader-by-alif" -o inst.py && python3 inst.py`
- The Gist installer now detects Windows, Termux, Linux Mint, Debian, Ubuntu, and other Linux separately.
