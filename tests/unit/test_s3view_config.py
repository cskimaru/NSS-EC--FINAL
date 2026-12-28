"""The harness client that writes the baselines uses the same timeout and tries as the connector."""

from experiments.harness import S3View

ENDPOINTS = [
    {
        "name": f"c{i}",
        "s3_url": "http://127.0.0.1:1",
        "access_key": "a",
        "secret_key": "b",
        "bucket": "x",
    }
    for i in range(3)
]


def test_defaults_match_the_connector(monkeypatch):
    monkeypatch.delenv("NSS_S3_READ_TIMEOUT", raising=False)
    monkeypatch.delenv("NSS_S3_MAX_ATTEMPTS", raising=False)
    cfg = S3View(ENDPOINTS).clients[0].meta.config
    assert cfg.read_timeout == 120
    assert cfg.retries["total_max_attempts"] == 3
    assert cfg.retries["mode"] == "adaptive"


def test_environment_reaches_the_harness_client(monkeypatch):
    monkeypatch.setenv("NSS_S3_READ_TIMEOUT", "600")
    monkeypatch.setenv("NSS_S3_MAX_ATTEMPTS", "8")
    cfg = S3View(ENDPOINTS).clients[0].meta.config
    assert cfg.read_timeout == 600
    assert cfg.retries["total_max_attempts"] == 9
