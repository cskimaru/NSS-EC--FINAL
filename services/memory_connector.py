"""In-memory stand-in for the three clouds, used by unit tests. A cloud can be switched off."""

from .bus import Service


class MemoryClouds:
    def __init__(self):
        self.stores: list[dict[str, bytes]] = [{} for _ in range(3)]
        self.down: set[int] = set()

    def build(self) -> Service:
        def put(meta, payload):
            self._check(meta["csp"])
            self.stores[meta["csp"]][meta["name"]] = bytes(payload)
            return {}, b""

        def get(meta, payload):
            self._check(meta["csp"])
            return {}, self.stores[meta["csp"]][meta["name"]]

        def delete(meta, payload):
            self._check(meta["csp"])
            self.stores[meta["csp"]].pop(meta["name"], None)
            return {}, b""

        def health(meta, payload):
            return {"available": [i for i in range(3) if i not in self.down]}, b""

        return Service("connector", {"put": put, "get": get, "delete": delete, "health": health})

    def _check(self, csp):
        if csp in self.down:
            raise ConnectionError(f"cloud {csp} is down")
