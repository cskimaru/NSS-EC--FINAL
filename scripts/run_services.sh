#!/usr/bin/env bash
# Start all services as separate processes on localhost. Stop them with Ctrl-C.
set -euo pipefail
cd "$(dirname "$0")/.."
pids=()
trap 'kill "${pids[@]}" 2>/dev/null || true' EXIT INT TERM
for s in erasure encryption key sharing integrity placement connector orchestrator; do
  python3 -m services.run "$s" & pids+=($!)
done
wait
