"""Default localhost ports of the services."""

PORTS = {
    "orchestrator": 7100,
    "erasure": 7101,
    "encryption": 7102,
    "key": 7103,
    "sharing": 7104,
    "integrity": 7105,
    "placement": 7106,
    "connector": 7107,
}
HOST = "127.0.0.1"
URLS = {name: f"http://{HOST}:{port}" for name, port in PORTS.items()}
