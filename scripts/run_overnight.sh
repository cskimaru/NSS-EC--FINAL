#!/usr/bin/env bash
# Runs every experiment once with the thesis plan (PLAN=pilot for the small plan), unattended. Safe to leave overnight.
#   systemd-inhibit --what=idle:sleep:handle-lid-switch scripts/run_overnight.sh
# Starts the services itself, runs each experiment even if an earlier one failed, writes
# results/<id>/run_NN.json and results/SUMMARY.md, checks the buckets are clean, stops the services.
set -uo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
mkdir -p logs
LOG="logs/overnight-$(date +%Y%m%d-%H%M).log"
exec > >(tee -a "$LOG") 2>&1

echo "start $(date -Is) commit $(git rev-parse --short HEAD)"
python -m tools.freeze_core --verify || exit 1

scripts/run_services.sh > "logs/services-$(date +%Y%m%d-%H%M).log" 2>&1 &
SERVICES=$!
trap 'kill $SERVICES 2>/dev/null; pkill -P $SERVICES 2>/dev/null; true' EXIT
for _ in $(seq 1 30); do python -m tools.nss status >/dev/null 2>&1 && break; sleep 1; done
python -m tools.nss status || { echo "services did not start"; exit 1; }
python -m experiments check || { echo "clouds not reachable"; exit 1; }

run() { echo; echo "=== $(date -Is) $*"; python -m experiments run "$@" || echo "experiment exited with an error: $1"; }

# Thesis plan of every experiment, in the order of docs/PREREGISTRATION.md.
for id in V01_placement V02_collusion V03_end_to_end S01_roundtrip S02_tamper_detection \
          S03_ciphertext_entropy S04_erasure_recovery C01_storage_overhead C02_scheme_comparison \
          R01_one_cloud_down R02_two_clouds_down R03_stage_timing R04_parallel_transfer \
          R05_concurrent_clients; do
  run "$id" --plan "${PLAN:-thesis}"
done
if [ -f config/prices.json ]; then
  run C03_monthly_cost --plan "${PLAN:-thesis}"
else
  echo "C03_monthly_cost skipped: config/prices.json is missing, the owner supplies prices"
fi

python -m experiments summary
echo; echo "buckets after the run, should equal the start:"
python -m experiments check
echo "finish $(date -Is)"
