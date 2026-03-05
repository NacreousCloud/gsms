from click.testing import CliRunner

from gms.cli import cli


def test_keygen_generates_without_prompt_and_copies(monkeypatch):
    monkeypatch.setattr(
        "gms.config.get_session",
        lambda name: {
            "auth_type": "ssh",
            "git_email": "dev@example.com",
            "identity_file": "~/.ssh/id_ed25519_work",
        },
    )
    monkeypatch.setattr("gms.ssh.key_exists", lambda path: False)

    captured = {}

    def _generate_key(filepath, email, key_type="ed25519", passphrase=""):
        captured["filepath"] = filepath
        captured["email"] = email
        captured["key_type"] = key_type
        captured["passphrase"] = passphrase
        return "ssh-ed25519 AAAATESTKEY dev@example.com"

    monkeypatch.setattr("gms.ssh.generate_key", _generate_key)
    monkeypatch.setattr("gms.ssh.copy_to_clipboard", lambda text: True)

    runner = CliRunner()
    result = runner.invoke(cli, ["keygen", "work"])

    assert result.exit_code == 0
    assert captured["passphrase"] == ""
    assert "SSH key generated:" in result.output
    assert "Public key copied to clipboard." in result.output
    assert "Register key at: https://github.com/settings/keys" in result.output


def test_keygen_existing_key_prints_and_returns(monkeypatch):
    monkeypatch.setattr(
        "gms.config.get_session",
        lambda name: {
            "auth_type": "ssh",
            "git_email": "dev@example.com",
            "identity_file": "~/.ssh/id_ed25519_work",
        },
    )
    monkeypatch.setattr("gms.ssh.key_exists", lambda path: True)
    monkeypatch.setattr("gms.ssh.read_public_key", lambda path: "ssh-ed25519 AAAAEXISTING dev@example.com")
    monkeypatch.setattr("gms.ssh.copy_to_clipboard", lambda text: True)

    runner = CliRunner()
    result = runner.invoke(cli, ["keygen", "work"])

    assert result.exit_code == 0
    assert "Key already exists:" in result.output
    assert "Public key copied to clipboard." in result.output
    assert "Public key:" in result.output
    assert "Register key at: https://github.com/settings/keys" in result.output


def test_keygen_without_session_requires_email(monkeypatch):
    monkeypatch.setattr("gms.config.get_session", lambda name: None)

    runner = CliRunner()
    result = runner.invoke(cli, ["keygen", "personal"])

    assert result.exit_code == 1
    assert "Session 'personal' not found. Use --email to generate a key first" in result.output


def test_keygen_without_session_works_with_email(monkeypatch):
    monkeypatch.setattr("gms.config.get_session", lambda name: None)
    monkeypatch.setattr("gms.ssh.key_exists", lambda path: False)
    monkeypatch.setattr("gms.ssh.copy_to_clipboard", lambda text: False)

    captured = {}

    def _generate_key(filepath, email, key_type="ed25519", passphrase=""):
        captured["filepath"] = filepath
        captured["email"] = email
        captured["key_type"] = key_type
        captured["passphrase"] = passphrase
        return "ssh-ed25519 AAAANEWKEY dev@example.com"

    monkeypatch.setattr("gms.ssh.generate_key", _generate_key)

    runner = CliRunner()
    result = runner.invoke(cli, ["keygen", "personal", "--email", "dev@example.com"])

    assert result.exit_code == 0
    assert captured["email"] == "dev@example.com"
    assert captured["filepath"].endswith("/.ssh/id_ed25519_personal")
    assert "SSH key generated:" in result.output
    assert "Register key at: https://github.com/settings/keys" in result.output
