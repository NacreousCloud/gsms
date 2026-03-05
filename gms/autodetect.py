"""Directory-based automatic session detection (shell hook)."""

from __future__ import annotations

from pathlib import Path

GMSCONFIG_FILE = ".gmsconfig"

SHELL_HOOK = r'''
# Git Multi-Session auto-detect hook
gms_auto() {
    if [ -f .gmsconfig ]; then
        gsms use "$(cat .gmsconfig)" --quiet 2>/dev/null
    fi
}

# Override cd to trigger auto-detect
gms_cd() {
    builtin cd "$@" && gms_auto
}
alias cd='gms_cd'

# Also run on shell startup for the initial directory
gms_auto
'''

ZSH_HOOK = r'''
# Git Multi-Session auto-detect hook (zsh)
gms_auto() {
    if [[ -f .gmsconfig ]]; then
        gsms use "$(cat .gmsconfig)" --quiet 2>/dev/null
    fi
}

autoload -U add-zsh-hook
add-zsh-hook chpwd gms_auto

# Also run on shell startup for the initial directory
gms_auto
'''


def init_gmsconfig(session_name: str, directory: Path | None = None) -> Path:
    target = (directory or Path.cwd()) / GMSCONFIG_FILE
    target.write_text(session_name + "\n", encoding="utf-8")
    return target


def read_gmsconfig(directory: Path | None = None) -> str | None:
    target = (directory or Path.cwd()) / GMSCONFIG_FILE
    if not target.exists():
        return None
    return target.read_text(encoding="utf-8").strip()


def get_hook_script(shell: str = "bash") -> str:
    if shell == "zsh":
        return ZSH_HOOK.strip()
    return SHELL_HOOK.strip()
