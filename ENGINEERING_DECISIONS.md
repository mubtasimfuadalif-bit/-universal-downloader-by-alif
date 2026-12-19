# v31.0 Engineering Decisions

## Shared Python core

Decision: Add a small stdlib-only core for Linux and future adapters.
Reason: It centralizes configuration, runtime, path, URL, history, update, and diagnostics behavior without adding third-party dependencies.
Rejected alternative: A complete rewrite of the BAT and Bash implementations. It would create high regression risk across two working reference platforms.

## Preserve BAT and Termux implementations

Decision: Keep `ALIF.bat` and `ALIF.sh` as platform-specific reference implementations.
Reason: Both contain substantial working feature behavior that is already tailored to their native environments.
Rejected alternative: Replacing them with a generic Python TUI that would require reimplementing and re-testing every menu and backend.

## QuickJS

Decision: Keep QuickJS optional and pass it to yt-dlp only when `qjs` is detected.
Reason: QuickJS can support yt-dlp JavaScript challenge handling, while no Deno implementation exists in the baseline.
Rejected alternative: Inventing Deno APIs or bundling a runtime without a clear responsibility.

## Queue

Decision: Implement persistent task records, not a promise of universal process resume.
Reason: Resume support differs across yt-dlp, aria2, HTTP servers, and torrent sources.
Rejected alternative: Advertising generic resume for every backend.

## Update checks

Decision: Use the GitHub Releases API and show the official release.
Reason: It provides reliable version and release metadata without executing arbitrary remote code.

## Installation

Decision: Use user-level XDG directories and optional apt installation.
Reason: It avoids root requirements for normal use and supports idempotent repair.

## Testing

Decision: Use Python `unittest` and GitHub Actions.
Reason: The stdlib runner requires no test dependency, and CI remains lightweight.
