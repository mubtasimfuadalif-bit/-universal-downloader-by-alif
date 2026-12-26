#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="ALIF CYBER ENGINE"
APP_DIR="$HOME/.local/share/alif-engine"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
SCRIPT_SOURCE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_SOURCE/ALIF-Linux.sh" ]]; then
  ENGINE_SOURCE="$SCRIPT_SOURCE/ALIF-Linux.sh"
elif [[ -f "$SCRIPT_SOURCE/ALIF.sh" ]]; then
  ENGINE_SOURCE="$SCRIPT_SOURCE/ALIF.sh"
else
  ENGINE_SOURCE=""
fi

say() { printf '\n\033[1;36m[ALIF]\033[0m %s\n' "$*"; }
fail() { printf '\n\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -ne 0 ]] || fail "Run this installer as your normal user, not with sudo. It will request sudo only for system packages."
[[ -n "$ENGINE_SOURCE" ]] || fail "ALIF-Linux.sh (preferred) or Linux-specific ALIF.sh was not found beside this installer. Extract the complete Linux Mint package first."
command -v sudo >/dev/null 2>&1 || fail "sudo is required to install system dependencies."
command -v apt-get >/dev/null 2>&1 || fail "This installer targets Linux Mint / Ubuntu-based distributions (APT)."

say "Updating package lists..."
sudo apt-get update

say "Installing core tools (aria2, FFmpeg, clipboard, desktop integration, Python/pipx)..."
sudo apt-get install -y aria2 ffmpeg curl ca-certificates xdg-utils libnotify-bin wl-clipboard xclip python3 python3-venv pipx

export PATH="$BIN_DIR:$HOME/.local/bin:$PATH"
mkdir -p "$BIN_DIR" "$APP_DIR" "$DESKTOP_DIR"

say "Installing yt-dlp in an isolated pipx environment..."
if pipx list --short 2>/dev/null | grep -q '^yt-dlp '; then
    pipx upgrade yt-dlp
else
    pipx install yt-dlp
fi
pipx inject yt-dlp curl-cffi || true

if ! command -v qjs >/dev/null 2>&1; then
    say "Looking for the compact QuickJS runtime in APT..."
    if apt-cache show quickjs >/dev/null 2>&1; then
        sudo apt-get install -y quickjs || true
    fi
fi

if ! command -v qjs >/dev/null 2>&1; then
    say "QuickJS is not packaged for this Mint base. Building optimized QuickJS 2025-04-26."
    sudo apt-get install -y build-essential
    BUILD_DIR="$(mktemp -d)"
    cleanup() { rm -rf "$BUILD_DIR"; }
    trap cleanup EXIT
    curl -fsSL https://bellard.org/quickjs/quickjs-2025-04-26.tar.xz -o "$BUILD_DIR/quickjs.tar.xz"
    tar -xf "$BUILD_DIR/quickjs.tar.xz" -C "$BUILD_DIR"
    make -C "$BUILD_DIR/quickjs-2025-04-26" --jobs="$(nproc)" qjs
    sudo install -m 755 "$BUILD_DIR/quickjs-2025-04-26/qjs" /usr/local/bin/qjs
    rm -rf "$BUILD_DIR"
    trap - EXIT
fi

command -v yt-dlp >/dev/null 2>&1 || fail "yt-dlp installation failed."
command -v aria2c >/dev/null 2>&1 || fail "aria2 installation failed."
command -v ffmpeg >/dev/null 2>&1 || fail "FFmpeg installation failed."
command -v qjs >/dev/null 2>&1 || fail "QuickJS installation failed. You can still run the engine, but YouTube JS challenge support will be incomplete."

say "Installing ALIF files..."
install -m 755 "$ENGINE_SOURCE" "$APP_DIR/ALIF.sh"
if [[ -f "$SCRIPT_SOURCE/version.txt" ]]; then install -m 644 "$SCRIPT_SOURCE/version.txt" "$APP_DIR/version.txt"; fi

cat > "$BIN_DIR/alif" <<EOF
#!/usr/bin/env bash
export PATH="$HOME/.local/bin:\$PATH"
exec bash "$APP_DIR/ALIF.sh" "\$@"
EOF
chmod 755 "$BIN_DIR/alif"

cat > "$DESKTOP_DIR/alif-cyber-engine.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ALIF CYBER ENGINE
Comment=Universal media and file downloader
Exec=$BIN_DIR/alif
Terminal=true
Categories=Network;Utility;
StartupNotify=false
EOF
chmod 644 "$DESKTOP_DIR/alif-cyber-engine.desktop"

say "Installation complete."
printf '\n  Launch from terminal: %salif%s\n' '\033[1;32m' '\033[0m'
printf '  Or open %sALIF CYBER ENGINE%s from the application menu.\n' '\033[1;32m' '\033[0m'
printf '\n  If the command is not found in this terminal, run: export PATH="$HOME/.local/bin:$PATH"\n'
