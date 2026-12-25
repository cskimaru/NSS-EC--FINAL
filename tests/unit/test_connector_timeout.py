"""The S3 read timeout is 120 s unless NSS_S3_READ_TIMEOUT sets another value."""

import pytest

from services.connector_service import read_timeout_s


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
