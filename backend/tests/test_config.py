import pytest

from app.config import load_ors_api_key


@pytest.fixture
def secrets(tmp_path, monkeypatch):
    path = tmp_path / "secrets.env"
    monkeypatch.setenv("RENTAL_SECRETS_FILE", str(path))
    monkeypatch.delenv("ORS_API_KEY", raising=False)
    return path


def test_env_var_wins_over_file(secrets, monkeypatch):
    secrets.write_text("ORS_API_KEY=from-file\n")
    monkeypatch.setenv("ORS_API_KEY", "from-env")

    assert load_ors_api_key() == "from-env"


def test_file_used_when_env_blank(secrets, monkeypatch):
    secrets.write_text("ORS_API_KEY=from-file\n")
    monkeypatch.setenv("ORS_API_KEY", "   ")

    assert load_ors_api_key() == "from-file"


def test_file_used_when_env_absent(secrets):
    secrets.write_text("ORS_API_KEY=from-file\n")

    assert load_ors_api_key() == "from-file"


def test_missing_file_returns_none(secrets):
    assert load_ors_api_key() is None


def test_comments_blanks_other_keys_and_export(secrets):
    secrets.write_text("# note\n\nOTHER=1\nexport ORS_API_KEY=abc\n")

    assert load_ors_api_key() == "abc"


@pytest.mark.parametrize("raw", ['"abc"', "'abc'"])
def test_quoted_values(secrets, raw):
    secrets.write_text(f"ORS_API_KEY={raw}\n")

    assert load_ors_api_key() == "abc"


def test_empty_value_returns_none(secrets):
    secrets.write_text("ORS_API_KEY=\n")

    assert load_ors_api_key() is None


def test_other_keys_only_returns_none(secrets):
    secrets.write_text("OTHER=1\n")

    assert load_ors_api_key() is None


@pytest.mark.parametrize("bad_key", ["abc”", "café-key", "abc\tdef"])
def test_non_ascii_or_control_key_in_file_is_ignored(secrets, caplog, bad_key):
    secrets.write_text(f"ORS_API_KEY={bad_key}\n", encoding="utf-8")

    assert load_ors_api_key() is None
    assert "secrets file" in caplog.text
    assert bad_key not in caplog.text


def test_non_ascii_key_in_env_is_ignored(secrets, monkeypatch, caplog):
    monkeypatch.setenv("ORS_API_KEY", "abc”")

    assert load_ors_api_key() is None
    assert "environment variable" in caplog.text
    assert "abc”" not in caplog.text
