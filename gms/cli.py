"""CLI entrypoint using click."""

from __future__ import annotations

import os

import click

from . import autodetect, session, ssh


@click.group()
def cli() -> None:
    """GSMS - Git Simple Multi-Session: manage multiple GitHub accounts."""


@cli.command()
@click.argument("name")
def add(name: str) -> None:
    """Add a new session interactively."""
    from . import config

    if config.get_session(name):
        click.echo(f"Session '{name}' already exists.")
        raise SystemExit(1)

    auth_type = click.prompt(
        "Auth type",
        type=click.Choice(["ssh", "token"], case_sensitive=False),
    )

    git_user = click.prompt("Git user name")
    git_email = click.prompt("Git email")

    identity_file = None
    token = None

    if auth_type == "ssh":
        identity_file = click.prompt(
            "SSH identity file path",
            default=f"~/.ssh/id_ed25519_{name}",
        )
        identity_file = os.path.expanduser(identity_file)

        if not ssh.key_exists(identity_file):
            if click.confirm(f"Key '{identity_file}' not found. Generate new SSH key?", default=True):
                passphrase = click.prompt("Key passphrase (empty for none)", default="", show_default=False)
                try:
                    pub_key = ssh.generate_key(identity_file, git_email, passphrase=passphrase)
                    click.echo(f"SSH key generated: {identity_file}")
                    click.echo(f"Public key:\n  {pub_key}")
                    click.echo("Add this public key to your GitHub account → Settings → SSH keys")
                except (RuntimeError, FileExistsError) as e:
                    click.echo(f"Key generation failed: {e}")
                    raise SystemExit(1)
    else:
        token = click.prompt("GitHub PAT token", hide_input=True)

    try:
        session.add(
            name=name,
            auth_type=auth_type,
            git_user=git_user,
            git_email=git_email,
            identity_file=identity_file,
            token=token,
        )
    except ValueError as e:
        click.echo(f"Error: {e}")
        raise SystemExit(1)

    click.echo(f"Session '{name}' added.")
    if auth_type == "ssh":
        click.echo(f"  SSH host alias: github-{name}")
        click.echo(f"  Use remote URL: git@github-{name}:<org>/<repo>.git")


@cli.command()
@click.argument("name")
def remove(name: str) -> None:
    """Remove a session."""
    if session.remove(name):
        click.echo(f"Session '{name}' removed.")
    else:
        click.echo(f"Session '{name}' not found.")
        raise SystemExit(1)


@cli.command(name="list")
def list_sessions() -> None:
    """List all registered sessions."""
    from . import config

    sessions = session.list_all()
    active = config.load_config().get("active_session")

    if not sessions:
        click.echo("No sessions registered. Use 'gsms add <name>' to add one.")
        return

    for name, data in sessions.items():
        marker = " *" if name == active else ""
        auth = data["auth_type"]
        email = data["git_email"]
        click.echo(f"  {name}{marker}  ({auth}) {email}")


@cli.command()
@click.argument("name")
@click.option("--quiet", "-q", is_flag=True, help="Suppress output.")
def use(name: str, quiet: bool) -> None:
    """Switch to a session."""
    if session.switch(name):
        if not quiet:
            click.echo(f"Switched to session '{name}'.")
    else:
        if not quiet:
            click.echo(f"Session '{name}' not found.")
        raise SystemExit(1)


@cli.command()
def current() -> None:
    """Show the current active session."""
    name, data = session.current()
    if name is None:
        click.echo("No active session.")
        return
    click.echo(f"Active session: {name}")
    click.echo(f"  User:  {data['git_user']}")
    click.echo(f"  Email: {data['git_email']}")
    click.echo(f"  Auth:  {data['auth_type']}")


@cli.command()
@click.argument("session_name", required=False)
def init(session_name: str | None) -> None:
    """Create .gmsconfig in the current directory for auto-detection."""
    from . import config

    if session_name is None:
        name, _ = session.current()
        if name is None:
            click.echo("No active session. Specify a session name: gsms init <name>")
            raise SystemExit(1)
        session_name = name

    if not config.get_session(session_name):
        click.echo(f"Session '{session_name}' not found.")
        raise SystemExit(1)

    path = autodetect.init_gmsconfig(session_name)
    click.echo(f"Created {path} (session: {session_name})")


@cli.command()
@click.option(
    "--shell",
    type=click.Choice(["bash", "zsh"]),
    default=None,
    help="Shell type (auto-detected if omitted).",
)
def hook(shell: str | None) -> None:
    """Print shell hook script for auto-detection.

    Usage: eval "$(gsms hook)"
    """
    if shell is None:
        current_shell = os.environ.get("SHELL", "")
        shell = "zsh" if "zsh" in current_shell else "bash"

    click.echo(autodetect.get_hook_script(shell))


@cli.command()
@click.argument("name")
@click.option("--type", "key_type", default="ed25519", show_default=True,
              type=click.Choice(["ed25519", "rsa"]), help="Key algorithm.")
@click.option("--path", "key_path", default=None, help="Custom key file path.")
@click.option(
    "--email",
    "git_email",
    default=None,
    help="Email for SSH key comment. Required if session is missing.",
)
@click.option(
    "--passphrase",
    default="",
    show_default=False,
    hide_input=True,
    help="Private key passphrase. Empty by default for non-interactive key generation.",
)
@click.option(
    "--copy/--no-copy",
    "copy_to_clipboard",
    default=True,
    show_default=True,
    help="Copy public key to clipboard automatically.",
)
@click.option(
    "--print-public-key/--no-print-public-key",
    default=True,
    show_default=True,
    help="Print public key text in terminal.",
)
def keygen(
    name: str,
    key_type: str,
    key_path: str | None,
    git_email: str | None,
    passphrase: str,
    copy_to_clipboard: bool,
    print_public_key: bool,
) -> None:
    """Generate a new SSH key for a session."""
    from . import config

    github_ssh_settings_url = "https://github.com/settings/keys"
    sess = config.get_session(name)
    if sess is not None and sess["auth_type"] != "ssh":
        click.echo(f"Session '{name}' is a token session, not SSH.")
        raise SystemExit(1)

    if sess is not None and git_email is None:
        git_email = sess["git_email"]

    if git_email is None:
        click.echo(
            f"Session '{name}' not found. Use --email to generate a key first, "
            f"then register session with 'gsms add {name}'."
        )
        raise SystemExit(1)

    filepath = key_path or (sess.get("identity_file") if sess is not None else None) or f"~/.ssh/id_{key_type}_{name}"
    filepath = os.path.expanduser(filepath)

    if ssh.key_exists(filepath):
        pub = ssh.read_public_key(filepath)
        click.echo(f"Key already exists: {filepath}")
        if pub and copy_to_clipboard and ssh.copy_to_clipboard(pub):
            click.echo("Public key copied to clipboard.")
        if pub and print_public_key:
            click.echo(f"Public key:\n  {pub}")
        click.echo(f"Register key at: {github_ssh_settings_url}")
        return

    try:
        pub_key = ssh.generate_key(filepath, git_email, key_type=key_type, passphrase=passphrase)
    except (RuntimeError, FileExistsError) as e:
        click.echo(f"Error: {e}")
        raise SystemExit(1)

    click.echo(f"SSH key generated: {filepath}")
    if copy_to_clipboard and ssh.copy_to_clipboard(pub_key):
        click.echo("Public key copied to clipboard.")
    if print_public_key:
        click.echo(f"Public key:\n  {pub_key}")
    click.echo(f"Register key at: {github_ssh_settings_url}")
