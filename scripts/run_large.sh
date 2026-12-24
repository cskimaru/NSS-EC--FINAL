#!/usr/bin/env bash
# Runs the large-file plan (256 MiB, 512 MiB, 1 GiB) of the experiments that have one, unattended.
#   setsid nohup systemd-inhibit --what=idle:sleep scripts/run_large.sh > /dev/null 2>&1 < /dev/null &
# Starts the services itself, runs each experiment even if an earlier one failed, writes
# results/<id>/run_NN.json and results/SUMMARY_large.md, checks the buckets, stops the services.
# Start it from a terminal that stays open or with setsid, closing the VS Code window must not stop it.
set -uo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
mkdir -p logs
LOG="logs/large-$(date +%Y%m%d-%H%M).log"
exec > >(tee -a "$LOG") 2>&1

echo "start $(date -Is) commit $(git rev-parse --short HEAD)"
python -m tools.freeze_core --verify || exit 1
free -h | head -2

scripts/run_services.sh > "logs/services-$(date +%Y%m%d-%H%M).log" 2>&1 &
SERVICES=$!
trap 'kill $SERVICES 2>/dev/null; pkill -P $SERVICES 2>/dev/null; true' EXIT
for _ in $(seq 1 30); do python -m tools.nss status >/dev/null 2>&1 && break; sleep 1; done
python -m tools.nss status || { echo "services did not start"; exit 1; }
python -m experiments check || { echo "clouds not reachable"; exit 1; }

run() { echo; echo "=== $(date -Is) $*"; python -m experiments run "$@" || echo "experiment exited with an error: $1"; }

# Cheap and decisive first, the long ones last.
for id in V01_placement C01_storage_overhead S01_roundtrip R03_stage_timing R04_parallel_transfer \
          C02_scheme_comparison R01_one_cloud_down S04_erasure_recovery; do
  run "$id" --plan large
done
if [ -f config/prices.json ]; then
  run C03_monthly_cost --plan large
else
  echo "C03_monthly_cost skipped: config/prices.json is missing"
fi

python -m experiments summary --plan large
echo; echo "buckets after the run:"
python -m experiments check
echo "finish $(date -Is)"
