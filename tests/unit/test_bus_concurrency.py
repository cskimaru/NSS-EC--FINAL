import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from services.bus import HttpBus, Service


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_many_parallel_callers_get_no_reset_and_no_one_second_stall():
    port = _free_port()

    def echo(meta, payload):
        time.sleep(0.05)
        return meta, payload

    threading.Thread(
        target=Service("t", {"e": echo}).serve, args=("127.0.0.1", port), daemon=True
    ).start()
    time.sleep(0.3)
    bus = HttpBus({"t": f"http://127.0.0.1:{port}"})

    def one(_):
        t0 = time.perf_counter()
        bus.call("t", "e", {}, b"x")
        return time.perf_counter() - t0

    with ThreadPoolExecutor(64) as ex:
        times = list(ex.map(one, range(256)))
    assert max(times) < 0.9
