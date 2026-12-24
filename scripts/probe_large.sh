#!/usr/bin/env bash
# One round trip of a 1 GiB file, with the lowest free memory seen on the whole machine while it
# ran (the services hold copies too), to learn before the long run whether this workstation can
# hold it. Takes about 2 minutes. Needs the services (scripts/run_services.sh in another terminal).
# The run is saved as a pilot run and is not reported.
set -uo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
free -m | awk '/Mem/{print "memory before, total MiB: " $2 ", available MiB: " $7}'
SAMPLES=$(mktemp)
( while true; do free -m | awk '/Mem/{print $7}' >> "$SAMPLES"; sleep 0.5; done ) &
SAMPLER=$!
python -m experiments run S01_roundtrip --plan pilot --sizes-mb 1024 --reps 1 2>&1 \
  | grep -E "upload_goodput|download_goodput|count:|NOT RECORDED|Error|error"
kill $SAMPLER 2>/dev/null
echo "lowest available memory seen, MiB: $(sort -n "$SAMPLES" | head -1)"
rm -f "$SAMPLES"
