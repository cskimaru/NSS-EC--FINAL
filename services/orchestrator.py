"""Orchestrator: the only service a user talks to. It calls the others in order.

upload:  key.new_master -> key.derive (HSM) -> erasure.encode -> encryption.seal
         -> sharing.split -> integrity.mac -> placement.plan -> connector.put x 12
download: connector.health -> placement.read_set -> connector.get -> sharing.reconstruct
         -> key.derive (HSM) -> encryption.open -> erasure.decode -> integrity.verify
"""

import time
from concurrent.futures import ThreadPoolExecutor

from core import layout
from core.constants import NUM_CSP
from core.errors import IntegrityError

from .bus import Service, ServiceError


class Orchestrator:
    def __init__(self, bus):
        self.bus = bus
        # When a list, every service call appends (service, route, milliseconds). Used by R03.
        self.trace: list[tuple[str, str, float]] | None = None

    def _call(self, svc, route, meta=None, payload=b""):
        t0 = time.perf_counter_ns()
        try:
            return self.bus.call(svc, route, meta, payload)
        finally:
            if self.trace is not None:
                self.trace.append((svc, route, (time.perf_counter_ns() - t0) / 1e6))

    def prepare(self, file_id: str, data: bytes) -> list[tuple[dict, bytes]]:
        """Run every CPU stage and return the 12 (object, blob) pairs that go to the clouds."""
        master = self._call("key", "new_master")[0]["master"]
        kd = self._call("key", "derive", {"file_id": file_id, "master": master})[0]
        er, shards = self._call("erasure", "encode", {}, data)
        sealed, cts = self._call(
            "encryption",
            "seal",
            {"file_id": file_id, "size": er["size"], "keys": kd["keys"]},
            shards,
        )
        shares = self._call("sharing", "split", {"master": master})[0]["shares"]
        mac = bytes.fromhex(
            self._call("integrity", "mac", {"key": kd["integrity_key"]}, data)[0]["mac"]
        )
        objs = self._call("placement", "plan", {"file_id": file_id})[0]["objects"]

        csize = er["size"] + 16
        blobs = []
        for o in objs:
            if o["kind"] == "shard":
                i = o["index"]
                blobs.append(
                    (
                        o,
                        layout.pack_shard(
                            bytes.fromhex(sealed["nonces"][i]), cts[i * csize : (i + 1) * csize]
                        ),
                    )
                )
            else:
                x, y = shares[o["index"]]
                blobs.append(
                    (
                        o,
                        layout.pack_share(
                            layout.ShareRecord(file_id, x, int(y, 16), er["padding"], mac)
                        ),
                    )
                )
        return blobs

    def store(self, blobs: list[tuple[dict, bytes]], parallel: bool = True) -> None:
        """Send the prepared objects to their clouds, all at once or one after another."""

        def put(ob):
            self._call("connector", "put", {"csp": ob[0]["csp"], "name": ob[0]["name"]}, ob[1])

        if not parallel:
            for ob in blobs:
                put(ob)
            return
        with ThreadPoolExecutor(max_workers=len(blobs)) as ex:
            list(ex.map(put, blobs))

    def upload(self, file_id: str, data: bytes, parallel: bool = True) -> dict:
        blobs = self.prepare(file_id, data)
        self.store(blobs, parallel)
        return {"file_id": file_id, "objects": len(blobs)}

    def download(self, file_id: str, available: list[int] | None = None) -> bytes:
        """Read a file. `available` limits the clouds used, to model clouds that are down."""
        if available is not None:
            return self._download_from(file_id, sorted(available))
        available = self._call("connector", "health")[0]["available"]
        last = None
        for _ in range(NUM_CSP):
            try:
                return self._download_from(file_id, available)
            except IntegrityError:
                raise
            except Exception as exc:  # a cloud failed mid-read, try the others
                last = exc
                if not available:
                    break
                bad = getattr(exc, "csp", None)
                available = (
                    [c for c in available if c != bad] if bad is not None else available[:-1]
                )
        raise ServiceError(f"read failed: {last}")

    def _fetch(self, o):
        try:
            return self._call("connector", "get", {"csp": o["csp"], "name": o["name"]})[1]
        except Exception as exc:
            exc.csp = o["csp"]  # type: ignore[attr-defined]
            raise

    def _download_from(self, file_id, available):
        rs = self._call("placement", "read_set", {"file_id": file_id, "available": available})[0]
        with ThreadPoolExecutor(max_workers=len(rs["shards"]) + len(rs["shares"])) as ex:
            share_blobs = list(ex.map(self._fetch, rs["shares"]))
            shard_blobs = list(ex.map(self._fetch, rs["shards"]))
        recs = [layout.unpack_share(b) for b in share_blobs]
        pieces = [layout.unpack_shard(b) for b in shard_blobs]
        indices = [o["index"] for o in rs["shards"]]

        master = self._call("sharing", "reconstruct", {"shares": [[r.x, hex(r.y)] for r in recs]})[
            0
        ]["master"]
        kd = self._call(
            "key", "derive", {"file_id": file_id, "master": master, "indices": indices}
        )[0]
        csize = len(pieces[0][1])
        opened, plain = self._call(
            "encryption",
            "open",
            {
                "file_id": file_id,
                "size": csize,
                "indices": indices,
                "keys": kd["keys"],
                "nonces": [n.hex() for n, _ in pieces],
            },
            b"".join(c for _, c in pieces),
        )
        _, data = self._call(
            "erasure",
            "decode",
            {"size": opened["size"], "indices": indices, "padding": recs[0].padding},
            plain,
        )
        ok = self._call(
            "integrity", "verify", {"key": kd["integrity_key"], "mac": recs[0].mac.hex()}, data
        )[0]["ok"]
        if not ok:
            raise IntegrityError("file integrity tag does not match")
        return data

    def delete(self, file_id: str) -> None:
        for o in self._call("placement", "plan", {"file_id": file_id})[0]["objects"]:
            self._call("connector", "delete", {"csp": o["csp"], "name": o["name"]})


def build(bus) -> Service:
    orch = Orchestrator(bus)

    def delete(meta, payload):
        orch.delete(meta["file_id"])
        return {}, b""

    return Service(
        "orchestrator",
        {
            "upload": lambda meta, payload: (orch.upload(meta["file_id"], payload), b""),
            "download": lambda meta, payload: ({}, orch.download(meta["file_id"])),
            "delete": delete,
        },
    )
