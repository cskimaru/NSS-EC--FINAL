"""Minimal service bus. A message is a JSON header plus a binary payload.

    wire format:  4-byte big-endian header length | JSON header | payload

HttpBus talks to services over localhost HTTP. LocalBus calls the same handlers in-process, which
is what the unit tests use. Both give the orchestrator the same call(service, route, meta, payload).
"""

import json
import struct
import urllib.error
import urllib.request
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

Handler = Callable[[dict, bytes], tuple[dict, bytes]]


class ServiceError(Exception):
    pass


def pack(meta: dict, payload: bytes = b"") -> bytes:
    head = json.dumps(meta).encode()
    return struct.pack(">I", len(head)) + head + payload


def unpack(blob: bytes) -> tuple[dict, bytes]:
    (n,) = struct.unpack(">I", blob[:4])
    return json.loads(blob[4 : 4 + n]), blob[4 + n :]


class _Server(ThreadingHTTPServer):
    """The default listen queue is 5. Twelve parallel uploads overflow it, the dropped connection
    attempt is retried by the kernel after 1 second, and 16 or more clients get resets."""

    request_queue_size = 512
    daemon_threads = True


class Service:
    def __init__(self, name: str, routes: dict[str, Handler]):
        self.name, self.routes = name, routes

    def handle(self, route: str, meta: dict, payload: bytes) -> tuple[dict, bytes]:
        if route not in self.routes:
            raise ServiceError(f"{self.name} has no route {route}")
        return self.routes[route](meta, payload)

    def serve(self, host: str, port: int) -> None:
        svc = self

        class H(BaseHTTPRequestHandler):
            def do_GET(self):  # health check
                self.send_response(200)
                self.end_headers()
                self.wfile.write(svc.name.encode())

            def do_POST(self):
                try:
                    body = self.rfile.read(int(self.headers["Content-Length"]))
                    meta, payload = unpack(body)
                    out_meta, out_payload = svc.handle(self.path.lstrip("/"), meta, payload)
                    code, blob = 200, pack(out_meta, out_payload)
                except Exception as exc:  # report every failure to the caller
                    code, blob = 500, pack({"error": f"{type(exc).__name__}: {exc}"})
                self.send_response(code)
                self.send_header("Content-Length", str(len(blob)))
                self.end_headers()
                self.wfile.write(blob)

            def log_message(self, *args):
                pass

        _Server((host, port), H).serve_forever()


class LocalBus:
    def __init__(self, services: dict[str, Service]):
        self.services = services

    def call(
        self, service: str, route: str, meta: dict | None = None, payload: bytes = b""
    ) -> tuple[dict, bytes]:
        return self.services[service].handle(route, meta or {}, payload)


class HttpBus:
    def __init__(self, urls: dict[str, str], timeout: float = 600):
        self.urls, self.timeout = urls, timeout

    def call(
        self, service: str, route: str, meta: dict | None = None, payload: bytes = b""
    ) -> tuple[dict, bytes]:
        req = urllib.request.Request(
            f"{self.urls[service]}/{route}", data=pack(meta or {}, payload), method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                out_meta, out_payload = unpack(resp.read())
        except urllib.error.HTTPError as exc:
            out_meta, out_payload = unpack(exc.read())
        if "error" in out_meta:
            raise ServiceError(f"{service}/{route}: {out_meta['error']}")
        return out_meta, out_payload
