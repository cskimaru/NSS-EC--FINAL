"""All services in one process on a LocalBus. Used by tests and for a quick local run."""

from . import (
    encryption_service,
    erasure_service,
    integrity_service,
    key_service,
    orchestrator,
    placement_service,
    sharing_service,
)
from .bus import LocalBus


def build(owner, connector_service):
    services = {
        s.name: s
        for s in (
            erasure_service.build(),
            encryption_service.build(),
            key_service.build(owner),
            sharing_service.build(),
            integrity_service.build(),
            placement_service.build(),
            connector_service,
        )
    }
    bus = LocalBus(services)
    return orchestrator.Orchestrator(bus), bus
