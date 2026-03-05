"""SSH config manipulation (~/.ssh/config) and key generation."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

SSH_CONFIG = Path.home() / ".ssh" / "config"

_BLOCK_START = "# >>> gms:{name} >>>"
_BLOCK_END = "# <<< gms:{name} <<<"


def _read_ssh_config() -> str:
    if not SSH_CONFIG.exists():
        return ""
    return SSH_CONFIG.read_text(encoding="utf-8")


def _write_ssh_config(content: str) -> None:
    SSH_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    SSH_CONFIG.write_text(content, encoding="utf-8")
    SSH_CONFIG.chmod(0o600)


def _remove_block(content: str, name: str) -> str:
    start = _BLOCK_START.format(name=name)
    end = _BLOCK_END.format(name=name)
    pattern = re.compile(
        rf"^{re.escape(start)}.*?^{re.escape(end)}\n?",
        re.MULTILINE | re.DOTALL,
    )
    return pattern.sub("", content)


def add_host_alias(name: str, host_alias: str, identity_file: str) -> None:
    content = _read_ssh_config()
    content = _remove_block(content, name)

    block = (
        f"{_BLOCK_START.format(name=name)}\n"
        f"Host {host_alias}\n"
        f"    HostName github.com\n"
        f"    User git\n"
        f"    IdentityFile {identity_file}\n"
        f"    IdentitiesOnly yes\n"
        f"{_BLOCK_END.format(name=name)}\n"
    )

    if content and not content.endswith("\n"):
        content += "\n"
    content += block
    _write_ssh_config(content)


def remove_host_alias(name: str) -> None:
    content = _read_ssh_config()
    content = _remove_block(content, name)
    _write_ssh_config(content)


def generate_key(
    filepath: str,
    email: str,
    key_type: str = "ed25519",
    passphrase: str = "",
) -> str:
    """Generate an SSH key pair. Returns the public key content."""
    path = Path(filepath).expanduser()
    if path.exists():
        raise FileExistsError(f"Key already exists: {path}")

    path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ssh-keygen",
        "-t", key_type,
        "-C", email,
        "-f", str(path),
        "-N", passphrase,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ssh-keygen failed: {result.stderr.strip()}")

    pub_path = Path(f"{path}.pub")
    return pub_path.read_text(encoding="utf-8").strip()


def key_exists(filepath: str) -> bool:
    return Path(filepath).expanduser().exists()


def read_public_key(filepath: str) -> str | None:
    pub = Path(filepath).expanduser().with_suffix("")
    pub = Path(f"{pub}.pub")
    if not pub.exists():
        return None
    return pub.read_text(encoding="utf-8").strip()


def copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard if supported."""
    clipboard_commands = [
        ["pbcopy"],  # macOS
        ["wl-copy"],  # Wayland
        ["xclip", "-selection", "clipboard"],  # X11
        ["xsel", "--clipboard", "--input"],  # X11
        ["clip"],  # Windows (Git Bash / WSL environments may expose this)
    ]

    for cmd in clipboard_commands:
        if shutil.which(cmd[0]) is None:
            continue
        result = subprocess.run(
            cmd,
            input=text,
            text=True,
            capture_output=True,
        )
        if result.returncode == 0:
            return True
    return False
