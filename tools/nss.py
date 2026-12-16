"""Command line client for the running services.

    python -m tools.nss status                  check that all eight services answer
    python -m tools.nss put FILE FILE_ID        store a file on the three clouds
    python -m tools.nss get FILE_ID OUTPUT      fetch, rebuild and verify a file
    python -m tools.nss delete FILE_ID          remove every object of a file
    python -m tools.nss inspect FILE_ID         list what each cloud holds (names, sizes)

Start the services first with scripts/run_services.sh. The orchestrator is the only service this
client talks to, apart from the status check.
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import boto3
from botocore.config import Config

from services.bus import HttpBus
from services.ports import URLS

ENDPOINTS_FILE = Path("config/endpoints.json")


def status() -> int:
    down = 0
    for name, url in URLS.items():
        try:
            with urllib.request.urlopen(url, timeout=3):  # noqa: S310  fixed localhost URL
                print(f"{name:13} OK")
        except OSError:
            print(f"{name:13} DOWN")
            down += 1
    return 1 if down else 0


def put(path: Path, file_id: str) -> int:
    data = path.read_bytes()
    meta, _ = HttpBus(URLS).call("orchestrator", "upload", {"file_id": file_id}, data)
    print(f"stored {file_id}: {len(data)} bytes in, {meta['objects']} objects out")
    print(f"sha256 {hashlib.sha256(data).hexdigest()}")
    return 0


def get(file_id: str, out: Path) -> int:
    _, data = HttpBus(URLS).call("orchestrator", "download", {"file_id": file_id})
    out.write_bytes(data)
    print(f"restored {file_id}: {len(data)} bytes")
    print(f"sha256 {hashlib.sha256(data).hexdigest()}")
    return 0


def delete(file_id: str) -> int:
    HttpBus(URLS).call("orchestrator", "delete", {"file_id": file_id})
    print(f"deleted {file_id}")
    return 0


def inspect(file_id: str) -> int:
    for endpoint in json.loads(ENDPOINTS_FILE.read_text()):
        client = boto3.client(
            "s3",
            endpoint_url=endpoint["s3_url"],
            aws_access_key_id=endpoint["access_key"],
            aws_secret_access_key=endpoint["secret_key"],
            region_name="us-east-1",
            config=Config(connect_timeout=5, retries={"max_attempts": 1}),
        )
        listing = client.list_objects_v2(Bucket=endpoint["bucket"], Prefix=f"{file_id}/")
        print(f"{endpoint['name']} ({endpoint['bucket']})")
        for item in listing.get("Contents", []):
            print(f"  {item['Key']:40} {item['Size']} bytes")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.nss",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    p_put = sub.add_parser("put")
    p_put.add_argument("file", type=Path)
    p_put.add_argument("file_id")
    p_get = sub.add_parser("get")
    p_get.add_argument("file_id")
    p_get.add_argument("output", type=Path)
    p_del = sub.add_parser("delete")
    p_del.add_argument("file_id")
    p_ins = sub.add_parser("inspect")
    p_ins.add_argument("file_id")
    args = parser.parse_args(argv)
    if args.command == "status":
        return status()
    if args.command == "put":
        return put(args.file, args.file_id)
    if args.command == "get":
        return get(args.file_id, args.output)
    if args.command == "delete":
        return delete(args.file_id)
    return inspect(args.file_id)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
