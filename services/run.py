"""Start one service.   python -m services.run <name>   (names in services/ports.py)

The key service needs config/owner.json ("lib", "primary").
The connector needs config/endpoints.json.
Every service checks that the frozen core is intact before it starts.
"""

import json
import sys
from pathlib import Path

from tools.freeze_core import verify_or_exit

from . import (
    connector_service,
    encryption_service,
    erasure_service,
    integrity_service,
    key_service,
    orchestrator,
    placement_service,
    sharing_service,
)
from .bus import HttpBus
from .ports import HOST, PORTS, URLS


def make(name: str):
    if name == "erasure":
        return erasure_service.build()
    if name == "encryption":
        return encryption_service.build()
    if name == "sharing":
        return sharing_service.build()
    if name == "integrity":
        return integrity_service.build()
    if name == "placement":
        return placement_service.build()
    if name == "connector":
        return connector_service.build(connector_service.load_endpoints())
    if name == "orchestrator":
        return orchestrator.build(HttpBus(URLS))
    if name == "key":
        from owner.provider import Pkcs11OwnerKey

        cfg = json.loads(Path("config/owner.json").read_text())
        return key_service.build(
            Pkcs11OwnerKey(cfg["lib"], cfg["primary"]["token_label"], cfg["primary"]["pin"])
        )
    raise SystemExit(f"unknown service {name}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PORTS:
        print(__doc__)
        raise SystemExit(2)
    verify_or_exit()
    svc = make(sys.argv[1])
    print(f"{sys.argv[1]} listening on {HOST}:{PORTS[sys.argv[1]]}")
    svc.serve(HOST, PORTS[sys.argv[1]])
