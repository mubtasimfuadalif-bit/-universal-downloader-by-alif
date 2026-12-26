import os
import sys
import platform
import subprocess
import urllib.request
import shutil
from pathlib import Path

BASE_URL = "https://github.com/mubtasimfuadalif-bit/-universal-downloader-by-alif/raw/refs/heads/main"
BAT_URL = f"{BASE_URL}/ALIF.bat"
TERMUX_SH_URL = f"{BASE_URL}/ALIF.sh"
LINUX_SH_URL = f"{BASE_URL}/ALIF-Linux.sh"
LINUX_INSTALLER_URL = f"{BASE_URL}/install-linux.sh"
VERSION_URL = f"{BASE_URL}/version.txt"
ICON_URL = f"{BASE_URL}/ALIF.ico"


def run_cmd(cmd, check=False):
    print(f"[*] Executing: {cmd}")
    try:
        return subprocess.run(cmd, shell=True, check=check)
    except Exception as exc:
        print(f"[!] Error executing: {exc}")
        if check:
            raise
        return None


def download_file(url, filename):
    print(f"[*] Downloading {filename}...")
    try:
        urllib.request.urlretrieve(url, filename)
        print(f"[+] {filename} downloaded successfully.")
        return True
    except Exception as exc:
        print(f"[!] Download failed: {exc}")
        return False


def install_windows():
    print("\n[+] Windows detected. Starting setup...")
    run_cmd("winget install -e --id yt-dlp.yt-dlp --silent --accept-source-agreements --accept-package-agreements")
    run_cmd("winget install -e --id aria2.aria2 --silent --accept-source-agreements --accept-package-agreements")
    run_cmd("winget install -e --id Gyan.FFmpeg --silent --accept-source-agreements --accept-package-agreements")
    if not download_file(BAT_URL, "ALIF_CYBER.bat"):
        sys.exit("[!] Failed to download the Windows main script.")

    icon_path = os.path.abspath("ALIF.ico")
    has_icon = download_file(ICON_URL, icon_path)
    target_path = os.path.abspath("ALIF_CYBER.bat")
    desktop_script = r'''
$WshShell = New-Object -ComObject WScript.Shell
$DesktopPath = [Environment]::GetFolderPath('Desktop')
$Shortcut = $WshShell.CreateShortcut("$DesktopPath\ALIF CYBER.lnk")
$Shortcut.TargetPath = "''' + target_path + r'''"
$Shortcut.WorkingDirectory = "''' + os.path.dirname(target_path) + r'''"
'''
    if has_icon:
        desktop_script += '$Shortcut.IconLocation = "' + icon_path + '"\n'
    desktop_script += "$Shortcut.Save()\n"
    temp_ps1 = os.path.join(os.environ.get("TEMP", "."), "create_alif_shortcut.ps1")
    with open(temp_ps1, "w", encoding="utf-8") as handle:
        handle.write(desktop_script)
    run_cmd(f'powershell -ExecutionPolicy Bypass -File "{temp_ps1}"')
    if os.path.exists(temp_ps1):
        os.remove(temp_ps1)
    print("\n[+] Setup complete. Check your Desktop for ALIF CYBER.")


def install_termux():
    print("\n[+] Android / Termux detected. Starting setup...")
    run_cmd("pkg update -y")
    run_cmd("pkg install yt-dlp aria2 ffmpeg python quickjs-ng termux-api -y")
    script_path = os.path.join(os.path.expanduser("~"), "alif.sh")
    if not download_file(TERMUX_SH_URL, script_path):
        sys.exit("[!] Failed to download the Termux main script.")
    run_cmd(f"sed -i 's/\\r$//' {script_path!r}")
    run_cmd(f"chmod +x {script_path!r}")

    prefix = os.environ.get("PREFIX", "/data/data/com.termux/files/usr")
    wrapper_path = os.path.join(prefix, "bin", "alif")
    with open(wrapper_path, "w", encoding="utf-8") as handle:
        handle.write("#!/data/data/com.termux/files/usr/bin/bash\n")
        handle.write('if [ -f "$HOME/alif.sh" ]; then\n')
        handle.write('  sed -i "s/\\r$//" "$HOME/alif.sh"\n')
        handle.write("fi\n")
        handle.write('bash "$HOME/alif.sh" "$@"\n')
    run_cmd(f"chmod +x {wrapper_path!r}")

    shortcut_dir = os.path.expanduser("~/.shortcuts")
    os.makedirs(shortcut_dir, exist_ok=True)
    shortcut = os.path.join(shortcut_dir, "alif.sh")
    shutil.copy2(script_path, shortcut)
    run_cmd(f"chmod +x {shortcut!r}")
    print("\n[+] Setup complete. Open Termux and type: alif")


def install_linux():
    print("\n[+] Linux Mint / Ubuntu-based Linux detected. Starting setup...")
    work_dir = Path.home() / ".cache" / "alif-bootstrap"
    work_dir.mkdir(parents=True, exist_ok=True)
    script_path = work_dir / "ALIF.sh"
    installer_path = work_dir / "install-linux.sh"
    version_path = work_dir / "version.txt"

    if not download_file(LINUX_SH_URL, str(script_path)):
        sys.exit("[!] Failed to download the Linux main script.")
    if not download_file(LINUX_INSTALLER_URL, str(installer_path)):
        sys.exit("[!] Failed to download the Linux installer.")
    download_file(VERSION_URL, str(version_path))

    try:
        subprocess.run(["bash", str(installer_path)], cwd=str(work_dir), check=True)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"[!] Linux installation failed (exit code {exc.returncode}).")


if __name__ == "__main__":
    os.system("cls" if os.name == "nt" else "clear")
    print("==================================================")
    print("        ALIF CYBER ENGINE - MASTER INSTALLER      ")
    print("==================================================")
    system = platform.system()
    if system == "Windows":
        install_windows()
    elif system == "Android" or "com.termux" in os.environ.get("PREFIX", ""):
        install_termux()
    elif system == "Linux":
        install_linux()
    else:
        sys.exit(f"[!] Unsupported OS: {system}")
