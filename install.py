#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mido — cross-platform automatic installer (Linux + Windows).

One file, standard library only. It does the whole setup a non-technical
user would otherwise do by hand:

  1. checks Python 3.10+ (and installs the system packages it can),
  2. clones the Mido project repository,
  3. creates a virtual environment and installs requirements.txt,
  4. runs the interactive Telegram setup (mido_setup.py setup),
  5. installs autostart (systemd user service on Linux, Startup folder on
     Windows) so the bot survives reboots,
  6. verifies everything with mido_setup.py check.

Usage:
    python3 install.py                     # full install (Linux/macOS)
    python install.py                      # full install (Windows)
    python3 install.py --dir ~/my-bot      # install somewhere else
    python3 install.py --update            # git pull + deps + check
    python3 install.py --check             # diagnostics only
    python3 install.py --start             # run the bot in the foreground
    python3 install.py --setup             # (re)run the Telegram setup

The project repository is private, so cloning it needs read access. If the
anonymous clone fails, the installer asks for a GitHub token (Contents: Read
on ipmoonml-cmd/mido) or reads MIDO_GITHUB_TOKEN / GH_TOKEN. The token is
never written to disk or into the git remote URL — it is handed to git
through a temporary GIT_ASKPASS helper that is deleted right after the clone.
Nothing is ever deleted: existing sessions, databases and .env files are
kept (.env gets a timestamped backup before it is rewritten by setup).
"""

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

MIN_PYTHON = (3, 10)
REPO_URL = "https://github.com/ipmoonml-cmd/mido.git"
BRANCH = "main"
INSTALLER_REPO_RAW = "https://raw.githubusercontent.com/ipmoonml-cmd/mido/main"


def log(msg):
    print(f"\n=== {msg} ===")


def info(msg):
    print(f"  [i] {msg}")


def ok(msg):
    print(f"  [✓] {msg}")


def warn(msg):
    print(f"  [!] {msg}")


def fail(msg):
    print(f"  [x] {msg}")
    raise SystemExit(1)


def run(cmd, cwd=None, env=None, check=True):
    """Run a command, streaming its output. Returns the exit code."""
    print("  $ " + " ".join(str(c) for c in cmd))
    merged_env = dict(os.environ)
    if env:
        merged_env.update(env)
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=merged_env)
    if check and proc.returncode != 0:
        fail(f"command failed (exit {proc.returncode}): {' '.join(map(str, cmd))}")
    return proc.returncode


def have(cmd):
    return shutil.which(cmd) is not None


# --------------------------------------------------------------------------
# system packages
# --------------------------------------------------------------------------

def install_system_packages_linux():
    """Best-effort install of git, ffmpeg and ImageMagick. Never fatal."""
    if os.geteuid() == 0:
        sudo = []
    elif have("sudo"):
        sudo = ["sudo"]
    else:
        warn("no sudo and not root — skipping system packages "
             "(install git, ffmpeg and imagemagick yourself)")
        return
    pkgs_apt = ["git", "python3", "python3-venv", "python3-pip",
                "ffmpeg", "imagemagick", "libmagickwand-dev"]
    pkgs_dnf = ["git", "python3", "ffmpeg", "ImageMagick"]
    pkgs_pacman = ["git", "python", "ffmpeg", "imagemagick"]
    pkgs_zypper = ["git", "python3", "ffmpeg", "ImageMagick"]
    pkgs_apk = ["git", "python3", "py3-pip", "ffmpeg", "imagemagick"]
    managers = [
        ("apt-get", ["update"], ["install", "-y"] + pkgs_apt),
        ("dnf", [], ["install", "-y"] + pkgs_dnf),
        ("yum", [], ["install", "-y"] + pkgs_dnf),
        ("pacman", ["-Sy"], ["-S", "--noconfirm"] + pkgs_pacman),
        ("zypper", ["--non-interactive", "refresh"],
         ["--non-interactive", "install"] + pkgs_zypper),
        ("apk", ["update"], ["add"] + pkgs_apk),
    ]
    for mgr, update_args, install_args in managers:
        if not have(mgr):
            continue
        info(f"installing system packages with {mgr} ...")
        if update_args:
            run(sudo + [mgr] + update_args, check=False)
        code = run(sudo + [mgr] + install_args, check=False)
        if code == 0:
            ok("system packages installed")
        else:
            warn(f"{mgr} exited {code} — continuing anyway")
        return
    warn("no supported package manager found — install git, ffmpeg and "
         "imagemagick yourself, then re-run this installer")


def install_system_packages_windows():
    """Best-effort winget install of Git, Python, ffmpeg, ImageMagick."""
    if not have("winget"):
        warn("winget not found — install Git and Python 3.12+ yourself, "
             "then re-run this installer")
        return
    for pkg in ("Git.Git", "Python.Python.3.12", "Gyan.FFmpeg",
                "ImageMagick.ImageMagick"):
        info(f"winget: {pkg} ...")
        run(["winget", "install", "--id", pkg, "-e", "--silent",
             "--accept-source-agreements", "--accept-package-agreements"],
            check=False)
    ok("winget packages requested (restart the terminal if python/git "
       "are still not on PATH)")


# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

class AskPass:
    """Temporary GIT_ASKPASS helper so the token never touches the URL."""

    def __init__(self, token):
        self.path = None
        self.token = token

    def __enter__(self):
        fd, self.path = tempfile.mkstemp(prefix="mido-askpass-",
                                         suffix=".bat" if os.name == "nt"
                                         else ".sh")
        if os.name == "nt":
            os.write(fd, f"@echo {self.token}\r\n".encode())
        else:
            os.write(fd, f"#!/bin/sh\necho '{self.token}'\n".encode())
            os.fchmod(fd, stat.S_IRWXU)
        os.close(fd)
        return self.path

    def __exit__(self, *exc):
        try:
            os.unlink(self.path)
        except OSError:
            pass


def clone_or_update(target, token):
    """Clone the project (or pull when it is already a checkout)."""
    if (target / ".git").exists():
        info(f"project already present at {target} — pulling latest ...")
        env = dict(os.environ)
        if token:
            with AskPass(token) as askpass:
                env["GIT_ASKPASS"] = askpass
                run(["git", "-C", str(target), "pull", "--ff-only"],
                    env=env)
        else:
            run(["git", "-C", str(target), "pull", "--ff-only"])
        ok("updated")
        return
    if target.exists() and any(target.iterdir()):
        fail(f"{target} exists and is not empty (and is not a git checkout) "
             "— move it aside or pass --dir somewhere else")
    target.parent.mkdir(parents=True, exist_ok=True)
    info(f"cloning {REPO_URL} (branch {BRANCH}) ...")
    code = run(["git", "clone", "--branch", BRANCH, REPO_URL, str(target)],
               check=False)
    if code != 0:
        if not token:
            warn("anonymous clone failed — the repository is private, "
                 "a GitHub token is needed")
            token = ask_token()
        if token:
            with AskPass(token) as askpass:
                env = {"GIT_ASKPASS": askpass}
                code = run(["git", "clone", "--branch", BRANCH, REPO_URL,
                            str(target)], env=env, check=False)
        if code != 0:
            fail("clone failed — check the token / network and retry")
    ok("cloned")


def ask_token():
    token = os.environ.get("MIDO_GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    print("\n  Create a token at https://github.com/settings/tokens")
    print("  (classic token, scope: repo — read-only is enough).")
    print("  It is used only for this clone and is never saved.")
    try:
        import getpass
        token = getpass.getpass("  GitHub token (empty to skip): ").strip()
    except (EOFError, KeyboardInterrupt):
        token = ""
    return token or None


# --------------------------------------------------------------------------
# python environment
# --------------------------------------------------------------------------

def venv_python(target):
    if os.name == "nt":
        return target / ".venv" / "Scripts" / "python.exe"
    return target / ".venv" / "bin" / "python"


def ensure_venv(target):
    venv = venv_python(target)
    if venv.exists():
        ok(f"virtual environment already exists: {venv}")
        return venv
    info("creating virtual environment (.venv) ...")
    run([sys.executable, "-m", "venv", str(target / ".venv")])
    ok("venv created")
    return venv


def install_requirements(target, venv):
    info("installing requirements.txt ...")
    run([str(venv), "-m", "pip", "install", "--upgrade", "pip"], check=False)
    run([str(venv), "-m", "pip", "install", "-r",
         str(target / "requirements.txt")])
    ok("requirements installed")


# --------------------------------------------------------------------------
# setup / autostart / check
# --------------------------------------------------------------------------

def run_setup(target, venv):
    info("starting the interactive Telegram setup ...")
    print("  (API_ID / API_HASH from my.telegram.org, then the login code)")
    run([str(venv), "mido_setup.py", "setup"], cwd=target)


def install_autostart_linux(target, venv):
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    unit = unit_dir / "mido.service"
    unit.write_text(textwrap.dedent(f"""\
        [Unit]
        Description=Mido userbot
        After=network-online.target
        Wants=network-online.target

        [Service]
        Type=simple
        WorkingDirectory={target}
        ExecStart={venv} -m zira
        Restart=always
        RestartSec=10

        [Install]
        WantedBy=default.target
        """), encoding="utf-8")
    ok(f"systemd user service written: {unit}")
    for cmd in (["systemctl", "--user", "daemon-reload"],
                ["systemctl", "--user", "enable", "mido"],
                ["systemctl", "--user", "restart", "mido"]):
        code = run(cmd, check=False)
        if code != 0:
            warn("systemctl failed — start the bot by hand: "
                 f"{venv} -m zira (from {target})")
            return
    ok("mido service enabled and started "
       "(logs: journalctl --user -u mido -f)")


def install_autostart_windows(target, venv):
    startup = (Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows"
               / "Start Menu" / "Programs" / "Startup")
    bat = startup / "Mido.bat"
    try:
        startup.mkdir(parents=True, exist_ok=True)
        bat.write_text(f'@echo off\r\ncd /d "{target}"\r\n'
                       f'"{venv}" -m zira\r\n', encoding="utf-8")
        ok(f"autostart installed: {bat}")
    except OSError as e:
        warn(f"could not install autostart: {e}")
    # also drop a double-click starter next to the project
    starter = target / "Mido-Start.cmd"
    if not starter.exists():
        starter.write_text(
            '@echo off\r\ncd /d "%~dp0"\r\n'
            f'"{venv}" -m zira\r\npause\r\n', encoding="utf-8")
        info(f"starter written: {starter}")


def run_check(target, venv):
    info("verifying the installation ...")
    code = run([str(venv), "mido_setup.py", "check"], cwd=target,
               check=False)
    if code == 0:
        ok("check passed")
    else:
        warn("check reported problems — see the output above")


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main(argv=None):
    global BRANCH
    parser = argparse.ArgumentParser(
        description="Mido automatic installer (Linux + Windows)")
    parser.add_argument("--dir", default=None,
                        help="install directory (default: ~/Mido)")
    parser.add_argument("--token", default=None,
                        help="GitHub token for the private repo "
                             "(or MIDO_GITHUB_TOKEN env)")
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--no-service", action="store_true",
                        help="skip autostart installation")
    parser.add_argument("--no-system-packages", action="store_true",
                        help="skip system package installation")
    parser.add_argument("--update", action="store_true",
                        help="pull latest code + reinstall deps + check")
    parser.add_argument("--setup", action="store_true",
                        help="only (re)run the Telegram setup")
    parser.add_argument("--check", action="store_true",
                        help="only run diagnostics")
    parser.add_argument("--start", action="store_true",
                        help="only run the bot in the foreground")
    args = parser.parse_args(argv)

    BRANCH = args.branch
    is_windows = os.name == "nt"
    default_dir = (Path.home() / "Mido")
    target = Path(args.dir).expanduser() if args.dir else default_dir

    if sys.version_info < MIN_PYTHON:
        fail(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required "
             f"(you have {platform.python_version()})")

    print("Mido — automatic installer")
    print(f"  target: {target}")
    print(f"  python: {sys.executable} ({platform.python_version()})")
    print(f"  system: {platform.system()} {platform.release()}")

    token = args.token or os.environ.get("MIDO_GITHUB_TOKEN") \
        or os.environ.get("GH_TOKEN")

    venv = venv_python(target)

    if args.check:
        run_check(target, venv)
        return 0
    if args.start:
        run([str(venv), "-m", "zira"], cwd=target)
        return 0
    if args.setup:
        run_setup(target, venv)
        run_check(target, venv)
        return 0

    log("1/6 system packages")
    if not args.no_system_packages:
        if is_windows:
            install_system_packages_windows()
        else:
            install_system_packages_linux()

    log("2/6 project code")
    clone_or_update(target, token)

    log("3/6 virtual environment")
    venv = ensure_venv(target)

    log("4/6 Python dependencies")
    install_requirements(target, venv)

    log("5/6 Telegram setup")
    env_file = target / ".env"
    if env_file.exists():
        answer = input("  .env already exists — run the setup again? [y/N] "
                       ).strip().lower()
        if answer in ("y", "yes"):
            run_setup(target, venv)
        else:
            info("keeping the existing .env")
    else:
        run_setup(target, venv)

    log("6/6 autostart + verification")
    if not args.no_service:
        if is_windows:
            install_autostart_windows(target, venv)
        else:
            install_autostart_linux(target, venv)
    run_check(target, venv)

    print("\nDone! The bot should now be running.")
    if is_windows:
        print("  Start it later with: Mido-Start.cmd (in the project folder)")
    else:
        print("  Logs:  journalctl --user -u mido -f")
        print("  Stop:  systemctl --user stop mido")
        print("  Start: systemctl --user start mido")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
