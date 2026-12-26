#!/usr/bin/env bash
# Self-healing line endings
sed -i 's/\r$//' "$0" 2>/dev/null

# ======================================================================
# ======================================================================
# [01] ANSI COLOR ENGINE & SETUP
# ======================================================================
c0="\033[0m"
cR="\033[91m"
cG="\033[92m"
cY="\033[93m"
cB="\033[94m"
cC="\033[96m"
cW="\033[97m"
cD="\033[90m"
P_ARR="${cG}[>]${c0}"

APP_VER="29.2"
CFG_DIR="$HOME/.alif_engine"
CFG_FILE="$CFG_DIR/config.conf"
LOG_FILE="$CFG_DIR/history.log"
README_FILE="$CFG_DIR/README.txt"

mkdir -p "$CFG_DIR"
chmod 700 "$CFG_DIR" 2>/dev/null || true
export PATH="$HOME/.local/bin:$PATH"

# স্টোরেজ পারমিশন চেক
DOWNLOADS_DIR="$(xdg-user-dir DOWNLOAD 2>/dev/null || printf '%s' "$HOME/Downloads")"
[ -n "$DOWNLOADS_DIR" ] || DOWNLOADS_DIR="$HOME/Downloads"
DEFAULT_MAIN_DIR="$DOWNLOADS_DIR/ALIF_Downloads"

MAIN_DIR="$DEFAULT_MAIN_DIR"
UILANG="EN"
THREADS=16
SPLITS=16
FRAGMENTS=8
PROXY=""
COOKIES=""
COOKIES_BROWSER="chrome"
IMPERSONATE="chrome"
RATE=""
FORCE_IPV4=0
SLEEP=0
USE_ARIA_YT=0
COMPAT=1
SUBS=0
META=1
THUMB=1
CHAPTERS=1
SPONSOR=0
ARCHIVE=0
AUTO_OPEN=1
NOTIFY=1
AUTO_UPDATE=1
BOOT_ANIM=1
UPDATE_CHANNEL="nightly"
LAST_UPDATE=""

if [ -f "$CFG_FILE" ]; then
    source "$CFG_FILE"
fi
if [ ! -f "$CFG_FILE" ]; then
    if command -v brave-browser >/dev/null 2>&1; then COOKIES_BROWSER=brave
    elif command -v microsoft-edge >/dev/null 2>&1; then COOKIES_BROWSER=edge
    elif command -v firefox >/dev/null 2>&1; then COOKIES_BROWSER=firefox
    elif command -v chromium >/dev/null 2>&1; then COOKIES_BROWSER=chromium
    elif command -v google-chrome >/dev/null 2>&1; then COOKIES_BROWSER=chrome
    fi
fi

if [ -z "$MAIN_DIR" ] || [ "$MAIN_DIR" == "/" ]; then MAIN_DIR="$DEFAULT_MAIN_DIR"; fi
[[ "$THREADS" =~ ^[0-9]+$ ]] && (( THREADS >= 1 && THREADS <= 16 )) || THREADS=16
[[ "$SPLITS" =~ ^[0-9]+$ ]] && (( SPLITS >= 1 && SPLITS <= 64 )) || SPLITS=16
[[ "$FRAGMENTS" =~ ^[0-9]+$ ]] && (( FRAGMENTS >= 1 && FRAGMENTS <= 32 )) || FRAGMENTS=8
[[ "$SLEEP" =~ ^[0-9]+$ ]] && (( SLEEP <= 60 )) || SLEEP=0
[[ "$UILANG" == BN ]] || UILANG=EN
case "$UPDATE_CHANNEL" in stable|nightly|master) ;; *) UPDATE_CHANNEL=nightly;; esac
for flag in FORCE_IPV4 USE_ARIA_YT COMPAT SUBS META THUMB CHAPTERS SPONSOR ARCHIVE AUTO_OPEN NOTIFY AUTO_UPDATE BOOT_ANIM; do
    [[ "${!flag}" == 1 ]] || printf -v "$flag" 0
done
[[ -z "$RATE" ]] || [[ "$RATE" =~ ^[0-9]+([KMG]i?B?|[kmg])?$ ]] || RATE=""
if [[ -n "$COOKIES" && ! -f "$COOKIES" ]]; then COOKIES=""; fi
case "$COOKIES_BROWSER" in chrome|firefox|edge|brave|opera|vivaldi|chromium) ;; *) COOKIES_BROWSER=chrome;; esac

VIDEO_DIR="$MAIN_DIR/Videos"
AUDIO_DIR="$MAIN_DIR/Audios"
FILE_DIR="$MAIN_DIR/Files"
TORRENT_DIR="$MAIN_DIR/Torrents"
ARCHIVE_FILE="$MAIN_DIR/archive.txt"
mkdir -p "$VIDEO_DIR" "$AUDIO_DIR" "$FILE_DIR" "$TORRENT_DIR"

# ======================================================================
# AUTO-UPDATER (With Auto Restart)
# ======================================================================
echo -e "${cY}[*] Checking for updates...${c0}"
REMOTE_VER=$(curl -fsSL --connect-timeout 3 --max-time 6 "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/version.txt" 2>/dev/null || true)

if [ -n "$REMOTE_VER" ] && [ "$REMOTE_VER" != "$APP_VER" ]; then
    echo -e "${cY}[!] New update found (V$REMOTE_VER). Updating...${c0}"
    UPDATE_TMP="$HOME/.alif_engine/ALIF-Linux.sh.new"
    if curl -fsSL --connect-timeout 5 --max-time 60 "https://raw.githubusercontent.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/main/ALIF-Linux.sh" -o "$UPDATE_TMP" \
       && bash -n "$UPDATE_TMP"; then
        chmod 755 "$UPDATE_TMP"
        cp -p "$0" "$HOME/.alif_engine/ALIF-Linux.sh.previous" 2>/dev/null || true
        mv "$UPDATE_TMP" "$0"
        echo -e "${cG}[OK] Update installed. Restarting...${c0}"
        sleep 2
        exec bash "$0"
    else
        echo -e "${cR}[!] Update download or syntax validation failed; keeping the current version.${c0}"
        rm -f "$UPDATE_TMP"
    fi
fi

# ======================================================================
# [02] SYSTEM PROBE & DEPENDENCIES
# ======================================================================
probe_deps_once() {
    YTDLP_OK=0; ARIA_OK=0; FFMPEG_OK=0; QJS_OK=0; PY_OK=0
    YTDLP_VER="missing"; ARIA_VER="missing"; FFMPEG_VER="missing"; QJS_VER="missing"; PY_CMD=""
    command -v yt-dlp &>/dev/null && YTDLP_OK=1 && YTDLP_VER=$(yt-dlp --version 2>/dev/null)
    command -v aria2c &>/dev/null && ARIA_OK=1 && ARIA_VER=$(aria2c --version 2>/dev/null | head -n 1 | awk '{print $3}')
    command -v ffmpeg &>/dev/null && FFMPEG_OK=1 && FFMPEG_VER="OK"
    if command -v qjs >/dev/null 2>&1 && qjs -e '1+1' >/dev/null 2>&1; then QJS_OK=1; QJS_VER="OK"; fi
    command -v python3 &>/dev/null && PY_OK=1 && PY_CMD="python3"
}

install_linux_dependencies() {
    echo -e "${cY}[*] Installing Linux Mint dependencies...${c0}"
    if ! command -v sudo >/dev/null 2>&1; then
        echo -e "${cR}[X] sudo is required for system packages.${c0}"
        return 1
    fi
    sudo apt-get update || return 1
    sudo apt-get install -y aria2 ffmpeg curl xdg-utils libnotify-bin wl-clipboard xclip python3 python3-venv pipx ca-certificates || return 1

    export PATH="$HOME/.local/bin:$PATH"
    if ! pipx list --short 2>/dev/null | grep -q '^yt-dlp '; then
        pipx install yt-dlp || return 1
    fi
    if command -v pipx >/dev/null 2>&1 && pipx list --short 2>/dev/null | grep -q '^yt-dlp '; then
        pipx inject yt-dlp curl-cffi || true
    fi

    if ! command -v qjs >/dev/null 2>&1; then
        if apt-cache show quickjs >/dev/null 2>&1; then
            sudo apt-get install -y quickjs || true
        fi
    fi
    if ! command -v qjs >/dev/null 2>&1; then
        echo -e "${cY}[*] Building optimized QuickJS (2025-04-26)...${c0}"
        sudo apt-get install -y build-essential || true
        BUILD_DIR="$(mktemp -d)"
        if curl -fsSL https://bellard.org/quickjs/quickjs-2025-04-26.tar.xz -o "$BUILD_DIR/quickjs.tar.xz" \
          && tar -xf "$BUILD_DIR/quickjs.tar.xz" -C "$BUILD_DIR" \
          && make -C "$BUILD_DIR/quickjs-2025-04-26" -j"$(nproc)" qjs; then
            sudo install -m 755 "$BUILD_DIR/quickjs-2025-04-26/qjs" /usr/local/bin/qjs
        fi
        rm -rf "$BUILD_DIR"
    fi
    probe_deps_once
}

probe_deps() {
    probe_deps_once
    if [ "$YTDLP_OK" -eq 0 ] || [ "$ARIA_OK" -eq 0 ] || [ "$FFMPEG_OK" -eq 0 ]; then
        clear
        echo -e "${cY}Missing required dependencies. Starting repair...${c0}"
        install_linux_dependencies
        probe_deps_once
    fi
}

open_path() {
    if command -v xdg-open >/dev/null 2>&1; then
        xdg-open "$1" >/dev/null 2>&1 </dev/null &
    else
        echo "Open manually: $1"
    fi
}

get_clipboard() {
    if command -v wl-paste >/dev/null 2>&1; then wl-paste -n 2>/dev/null
    elif command -v xclip >/dev/null 2>&1; then xclip -selection clipboard -o 2>/dev/null
    elif command -v xsel >/dev/null 2>&1; then xsel --clipboard --output 2>/dev/null
    else echo -e "${cY}Clipboard utility unavailable. Install wl-clipboard or xclip.${c0}" >&2; return 1
    fi
}

update_ytdlp() {
    export PATH="$HOME/.local/bin:$PATH"
    if command -v pipx >/dev/null 2>&1 && pipx list --short 2>/dev/null | grep -q '^yt-dlp '; then
        if [ "$UPDATE_CHANNEL" = "stable" ]; then pipx upgrade yt-dlp
        else pipx runpip yt-dlp install --upgrade --pre yt-dlp
        fi
        pipx inject yt-dlp curl-cffi >/dev/null 2>&1 || true
    else
        echo -e "${cY}yt-dlp is managed by your system package manager. Use Repair to install the isolated version.${c0}"
    fi
}

build_status() {
    if [ "$YTDLP_OK" -eq 1 ]; then S_Y="${cG}yt-dlp $YTDLP_VER${c0}"; else S_Y="${cR}yt-dlp MISSING${c0}"; fi
    if [ "$ARIA_OK" -eq 1 ]; then S_A="${cG}aria2 $ARIA_VER${c0}"; else S_A="${cR}aria2 MISSING${c0}"; fi
    if [ "$FFMPEG_OK" -eq 1 ]; then S_F="${cG}ffmpeg OK${c0}"; else S_F="${cR}ffmpeg MISSING${c0}"; fi
    if [ "$QJS_OK" -eq 1 ]; then S_D="${cG}QuickJS OK${c0}"; else S_D="${cY}QuickJS missing${c0}"; fi
}

save_config() {
    cat <<EOF > "$CFG_FILE"
UILANG="$UILANG"
MAIN_DIR="$MAIN_DIR"
THREADS="$THREADS"
SPLITS="$SPLITS"
FRAGMENTS="$FRAGMENTS"
PROXY="$PROXY"
COOKIES="$COOKIES"
COOKIES_BROWSER="$COOKIES_BROWSER"
IMPERSONATE="$IMPERSONATE"
RATE="$RATE"
FORCE_IPV4="$FORCE_IPV4"
SLEEP="$SLEEP"
USE_ARIA_YT="$USE_ARIA_YT"
COMPAT="$COMPAT"
SUBS="$SUBS"
META="$META"
THUMB="$THUMB"
CHAPTERS="$CHAPTERS"
SPONSOR="$SPONSOR"
ARCHIVE="$ARCHIVE"
AUTO_OPEN="$AUTO_OPEN"
NOTIFY="$NOTIFY"
AUTO_UPDATE="$AUTO_UPDATE"
BOOT_ANIM="$BOOT_ANIM"
UPDATE_CHANNEL="$UPDATE_CHANNEL"
LAST_UPDATE="$LAST_UPDATE"
EOF
}



show_logo() {
  local free_disk; free_disk="$(df -h "$MAIN_DIR" 2>/dev/null | awk 'NR==2 {print $4}')"; free_disk="${free_disk:-N/A}"
  echo -e "${cC}                               _     _      ___  _____ ${c0}"
  echo -e "${cC}                              / \   | |    |_ _||  ___|${c0}"
  echo -e "${cC}                             / _ \  | |     | | | |_   ${c0}"
  echo -e "${cB}                            / ___ \ | |___  | | |  _|  ${c0}"
  echo -e "${cB}                           /_/   \_\|_____| |___||_|   ${c0}"
  echo -e "${cW}                C Y B E R   E N G I N E ${cD}//${cG} V${APP_VER} ${cD}//${cY} ULTIMATE EDITION${c0}"
  echo -e "${cD}                MULTI-THREAD  //  SMART FALLBACK  //  TORRENT READY${c0}"
  echo -e "${cC}  ================================================================================${c0}"
  echo -e "${cD}  [OPERATOR] $(whoami)@$(hostname -s)   [FREE] $free_disk${c0}"
  echo -e "${cD}  [VAULT]    $MAIN_DIR${c0}"
  echo -e "${cC}  ------------------------------------------------------------------------------${c0}"
}

exit_app() {
  echo -e "\n${cC}   [+] Shutting down engine ...${c0}"
  sleep 1
  echo -e "${cC}   [+] Session closed.${c0}"
  echo -e "${cG}   [+] Goodbye, operator $(whoami)!${c0}\n"
  exit 0
}


# ======================================================================
# WINDOWS FEATURE-PARITY LAYER (Linux implementation)
# Replaces the earlier v29.2 Linux handlers with safer argument arrays.
# ======================================================================

TODAY="$(date +%F)"
LAST_KIND="${LAST_KIND:-}"
LAST_MODE="${LAST_MODE:-}"
LAST_URL="${LAST_URL:-}"
PL_FLAG="--no-playlist"
PL_ITEMS=""
CLIP_ARGS=()
BATCH_MODE=0
BATCH_FILE=""

pause_enter() { printf '\nPress ENTER to continue...'; IFS= read -r _ </dev/tty || true; }
log_result() { mkdir -p "$(dirname "$LOG_FILE")"; printf '[%s] [%s] [%s/%s] %s\n' "$(date '+%F %T')" "$1" "${LAST_KIND:-unknown}" "${LAST_MODE:-unknown}" "${LAST_URL:-}" >> "$LOG_FILE"; }
notify_done() {
  [[ "$NOTIFY" == 1 ]] || return 0
  if command -v notify-send >/dev/null 2>&1; then notify-send 'ALIF CYBER' 'Download completed successfully' >/dev/null 2>&1 & fi
  if command -v canberra-gtk-play >/dev/null 2>&1; then canberra-gtk-play -i complete >/dev/null 2>&1 &
  elif command -v paplay >/dev/null 2>&1 && [[ -f /usr/share/sounds/freedesktop/stereo/complete.oga ]]; then paplay /usr/share/sounds/freedesktop/stereo/complete.oga >/dev/null 2>&1 & fi
}
open_when_done() { [[ "$AUTO_OPEN" == 1 ]] && open_path "$1" >/dev/null 2>&1 </dev/null & true; }

refresh_dirs() {
  VIDEO_DIR="$MAIN_DIR/Videos"; AUDIO_DIR="$MAIN_DIR/Audios"; FILE_DIR="$MAIN_DIR/Files"; TORRENT_DIR="$MAIN_DIR/Torrents"; ARCHIVE_FILE="$MAIN_DIR/archive.txt"
  mkdir -p "$VIDEO_DIR" "$AUDIO_DIR" "$FILE_DIR" "$TORRENT_DIR"
}

build_net_args() {
  NET_ARGS=()
  [[ -n "$PROXY" ]] && NET_ARGS+=(--proxy "$PROXY")
  [[ -n "$COOKIES" && -f "$COOKIES" ]] && NET_ARGS+=(--cookies "$COOKIES")
  [[ -n "$RATE" ]] && NET_ARGS+=(--limit-rate "$RATE")
  [[ "$FORCE_IPV4" == 1 ]] && NET_ARGS+=(--force-ipv4)
}

build_extra_args() {
  YTDLP_EXTRA=(--no-mtime --retries 10 --fragment-retries 10 --socket-timeout 30 --concurrent-fragments "$FRAGMENTS" --buffer-size 16M --newline --console-title)
  [[ "$PL_FLAG" == --yes-playlist ]] && YTDLP_EXTRA+=(--ignore-errors)
  [[ "$ARCHIVE" == 1 ]] && YTDLP_EXTRA+=(--download-archive "$ARCHIVE_FILE")
  if [[ "$FFMPEG_OK" == 1 ]]; then
    [[ "$META" == 1 ]] && YTDLP_EXTRA+=(--embed-metadata)
    [[ "$THUMB" == 1 ]] && YTDLP_EXTRA+=(--embed-thumbnail)
    [[ "$CHAPTERS" == 1 ]] && YTDLP_EXTRA+=(--embed-chapters)
    [[ "$SUBS" == 1 ]] && YTDLP_EXTRA+=(--embed-subs --sub-langs 'en.*,en')
    [[ "$SPONSOR" == 1 ]] && YTDLP_EXTRA+=(--sponsorblock-remove sponsor,selfpromo,interaction)
  fi
  if [[ "$SLEEP" =~ ^[0-9]+$ ]] && (( SLEEP > 0 )); then YTDLP_EXTRA+=(--sleep-interval "$SLEEP" --max-sleep-interval "$((SLEEP+3))"); fi
  if [[ "$USE_ARIA_YT" == 1 && "$ARIA_OK" == 1 ]]; then YTDLP_EXTRA+=(--downloader 'https:aria2c' --downloader-args "aria2c:-x $THREADS -s $SPLITS -k 1M"); fi
}

valid_num() { [[ "$1" =~ ^[0-9]+$ ]] && (( $1 >= $2 && $1 <= $3 )); }
valid_rate() { [[ -z "$1" || "$1" =~ ^[0-9]+([KMG]i?B?|[kmg])?$ ]]; }
valid_time() { [[ "$1" =~ ^[0-9]+([:.][0-9]+)*$ ]]; }

ask_url() {
  printf '    %s Target URL (V=clipboard, ?words=YouTube search): ' "$P_ARR"; IFS= read -r URL </dev/tty || URL=""
  URL="${URL%$'\r'}"
  if [[ "$URL" == [Vv] ]]; then URL="$(get_clipboard 2>/dev/null || true)"; printf '    Pasted: %s\n' "$URL"; fi
  [[ "$URL" == \?* ]] && URL="ytsearch1:${URL#?}"
}

media_input() {
  [[ "$YTDLP_OK" == 1 ]] || { echo 'yt-dlp is missing. Use Diagnose / Repair.'; pause_enter; main_menu; return; }
  clear; show_logo
  echo "MEDIA DOWNLOAD // $PL_FLAG"
  ask_url; [[ -n "$URL" ]] || { main_menu; return; }
  LAST_URL="$URL"; CLIP_ARGS=(); BATCH_MODE=0
  PL_ITEMS=()
  if [[ "$PL_FLAG" == --yes-playlist ]]; then
    printf 'Playlist items (e.g. 1-5,8; blank=all): '; IFS= read -r _pli </dev/tty
    if [[ -n "$_pli" ]]; then
      if [[ "$_pli" =~ ^[0-9,:-]+$ ]]; then PL_ITEMS=(--playlist-items "$_pli"); else echo 'Invalid playlist item expression.'; pause_enter; main_menu; return; fi
    fi
  fi
  quality_menu
}

quality_menu() {
  while true; do
    echo -e "\n${cC}------------------------------ SELECT QUALITY ------------------------------${c0}"
    echo '[1] Best  [2] 2160p  [3] 1440p  [4] 1080p  [5] 720p  [6] 480p  [7] 360p  [8] 144p'
    echo '[9] MP3 320k  [A] M4A  [O] Opus  [L] List formats  [C] Custom  [B] Back'
    printf '    %s Quality choice: ' "$P_ARR"; IFS= read -r q </dev/tty
    FMT_SEL=''; TAG_NAME=''; LAST_MODE=video; AUDIO_ARGS=()
    case "${q,,}" in
      b) main_menu; return;;
      l) build_net_args; yt-dlp "${NET_ARGS[@]}" --no-playlist --list-formats "$URL"; pause_enter; continue;;
      c) printf 'Raw yt-dlp format string: '; IFS= read -r FMT_SEL </dev/tty; [[ -n "$FMT_SEL" ]] || continue; TAG_NAME='[Custom]';;
      1) FMT_SEL='bv*+ba/b'; TAG_NAME='[Best]';;
      2|3|4|5|6|7|8) case "$q" in 2) h=2160; t=4K;; 3) h=1440; t=2K;; 4) h=1080; t=1080p;; 5) h=720; t=720p;; 6) h=480; t=480p;; 7) h=360; t=360p;; 8) h=144; t=144p;; esac; if [[ "$FFMPEG_OK" == 1 ]]; then FMT_SEL="bv*[height<=$h]+ba/b[height<=$h]/bv*+ba/b"; else FMT_SEL="b[height<=$h]/b"; fi; TAG_NAME="[$t]";;
      9) [[ "$FFMPEG_OK" == 1 ]] || { echo 'MP3 conversion requires FFmpeg.'; pause_enter; continue; }; FMT_SEL='ba/b'; TAG_NAME='[MP3]'; LAST_MODE=mp3; AUDIO_ARGS=(-x --audio-format mp3 --audio-quality 320K);;
      a) FMT_SEL='ba[ext=m4a]/ba/b'; TAG_NAME='[M4A]'; LAST_MODE=m4a; [[ "$FFMPEG_OK" == 1 ]] && AUDIO_ARGS=(-x --audio-format m4a --audio-quality 0);;
      o) FMT_SEL='ba/b'; TAG_NAME='[Audio]'; LAST_MODE=opus;;
      *) echo 'Invalid quality.'; continue;;
    esac
    run_media; return
  done
}

run_media() {
  [[ "$YTDLP_OK" == 1 ]] || { echo 'yt-dlp missing'; pause_enter; main_menu; return; }
  LAST_KIND=media; CURRENT_TARGET_DIR="$VIDEO_DIR"; MERGE_ARGS=(); SORT_ARGS=()
  [[ "$LAST_MODE" == mp3 || "$LAST_MODE" == m4a || "$LAST_MODE" == opus ]] && CURRENT_TARGET_DIR="$AUDIO_DIR"
  if [[ "$LAST_MODE" == video && "$FFMPEG_OK" == 1 ]]; then MERGE_ARGS=(--merge-output-format mp4); [[ "$COMPAT" == 1 ]] && SORT_ARGS=(-S 'res,vcodec:h264,acodec:m4a'); fi
  mkdir -p "$CURRENT_TARGET_DIR"; build_net_args; build_extra_args
  if [[ "$PL_FLAG" == --yes-playlist ]]; then OUT_TPL="$CURRENT_TARGET_DIR/%(playlist_title|Playlist)s/%(playlist_index)03d - %(title).120s $TAG_NAME.%(ext)s"; else OUT_TPL="$CURRENT_TARGET_DIR/%(title).120s $TAG_NAME.%(ext)s"; fi
  SRC_ARGS=("$URL"); if [[ "$BATCH_MODE" == 1 ]]; then SRC_ARGS=(-a "$BATCH_FILE"); fi
  IS_YT=0; [[ "$BATCH_MODE" == 1 || "$URL" == *youtube.com* || "$URL" == *youtu.be* || "$URL" == ytsearch* ]] && IS_YT=1
  echo -e "\n${cC}DOWNLOADING // target: $CURRENT_TARGET_DIR${c0}"
  run_yt_pass 1 'Standard engine'
  RC=$?
  if (( RC != 0 )) && [[ "$IS_YT" == 1 ]]; then run_yt_pass 2 'YouTube TV + mweb clients' --extractor-args 'youtube:player_client=tv,mweb'; RC=$?; fi
  if (( RC != 0 )) && [[ "$IS_YT" == 1 ]]; then run_yt_pass 3 'YouTube Android VR client' --extractor-args 'youtube:player_client=android_vr'; RC=$?; fi
  if (( RC != 0 )) && [[ "$IS_YT" == 1 && "$QJS_OK" == 1 ]]; then run_yt_pass 4 'QuickJS JS challenge solver' --no-js-runtimes --js-runtimes quickjs --remote-components ejs:github; RC=$?; fi
  if (( RC != 0 )); then
    echo -e "${cY}Last resort: browser cookies + impersonation.${c0}"
    printf 'Allow yt-dlp to read %s browser cookies? [y/N] ' "$COOKIES_BROWSER"; IFS= read -r yn </dev/tty
    if [[ "$yn" =~ ^[Yy]$ ]]; then
      maybe_close_browser
      run_yt_pass 5 'Browser cookies + impersonation' --cookies-from-browser "$COOKIES_BROWSER" --impersonate "$IMPERSONATE" --extractor-args 'youtube:player_client=tv,web_safari'; RC=$?
    fi
  fi
  if (( RC == 0 )); then log_result OK; echo -e "${cG}[OK] Download completed.${c0}"; notify_done; else log_result FAIL; echo -e "${cR}[X] Download failed or blocked (exit $RC).${c0}"; fi
  pause_enter; [[ "$AUTO_OPEN" == 1 ]] && open_path "$CURRENT_TARGET_DIR"; main_menu
}

run_yt_pass() {
  local pass="$1" label="$2"; shift 2
  local args=("${PL_FLAG:---no-playlist}" "${PL_ITEMS[@]}" -f "$FMT_SEL" "${SORT_ARGS[@]}" "${AUDIO_ARGS[@]}" "${MERGE_ARGS[@]}" "${CLIP_ARGS[@]}" "${YTDLP_EXTRA[@]}" "${NET_ARGS[@]}" "$@" -o "$OUT_TPL" "${SRC_ARGS[@]}")
  echo -e "${cC}[*] PASS $pass: $label${c0}"
  yt-dlp "${args[@]}"; local rc=$?
  [[ $rc -eq 0 ]] || echo -e "${cY}[!] Pass $pass failed (code $rc).${c0}"
  return "$rc"
}

maybe_close_browser() {
  local proc=''
  case "$COOKIES_BROWSER" in chrome|chromium) proc='chrome';; brave) proc='brave';; edge) proc='msedge';; firefox) proc='firefox';; opera) proc='opera';; vivaldi) proc='vivaldi';; esac
  [[ -n "$proc" ]] || return 0
  pgrep -x "$proc" >/dev/null 2>&1 || return 0
  echo -e "${cY}$COOKIES_BROWSER is running; cookie DB may be locked.${c0}"
  printf 'Close browser now? Unsaved tabs may be lost. [y/N] '; IFS= read -r yn </dev/tty
  [[ "$yn" =~ ^[Yy]$ ]] && pkill -TERM -x "$proc" || true
  sleep 2
}

clip_input() {
  [[ "$YTDLP_OK" == 1 && "$FFMPEG_OK" == 1 ]] || { echo 'Clip mode requires yt-dlp and FFmpeg.'; pause_enter; main_menu; return; }
  clear; show_logo; ask_url; [[ -n "$URL" ]] || { main_menu; return; }
  printf 'Start time (e.g. 00:01:30 or 90): '; IFS= read -r T1 </dev/tty
  printf 'End time (e.g. 00:02:45 or 165): '; IFS= read -r T2 </dev/tty
  if ! valid_time "$T1" || ! valid_time "$T2"; then echo 'Invalid time format.'; pause_enter; main_menu; return; fi
  LAST_URL="$URL"; CLIP_ARGS=(--download-sections "*$T1-$T2" --force-keyframes-at-cuts); PL_FLAG=--no-playlist; PL_ITEMS=()
  quality_menu
}

extras() {
  [[ "$YTDLP_OK" == 1 ]] || { echo 'yt-dlp is missing.'; pause_enter; main_menu; return; }
  clear; show_logo; echo '[1] Video Info [2] Subtitles [3] Thumbnail [4] Record Live [0] Back'; printf 'Select: '; IFS= read -r exsel </dev/tty
  [[ "$exsel" == 0 ]] && { main_menu; return; }; ask_url; [[ -n "$URL" ]] || { main_menu; return; }
  LAST_URL="$URL"; LAST_KIND=extra; LAST_MODE=extra; CURRENT_TARGET_DIR="$VIDEO_DIR"; EX_ARGS=()
  case "$exsel" in
    1) EX_ARGS=(--no-playlist --no-warnings --print 'Title    : %(title)s' --print 'Uploader : %(uploader)s' --print 'Duration : %(duration_string)s' --print 'Date     : %(upload_date)s' --print 'Views    : %(view_count)s' --print 'Link     : %(webpage_url)s');;
    2) printf 'Subtitle languages (en.*, en,bn, all) [en.*]: '; IFS= read -r SL </dev/tty; SL=${SL:-en.*}; CURRENT_TARGET_DIR="$VIDEO_DIR/Subtitles"; mkdir -p "$CURRENT_TARGET_DIR"; EX_ARGS=(--no-playlist --skip-download --write-subs --write-auto-subs --sub-langs "$SL" -o "$CURRENT_TARGET_DIR/%(title).120s.%(ext)s"); [[ "$FFMPEG_OK" == 1 ]] && EX_ARGS+=(--convert-subs srt);;
    3) CURRENT_TARGET_DIR="$VIDEO_DIR/Thumbnails"; mkdir -p "$CURRENT_TARGET_DIR"; EX_ARGS=(--no-playlist --skip-download --write-thumbnail -o "$CURRENT_TARGET_DIR/%(title).120s.%(ext)s"); [[ "$FFMPEG_OK" == 1 ]] && EX_ARGS+=(--convert-thumbnails jpg);;
    4) CURRENT_TARGET_DIR="$VIDEO_DIR/Live"; mkdir -p "$CURRENT_TARGET_DIR"; EX_ARGS=(--no-playlist --live-from-start --wait-for-video 30 -f 'bv*+ba/b' -o "$CURRENT_TARGET_DIR/%(title).100s %(upload_date)s.%(ext)s"); [[ "$FFMPEG_OK" == 1 ]] && EX_ARGS+=(--merge-output-format mp4);;
    *) main_menu; return;;
  esac
  run_extra
}

run_extra() {
  build_net_args; yt-dlp "${NET_ARGS[@]}" "${EX_ARGS[@]}" "$LAST_URL"; RC=$?
  if (( RC == 0 )); then log_result OK; [[ "${EXSEL:-1}" == 1 ]] || open_when_done "$CURRENT_TARGET_DIR"; pause_enter; main_menu
  else cancel_handler; fi
}

torrent_input() {
  clear; show_logo; [[ -n "${1:-}" ]] && URL="$1" || { echo 'Use only for content you have the right to download.'; printf 'Magnet / .torrent URL / local file: '; IFS= read -r URL </dev/tty; }
  [[ -n "$URL" ]] || { main_menu; return; }
  if [[ "$ARIA_OK" != 1 ]]; then echo 'aria2c is required. Use Diagnose / Repair.'; pause_enter; main_menu; return; fi
  LAST_URL="$URL"; LAST_KIND=torrent; LAST_MODE=torrent; CURRENT_TARGET_DIR="$TORRENT_DIR"; mkdir -p "$TORRENT_DIR"
  ARIA_ARGS=(--seed-time=0 --bt-max-peers=100 --enable-dht=true --enable-dht6=true --bt-enable-lpd=true --enable-peer-exchange=true --bt-stop-timeout=900 --file-allocation=none --console-log-level=warn --summary-interval=5 -d "$TORRENT_DIR")
  [[ -n "$RATE" ]] && ARIA_ARGS+=(--max-overall-download-limit="$RATE")
  aria2c "${ARIA_ARGS[@]}" "$URL"; RC=$?
  if (( RC == 0 )); then log_result OK; notify_done; else log_result FAIL; fi
  pause_enter; main_menu
}

direct_file_input() {
  clear; show_logo; printf 'Direct URL: '; IFS= read -r URL </dev/tty
  [[ -n "$URL" ]] || { main_menu; return; }
  [[ "$URL" == magnet:* ]] && { torrent_input "$URL"; return; }
  printf 'Custom filename [blank=auto]: '; IFS= read -r FNAME </dev/tty
  LAST_URL="$URL"; LAST_KIND=file; LAST_MODE=file; CURRENT_TARGET_DIR="$FILE_DIR"; mkdir -p "$FILE_DIR"
  direct_file_run
}

direct_file_run() {
  local rc=1 temp_url auto_name; local -a aa
  aa=(-x "$THREADS" -s "$SPLITS" -k 1M -c --max-tries=3 --retry-wait=3 --file-allocation=none --console-log-level=warn --summary-interval=1 --content-disposition-default-utf8=true -U 'Mozilla/5.0 (X11; Linux x86_64)' -d "$FILE_DIR")
  [[ -n "$PROXY" ]] && aa+=(--all-proxy="$PROXY"); [[ -n "$RATE" ]] && aa+=(--max-overall-download-limit="$RATE")
  [[ -n "${FNAME:-}" ]] && aa+=(-o "$FNAME")
  if [[ "$ARIA_OK" == 1 ]]; then aria2c "${aa[@]}" "$LAST_URL"; rc=$?; fi
  temp_url="${LAST_URL%%\?*}"; auto_name="$(basename -- "$temp_url")"; [[ -n "$auto_name" && "$auto_name" != / && "$auto_name" != . ]] || auto_name=ALIF_Download.bin
  if (( rc != 0 )) && [[ "$ARIA_OK" == 1 ]]; then echo 'Retrying with URL-derived filename...'; aa+=(-o "$auto_name"); aria2c "${aa[@]}" "$LAST_URL"; rc=$?; fi
  if (( rc != 0 )); then echo 'aria2c unavailable/failed; using curl resume fallback.'; local -a ca=(-fL -C - --retry 5 --retry-delay 3 -A 'Mozilla/5.0' -o "${FNAME:-$auto_name}"); [[ -n "$PROXY" ]] && ca+=(--proxy "$PROXY"); [[ -n "$RATE" ]] && ca+=(--limit-rate "$RATE"); (cd "$FILE_DIR" && curl "${ca[@]}" "$LAST_URL"); rc=$?; fi
  if (( rc == 0 )); then log_result OK; notify_done; echo 'Download completed.'; else log_result FAIL; echo "Download failed (exit $rc)."; fi
  pause_enter; [[ "$AUTO_OPEN" == 1 ]] && open_path "$FILE_DIR"; main_menu
}

batch_input() {
  clear; show_logo; printf 'Path to URL list (.txt): '; IFS= read -r BATCH_FILE </dev/tty
  [[ -f "$BATCH_FILE" ]] || { echo 'Batch file not found.'; pause_enter; main_menu; return; }
  echo '[M] Media  [F] Files  [B] Back'; printf 'Select: '; IFS= read -r bmode </dev/tty
  case "${bmode,,}" in
    m) [[ "$YTDLP_OK" == 1 ]] || { echo 'yt-dlp missing.'; pause_enter; main_menu; return; }; LAST_URL="$BATCH_FILE"; URL="$BATCH_FILE"; LAST_KIND=media; LAST_MODE=video; BATCH_MODE=1; PL_FLAG=--no-playlist; PL_ITEMS=(); quality_menu;;
    f) LAST_URL="$BATCH_FILE"; LAST_KIND=batchfiles; LAST_MODE=file; CURRENT_TARGET_DIR="$FILE_DIR"; mkdir -p "$FILE_DIR"; if [[ "$ARIA_OK" == 1 ]]; then aria2c -x "$THREADS" -s "$SPLITS" -k 1M -c --max-tries=5 --retry-wait=3 --file-allocation=none --console-log-level=warn -j 3 -i "$BATCH_FILE" -d "$FILE_DIR"; RC=$?; else batch_curl; RC=$?; fi; if (( RC == 0 )); then log_result OK; notify_done; pause_enter; [[ "$AUTO_OPEN" == 1 ]] && open_path "$FILE_DIR"; main_menu; else cancel_handler; fi;;
    *) main_menu;;
  esac
}

batch_curl() {
  local u rc=0; while IFS= read -r u || [[ -n "$u" ]]; do [[ -z "$u" || "$u" == \#* ]] && continue; curl -fL -C - --retry 5 -A 'Mozilla/5.0' -O "$u" || rc=1; done < "$BATCH_FILE"; return "$rc"
}

list_formats() { [[ "$YTDLP_OK" == 1 ]] || { echo 'yt-dlp missing.'; pause_enter; main_menu; return; }; clear; show_logo; ask_url; if [[ -n "$URL" ]]; then build_net_args; yt-dlp "${NET_ARGS[@]}" --no-playlist --list-formats "$URL"; fi; pause_enter; main_menu; }

change_path() {
  clear; show_logo; echo "Current: $MAIN_DIR"; printf 'New path: '; IFS= read -r NP </dev/tty
  [[ -n "$NP" ]] || { main_menu; return; }; NP="${NP/#\~/$HOME}"; OLD_MAIN="$MAIN_DIR"; MAIN_DIR="$NP"
  if ! refresh_dirs; then MAIN_DIR="$OLD_MAIN"; refresh_dirs; echo 'Could not create folder; path unchanged.'; else save_config; echo "Vault updated: $MAIN_DIR"; fi
  pause_enter; main_menu
}

settings() {
  clear; show_logo
  cat <<EOF2
--- ENGINE / NETWORK ---
[1] Save Path .................. $MAIN_DIR
[2] aria2 Threads (1-16) ....... $THREADS
[3] aria2 Splits (1-64) ........ $SPLITS
[4] yt-dlp Fragments (1-32) .... $FRAGMENTS
[5] Proxy ...................... $PROXY
[6] Cookies File ............... $COOKIES
[7] Browser Cookies ............ $COOKIES_BROWSER
[8] Impersonate Target ......... $IMPERSONATE
[9] Rate Limit ................. $RATE
[A] Force IPv4 ................. $FORCE_IPV4
[B] Sleep Between Items ........ $SLEEP
[C] aria2 Turbo for yt-dlp ..... $USE_ARIA_YT
--- MEDIA ---
[D] Compatibility MP4 (H.264) .. $COMPAT
[E] Embed Subtitles ............ $SUBS
[F] Embed Metadata ............. $META
[G] Embed Thumbnail ............ $THUMB
[H] Embed Chapters ............. $CHAPTERS
[I] SponsorBlock Remove ........ $SPONSOR
[J] Download Archive ........... $ARCHIVE
--- BEHAVIOR ---
[K] Open Folder When Done ...... $AUTO_OPEN
[L] Sound Notification ......... $NOTIFY
[M] Auto-Update Daily .......... $AUTO_UPDATE
[O] Update Channel ............. $UPDATE_CHANNEL
[P] Boot Animation ............. $BOOT_ANIM
[R] Reset Defaults              [X] Return
EOF2
  printf 'Select setting: '; IFS= read -r sc </dev/tty
  case "${sc,,}" in
    1) change_path; return;;
    2|3|4|b) case "${sc,,}" in 2) v=THREADS; min=1; max=16;; 3) v=SPLITS; min=1; max=64;; 4) v=FRAGMENTS; min=1; max=32;; b) v=SLEEP; min=0; max=60;; esac; printf 'Value (%s-%s): ' "$min" "$max"; IFS= read -r val </dev/tty; if valid_num "$val" "$min" "$max"; then printf -v "$v" '%s' "$val"; else echo 'Out of range; unchanged.'; fi;;
    5) printf 'Proxy (blank or - clears): '; IFS= read -r PROXY </dev/tty; [[ "$PROXY" == - ]] && PROXY=;;
    6) printf 'Cookies file path (- clears): '; IFS= read -r COOKIES </dev/tty; [[ "$COOKIES" == - ]] && COOKIES=; [[ -n "$COOKIES" && ! -f "$COOKIES" ]] && { echo 'File not found; clearing.'; COOKIES=; };;
    7) printf 'Browser (chrome firefox edge brave opera vivaldi chromium): '; IFS= read -r COOKIES_BROWSER; [[ ' chrome firefox edge brave opera vivaldi chromium ' == *" ${COOKIES_BROWSER,,} "* ]] || { echo 'Unknown browser; reverted to chrome.'; COOKIES_BROWSER=chrome; };;
    8) printf 'Impersonate target (chrome/firefox/safari/edge): '; IFS= read -r IMPERSONATE;;
    9) printf 'Rate limit (e.g. 5M, blank clears): '; IFS= read -r RATE; valid_rate "$RATE" || { echo 'Invalid rate; cleared.'; RATE=; };;
    a|c|d|e|f|g|h|i|j|k|l|m|p) case "${sc,,}" in a) v=FORCE_IPV4;; c) v=USE_ARIA_YT;; d) v=COMPAT;; e) v=SUBS;; f) v=META;; g) v=THUMB;; h) v=CHAPTERS;; i) v=SPONSOR;; j) v=ARCHIVE;; k) v=AUTO_OPEN;; l) v=NOTIFY;; m) v=AUTO_UPDATE;; p) v=BOOT_ANIM;; esac; if [[ "${!v}" == 1 ]]; then printf -v "$v" 0; else printf -v "$v" 1; fi;;
    o) echo '[S]table [N]ightly [M]aster'; IFS= read -r val </dev/tty; case "${val,,}" in s) UPDATE_CHANNEL=stable;; n) UPDATE_CHANNEL=nightly;; m) UPDATE_CHANNEL=master;; *) echo 'Invalid channel.';; esac;;
    r) THREADS=16; SPLITS=16; FRAGMENTS=8; PROXY=; COOKIES=; COOKIES_BROWSER=chrome; IMPERSONATE=chrome; RATE=; FORCE_IPV4=0; SLEEP=0; USE_ARIA_YT=0; COMPAT=1; SUBS=0; META=1; THUMB=1; CHAPTERS=1; SPONSOR=0; ARCHIVE=0; AUTO_OPEN=1; NOTIFY=1; AUTO_UPDATE=1; UPDATE_CHANNEL=nightly; BOOT_ANIM=1;;
    x) main_menu; return;;
    *) echo 'Unknown setting.';;
  esac
  save_config; settings
}

install_pipx_package() {
  local package="$1"; command -v pipx >/dev/null 2>&1 || { echo 'pipx not installed; run full dependency repair.'; return 1; }
  pipx inject yt-dlp "$package" --include-apps || pipx inject yt-dlp "$package"
}

install_quickjs() {
  if command -v qjs >/dev/null 2>&1 && qjs -e '1+1' >/dev/null 2>&1; then echo 'QuickJS already works.'; return 0; fi
  echo 'Installing/building QuickJS...'; install_linux_dependencies; probe_deps_once; [[ "$QJS_OK" == 1 ]]
}

network_test() {
  echo '--- Ping 1.1.1.1 ---'; if command -v ping >/dev/null 2>&1; then ping -c 2 -W 3 1.1.1.1 | tail -n 3; else echo 'ping command missing'; fi
  echo '--- DNS youtube.com ---'; getent ahosts youtube.com | head -n 3 || true
  echo '--- HTTPS youtube.com ---'; curl -sS -o /dev/null --max-time 8 -w 'HTTP code: %{http_code}\n' https://www.youtube.com || true
}

diagnose() {
  while true; do clear; show_logo; probe_deps_once
    echo "yt-dlp: $YTDLP_VER"; echo "aria2c: $ARIA_VER"; echo "ffmpeg: $FFMPEG_VER"; echo "QuickJS: ${QJS_VER:-missing}"; echo "Python: ${PY_CMD:-missing}"; echo "PO-Token server: $(curl -s --max-time 2 http://127.0.0.1:4416/ping >/dev/null && echo running || echo not-detected)"; echo "Free disk: $(df -h "$MAIN_DIR" 2>/dev/null | awk 'NR==2 {print $4}')"; echo "Cookies browser: $COOKIES_BROWSER // Update channel: $UPDATE_CHANNEL"
    echo '[U] Update yt-dlp [W] Install missing tools [P] PO-Token plugin [I] curl_cffi [D] QuickJS [N] Network test [F] Open config [H] Clear history [X] Back'
    printf 'Action: '; IFS= read -r dc </dev/tty
    case "${dc,,}" in
      u) update_ytdlp; probe_deps_once;;
      w) install_linux_dependencies; probe_deps_once;;
      p) install_pipx_package bgutil-ytdlp-pot-provider;;
      i) install_pipx_package curl-cffi;;
      d) install_quickjs; probe_deps_once;;
      n) network_test; pause_enter;;
      f) open_path "$CFG_DIR";;
      h) : > "$LOG_FILE"; echo 'History cleared.'; pause_enter;;
      x) main_menu; return;;
      *) echo 'Unknown action.'; sleep 1;;
    esac
  done
}

update_now() {
  clear; show_logo; update_ytdlp; probe_deps_once; echo "yt-dlp now: $YTDLP_VER"; pause_enter; main_menu
}

show_readme() {
  cat > "$README_FILE" <<'MANUAL'
ALIF CYBER ENGINE - LINUX MINT USER MANUAL
1. Media: YouTube and 1000+ yt-dlp supported websites. Use V for clipboard and ?words for YouTube search.
2. Playlist/channel: choose playlist items such as 1-5,8 or leave blank for all.
3. Direct file: aria2 multi-connection, resume and curl fallback.
4. Batch: one URL per line; media via yt-dlp or files via aria2/curl.
5. Format inspector, clip time-range download, and Extras for info/subtitles/thumbnails/live streams.
6. Torrent: magnet links, .torrent URLs and local .torrent files via aria2.
7. Settings: proxy, cookies, browser, impersonation, rate limit, IPv4, sleep, aria2, media metadata, SponsorBlock, archive, notifications and update channel.
8. Diagnostics: install/update yt-dlp, PO-Token provider, curl_cffi, QuickJS, network test and history cleanup.
Developer: Telegram @Mubtasim_Fuad_Alif
MANUAL
  clear; show_logo; cat "$README_FILE"; pause_enter; main_menu
}

contact_dev() {
  clear; show_logo; echo '[1] Telegram: @Mubtasim_Fuad_Alif'; echo '[2] Facebook'; printf 'Open link: '; IFS= read -r dev_ch </dev/tty
  case "$dev_ch" in 1) open_path 'https://t.me/Mubtasim_Fuad_Alif';; 2) open_path 'https://web.facebook.com/mubtasim.fuad.alif.2027';; esac
  main_menu
}

toggle_lang() { [[ "$UILANG" == EN ]] && UILANG=BN || UILANG=EN; save_config; main_menu; }

main_menu() {
  set_lang; clear; show_logo; build_status
  echo -e "  $S_Y | $S_A\n  $S_F | $S_D"
  echo -e "${cC}+---------------------------------------------------------------------------------------+${c0}"
  echo -e "${cC}| ${cW}                         $MSG_TITLE                         ${cC}|${c0}"
  echo -e "${cC}| [1] Media Download (Video/Audio)       | [6] Change Vault Location               |${c0}"
  echo -e "${cC}| [2] Playlist / Channel Download        | [7] Diagnose / Repair Engine            |${c0}"
  echo -e "${cC}| [3] Direct File (ISO/ZIP/Any)          | [8] View Download History              |${c0}"
  echo -e "${cC}| [4] Batch Download (URL List)          | [9] Open Download Vault                |${c0}"
  echo -e "${cC}| [5] Inspect Available Formats           | [T] Torrent / Magnet Downloader        |${c0}"
  echo -e "${cC}| [K] Clip Download (Time Range)         | [E] Extras (Subs/Thumb/Info/Live)      |${c0}"
  echo -e "${cC}+---------------------------------------------------------------------------------------+${c0}"
  echo -e "${cD}$MSG_S${c0}"
  printf '\n    %s %s@%s:~# ' '[ALIF]' "$(whoami)" "$(hostname -s)"; IFS= read -r ch </dev/tty || ch=0
  case "${ch,,}" in
    1) PL_FLAG=--no-playlist; media_input;; 2) PL_FLAG=--yes-playlist; media_input;; 3) direct_file_input;; 4) batch_input;; 5) list_formats;;
    6) change_path;; 7) diagnose;; 8) touch "$LOG_FILE"; if command -v less >/dev/null; then less "$LOG_FILE"; else cat "$LOG_FILE"; pause_enter; fi; main_menu;;
    9) open_path "$MAIN_DIR"; main_menu;; t) torrent_input;; k) clip_input;; e) extras;; s) settings;; u) update_now;; c) contact_dev;; l) toggle_lang;; r) show_readme;; 0) exit_app;;
    *) echo 'Invalid command token.'; sleep 1; main_menu;;
  esac
}

# Resume menu after a failed/interrupted operation, mirroring Windows handlers.
cancel_handler() {
  log_result FAIL; clear; show_logo; echo 'DOWNLOAD INTERRUPTED OR BLOCKED'; echo "Kind: $LAST_KIND / $LAST_MODE"; echo "URL: $LAST_URL"; echo '[1] Retry / Resume [2] Dashboard [3] History [4] Diagnostics [5] Exit'; printf 'Select: '; IFS= read -r ch </dev/tty
  case "$ch" in 1) case "$LAST_KIND" in file) direct_file_run;; torrent) torrent_input "$LAST_URL";; batchfiles) BATCH_FILE="$LAST_URL"; CURRENT_TARGET_DIR="$FILE_DIR"; if [[ "$ARIA_OK" == 1 ]]; then aria2c -x "$THREADS" -s "$SPLITS" -j 3 -i "$BATCH_FILE" -d "$FILE_DIR"; else batch_curl; fi; RC=$?; (( RC == 0 )) && { log_result OK; pause_enter; main_menu; } || cancel_handler;; media) URL="$LAST_URL"; run_media;; extra) run_extra;; *) main_menu;; esac;; 2) main_menu;; 3) cat "$LOG_FILE"; pause_enter; cancel_handler;; 4) diagnose;; 5) exit_app;; *) cancel_handler;; esac
}

# Linux daily updater and boot screen.
probe_deps_once
if [[ "$AUTO_UPDATE" == 1 && "$YTDLP_OK" == 1 && "$LAST_UPDATE" != "$TODAY" ]]; then
  update_ytdlp >/dev/null 2>&1 || true; LAST_UPDATE="$TODAY"; save_config; probe_deps_once
fi


# START ENGINE
probe_deps
boot_screen
main_menu
