"""Git config manipulation (global/local)."""

from __future__ import annotations

import subprocess
from pathlib import Path

GIT_CREDENTIALS = Path.home() / ".git-credentials"


def _run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def set_global_user(name: str, email: str) -> None:
    _run_git("config", "--global", "user.name", name)
    _run_git("config", "--global", "user.email", email)


def set_local_user(name: str, email: str) -> None:
    _run_git("config", "user.name", name)
    _run_git("config", "user.email", email)


def set_ssh_command(identity_file: str) -> None:
    _run_git(
        "config",
        "--global",
        "core.sshCommand",
        f"ssh -i {identity_file} -o IdentitiesOnly=yes",
    )


def clear_ssh_command() -> None:
    _run_git("config", "--global", "--unset", "core.sshCommand")


def set_credential_store() -> None:
    _run_git("config", "--global", "credential.helper", "store")


def write_git_credentials(user: str, token: str) -> None:
    entry = f"https://{user}:{token}@github.com\n"

    existing = ""
    if GIT_CREDENTIALS.exists():
        existing = GIT_CREDENTIALS.read_text(encoding="utf-8")

    lines = [
        line
        for line in existing.splitlines()
        if not line.startswith("https://") or "github.com" not in line
    ]
    lines.append(entry.strip())

    GIT_CREDENTIALS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    GIT_CREDENTIALS.chmod(0o600)


def apply_session(session: dict) -> None:
    set_global_user(session["git_user"], session["git_email"])

    if session["auth_type"] == "ssh":
        set_ssh_command(session["identity_file"])
    elif session["auth_type"] == "token":
        clear_ssh_command()
        set_credential_store()
        write_git_credentials(session["git_user"], session["token"])
