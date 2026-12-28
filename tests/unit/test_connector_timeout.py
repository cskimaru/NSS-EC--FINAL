"""The S3 read timeout is 120 s unless NSS_S3_READ_TIMEOUT sets another value."""

import pytest

from services.connector_service import max_attempts, read_timeout_s


def test_default_is_120(monkeypatch):
    monkeypatch.delenv("NSS_S3_READ_TIMEOUT", raising=False)
    assert read_timeout_s() == 120


def test_environment_value_is_used(monkeypatch):
    monkeypatch.setenv("NSS_S3_READ_TIMEOUT", "600")
    assert read_timeout_s() == 600


@pytest.mark.parametrize("bad", ["", "abc", "0", "-5"])
def test_bad_value_falls_back_to_default(monkeypatch, bad):
    monkeypatch.setenv("NSS_S3_READ_TIMEOUT", bad)
    assert read_timeout_s() == 120


def test_attempts_default_is_2(monkeypatch):
    monkeypatch.delenv("NSS_S3_MAX_ATTEMPTS", raising=False)
    assert max_attempts() == 2


def test_attempts_from_environment(monkeypatch):
    monkeypatch.setenv("NSS_S3_MAX_ATTEMPTS", "8")
    assert max_attempts() == 8


@pytest.mark.parametrize("bad", ["", "x", "0", "-1"])
def test_bad_attempts_fall_back_to_2(monkeypatch, bad):
    monkeypatch.setenv("NSS_S3_MAX_ATTEMPTS", bad)
    assert max_attempts() == 2
