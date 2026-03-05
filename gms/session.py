"""Session add/remove/switch orchestration."""

from __future__ import annotations

from . import config, git, ssh


def add(
    name: str,
    auth_type: str,
    git_user: str,
    git_email: str,
    identity_file: str | None = None,
    token: str | None = None,
) -> None:
    host_alias = f"github-{name}"
    session: dict = {
        "auth_type": auth_type,
        "git_user": git_user,
        "git_email": git_email,
        "host_alias": host_alias,
    }

    if auth_type == "ssh":
        if not identity_file:
            raise ValueError("identity_file is required for SSH sessions")
        session["identity_file"] = identity_file
        ssh.add_host_alias(name, host_alias, identity_file)
    elif auth_type == "token":
        if not token:
            raise ValueError("token is required for token sessions")
        session["token"] = token
    else:
        raise ValueError(f"Unknown auth_type: {auth_type}")

    config.add_session(name, session)


def remove(name: str) -> bool:
    session = config.get_session(name)
    if session is None:
        return False

    if session["auth_type"] == "ssh":
        ssh.remove_host_alias(name)

    return config.remove_session(name)


def switch(name: str) -> bool:
    session = config.get_session(name)
    if session is None:
        return False

    git.apply_session(session)

    if session["auth_type"] == "ssh":
        ssh.add_host_alias(name, session["host_alias"], session["identity_file"])

    config.set_active_session(name)
    return True


def current() -> tuple[str | None, dict | None]:
    return config.get_active_session()


def list_all() -> dict:
    return config.list_sessions()
