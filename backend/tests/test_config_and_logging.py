"""Tests for ApplicationSettings, .env.example alignment, and logging lifecycle."""

import importlib
import os
import shutil
import site
import subprocess
import sys
from pathlib import Path

import pytest
from loguru import logger
from pydantic import ValidationError


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _fresh_config_module(monkeypatch):
    monkeypatch.syspath_prepend(str(BACKEND_DIR))
    sys.modules.pop("app.core.config", None)
    return importlib.import_module("app.core.config")


def _fresh_logging_module(monkeypatch, settings_mod):
    sys.modules.pop("app.core.logging", None)
    monkeypatch.setitem(sys.modules, "app.core.config", settings_mod)
    return importlib.import_module("app.core.logging")


def test_env_example_loads_cleanly_in_settings(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    shutil.copyfile(BACKEND_DIR / ".env.example", env_file)
    config_mod = _fresh_config_module(monkeypatch)

    settings = config_mod.ApplicationSettings(_env_file=env_file)

    assert settings.allowed_hosts == ["localhost", "127.0.0.1"]
    assert settings.enable_credentials is False
    assert settings.reload is False
    assert settings.log_file is None
    assert "non-clinical" in settings.api_description.lower()
    assert not hasattr(settings, "secret_key")
    assert not hasattr(settings, "database_url")


@pytest.mark.parametrize(
    "removed_key,removed_value",
    [
        ("DATABASE_URL", "sqlite:///./app.db"),
        ("SECRET_KEY", "not-used"),
    ],
)
def test_removed_settings_rejected_in_env_file_and_kwargs(
    tmp_path, monkeypatch, removed_key, removed_value
):
    env_file = tmp_path / ".env"
    env_file.write_text(f"{removed_key}={removed_value}\n", encoding="utf-8")
    config_mod = _fresh_config_module(monkeypatch)

    with pytest.raises(ValidationError):
        config_mod.ApplicationSettings(_env_file=env_file)
    with pytest.raises(ValidationError):
        config_mod.ApplicationSettings(
            _env_file=None, **{removed_key.lower(): removed_value}
        )


def test_unknown_os_env_var_does_not_fail_settings(monkeypatch):
    monkeypatch.setenv("MY_RANDOM_HOST_VAR", "1")
    config_mod = _fresh_config_module(monkeypatch)

    settings = config_mod.ApplicationSettings(_env_file=None)
    assert settings.api_title == "Heart Disease Prediction API"


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "ftp://example.com",
        "http://example.com/path",
        "http://example.com?q=1",
        "http://example.com#frag",
        "http://example.com?",
        "http://example.com#",
        "http://example.com:",
        "http://user:pass@example.com",
        "not-a-url",
        "http://",
        "http://example.com\r\n",
        "http://example.com\nX-Injected: 1",
        "http://example.com\r",
        "http://example.com\t",
        "http://example.com\x00",
        "http://example.com\x1b",
        "http://example.com\x7f",
    ],
)
def test_allowed_origins_validator_rejects_invalid(monkeypatch, origin):
    config_mod = _fresh_config_module(monkeypatch)
    with pytest.raises(ValidationError):
        config_mod.ApplicationSettings(_env_file=None, allowed_origins=[origin])


def test_allowed_origins_validator_accepts_valid(monkeypatch):
    config_mod = _fresh_config_module(monkeypatch)
    settings = config_mod.ApplicationSettings(
        _env_file=None,
        allowed_origins=["http://localhost:3000", "https://example.com:8443"],
    )
    assert settings.allowed_origins == [
        "http://localhost:3000",
        "https://example.com:8443",
    ]


@pytest.mark.parametrize(
    "hosts",
    [
        [],
        ["*"],
        ["*.evil.example"],
        ["localhost", "*"],
        [""],
        ["   "],
        ["http://localhost"],
        ["localhost:8000"],
        ["localhost/path"],
        ["localhost\r\n"],
        ["localhost\t"],
        ["local\x00host"],
        ["local\x1bhost"],
        ["local\x7fhost"],
    ],
)
def test_allowed_hosts_validator_rejects_empty_and_wildcard(monkeypatch, hosts):
    config_mod = _fresh_config_module(monkeypatch)
    with pytest.raises(ValidationError):
        config_mod.ApplicationSettings(_env_file=None, allowed_hosts=hosts)


def test_allowed_hosts_validator_strips_whitespace(monkeypatch):
    config_mod = _fresh_config_module(monkeypatch)
    settings = config_mod.ApplicationSettings(
        _env_file=None, allowed_hosts=[" localhost ", "127.0.0.1"]
    )
    assert settings.allowed_hosts == ["localhost", "127.0.0.1"]


def test_log_level_validator_normalizes_and_rejects(monkeypatch):
    config_mod = _fresh_config_module(monkeypatch)
    settings = config_mod.ApplicationSettings(_env_file=None, log_level="debug")
    assert settings.log_level == "DEBUG"
    for bad_level in ("VERBOSE_NOISE", "SUCCESS"):
        with pytest.raises(ValidationError):
            config_mod.ApplicationSettings(_env_file=None, log_level=bad_level)


def test_importing_app_main_creates_no_logs_dir(tmp_path):
    code = "import app.main"
    allowed = {"systemroot", "windir", "path", "pathext", "comspec", "systemdrive"}
    env = {k: v for k, v in os.environ.items() if k.casefold() in allowed}
    paths = [str(BACKEND_DIR)]
    if site.ENABLE_USER_SITE:
        paths.append(site.getusersitepackages())
    env.update(
        {
            "TEMP": str(tmp_path),
            "TMP": str(tmp_path),
            "USERPROFILE": str(tmp_path),
            "PYTHONPATH": os.pathsep.join(paths),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "logs").exists()


def test_configure_logging_stdout_only_and_teardown(monkeypatch):
    config_mod = _fresh_config_module(monkeypatch)
    logging_mod = _fresh_logging_module(monkeypatch, config_mod)
    monkeypatch.setattr(config_mod.app_settings, "log_file", None)
    monkeypatch.setattr(config_mod.app_settings, "log_level", "WARNING")

    recorded = []
    removed = []
    next_id = 100

    def fake_add(sink, **kwargs):
        nonlocal next_id
        next_id += 1
        recorded.append((sink, kwargs))
        return next_id

    def fake_remove(handler_id=None):
        removed.append(handler_id)
        if handler_id == 999:
            raise ValueError("already removed")

    monkeypatch.setattr(logger, "add", fake_add)
    monkeypatch.setattr(logger, "remove", fake_remove)

    ids = logging_mod.configure_logging()
    assert len(ids) == 1
    assert len(recorded) == 1
    sink, kwargs = recorded[0]
    assert sink is sys.stdout
    assert kwargs["level"] == "WARNING"
    assert kwargs["serialize"] is True
    assert kwargs["diagnose"] is False
    assert kwargs["backtrace"] is False
    assert kwargs["enqueue"] is True

    # Teardown removes only returned IDs (never calls remove() with None) and ignores ValueError.
    assert None not in removed
    removed.clear()
    logging_mod.teardown_logging(ids + [999])
    assert removed == ids + [999]


def test_configure_logging_file_sink_honors_level_and_flags(monkeypatch, tmp_path):
    config_mod = _fresh_config_module(monkeypatch)
    logging_mod = _fresh_logging_module(monkeypatch, config_mod)
    log_path = tmp_path / "nested" / "app.log"
    monkeypatch.setattr(config_mod.app_settings, "log_file", str(log_path))
    monkeypatch.setattr(config_mod.app_settings, "log_level", "DEBUG")

    recorded = []
    ids_out = []
    real_add = logger.add

    def spy_add(sink, **kwargs):
        hid = real_add(sink, **kwargs)
        recorded.append((sink, kwargs))
        ids_out.append(hid)
        return hid

    monkeypatch.setattr(logger, "add", spy_add)

    ids = logging_mod.configure_logging()
    try:
        assert len(ids) == 2
        assert len(recorded) == 2
        assert recorded[0][0] is sys.stdout
        assert str(recorded[1][0]) == str(log_path)
        for _, kwargs in recorded:
            assert kwargs["level"] == "DEBUG"
            assert kwargs["serialize"] is True
            assert kwargs["diagnose"] is False
            assert kwargs["backtrace"] is False
            assert kwargs["enqueue"] is True
    finally:
        logging_mod.teardown_logging(ids)


def test_configure_logging_file_sink_oserror_falls_back(monkeypatch, tmp_path):
    config_mod = _fresh_config_module(monkeypatch)
    logging_mod = _fresh_logging_module(monkeypatch, config_mod)
    # Create a regular file so trying to place a log file underneath it fails with OSError.
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setattr(config_mod.app_settings, "log_file", str(blocker / "app.log"))
    monkeypatch.setattr(config_mod.app_settings, "log_level", "INFO")

    ids = logging_mod.configure_logging()
    try:
        assert isinstance(ids, list)
        assert len(ids) == 1
    finally:
        logging_mod.teardown_logging(ids)


def test_configure_logging_invalid_rotation_falls_back_without_leak(
    monkeypatch, tmp_path
):
    config_mod = _fresh_config_module(monkeypatch)
    logging_mod = _fresh_logging_module(monkeypatch, config_mod)
    monkeypatch.setattr(config_mod.app_settings, "log_file", str(tmp_path / "rot.log"))
    monkeypatch.setattr(config_mod.app_settings, "log_rotation", "not-a-duration")
    monkeypatch.setattr(config_mod.app_settings, "log_level", "INFO")

    ids = logging_mod.configure_logging()
    try:
        assert isinstance(ids, list)
        assert len(ids) == 1
    finally:
        logging_mod.teardown_logging(ids)


def test_lifespan_configures_and_tears_down_logging(
    application_modules, service, monkeypatch
):
    from fastapi.testclient import TestClient

    events = []
    monkeypatch.setattr(
        application_modules["main"],
        "configure_logging",
        lambda: (events.append("configure") or [42]),
    )
    monkeypatch.setattr(
        application_modules["main"],
        "teardown_logging",
        lambda ids: events.append(("teardown", list(ids))),
    )

    app = application_modules["main"].create_application()
    assert events == []

    with TestClient(app, base_url="http://localhost") as test_client:
        assert test_client.get("/api/v1/live").status_code == 200
        assert events == ["configure"]

    assert events == ["configure", ("teardown", [42])]
