"""Cloud connector service: puts, gets and deletes objects at the three S3 endpoints.

config/endpoints.json (not in git) = [{"name","s3_url","access_key","secret_key","bucket"} x 3]
"""

import json
import os
from pathlib import Path

from .bus import Service


def read_timeout_s() -> int:
    """Seconds a socket may wait on a cloud: 120, or NSS_S3_READ_TIMEOUT if a positive integer."""
    try:
        value = int(os.environ.get("NSS_S3_READ_TIMEOUT", ""))
    except ValueError:
        return 120
    return value if value > 0 else 120


def max_attempts() -> int:
    """Tries per S3 call: 2, or NSS_S3_MAX_ATTEMPTS if a positive integer."""
    try:
        value = int(os.environ.get("NSS_S3_MAX_ATTEMPTS", ""))
    except ValueError:
        return 2
    return value if value > 0 else 2


def build(endpoints: list[dict]) -> Service:
    import boto3
    from botocore.config import Config

    cfg = Config(
        max_pool_connections=20,
        connect_timeout=5,
        read_timeout=read_timeout_s(),
        retries={"max_attempts": max_attempts(), "mode": "adaptive"},
    )
    clients = [
        boto3.client(
            "s3",
            endpoint_url=e["s3_url"],
            aws_access_key_id=e["access_key"],
            aws_secret_access_key=e["secret_key"],
            region_name="us-east-1",
            config=cfg,
        )
        for e in endpoints
    ]

    def put(meta, payload):
        clients[meta["csp"]].put_object(
            Bucket=endpoints[meta["csp"]]["bucket"], Key=meta["name"], Body=payload
        )
        return {}, b""

    def get(meta, payload):
        obj = clients[meta["csp"]].get_object(
            Bucket=endpoints[meta["csp"]]["bucket"], Key=meta["name"]
        )
        return {}, obj["Body"].read()

    def delete(meta, payload):
        clients[meta["csp"]].delete_object(
            Bucket=endpoints[meta["csp"]]["bucket"], Key=meta["name"]
        )
        return {}, b""

    def health(meta, payload):
        up = []
        for i, c in enumerate(clients):
            try:
                c.head_bucket(Bucket=endpoints[i]["bucket"])
                up.append(i)
            except Exception:  # noqa: S112  an unreachable cloud is reported as unavailable
                continue
        return {"available": up}, b""

    return Service("connector", {"put": put, "get": get, "delete": delete, "health": health})


def load_endpoints(path: str = "config/endpoints.json") -> list[dict]:
    return json.loads(Path(path).read_text())
