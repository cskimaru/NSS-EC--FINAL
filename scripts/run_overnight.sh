#!/usr/bin/env bash
# Runs every experiment once with thesis sizes, unattended. Safe to leave overnight.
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

# Sovereignty and safety
run V01_placement      --sizes-mb 1,10,100 --reps 5
run V02_collusion      --sizes-mb 1,10 --reps 5
run V03_end_to_end     --sizes-mb 1,10,100 --reps 3
run S01_roundtrip      --sizes-mb 1,10,100 --reps 10
run S02_tamper_detection --sizes-mb 1 --reps 10
run S03_ciphertext_entropy --sizes-mb 1,10,100 --reps 5
run S04_erasure_recovery --sizes-mb 1,10 --reps 5
# Cost
run C01_storage_overhead --sizes-mb 1,10,100 --reps 10
run C02_scheme_comparison --sizes-mb 1,10,100 --reps 5
if [ -f config/prices.json ]; then
  run C03_monthly_cost --sizes-mb 100 --reps 1
else
  echo "C03_monthly_cost skipped: config/prices.json is missing, the owner supplies prices"
fi
# Resilience
run R01_one_cloud_down --sizes-mb 1,10,100 --reps 10
run R02_two_clouds_down --sizes-mb 1,10,100 --reps 10
run R03_stage_timing   --sizes-mb 1,10,100 --reps 10
run R04_parallel_transfer --sizes-mb 1,10,100 --reps 10
run R05_concurrent_clients --sizes-mb 10 --reps 5 --clients 1,2,4,8

python -m experiments summary
echo; echo "buckets after the run, should equal the start:"
python -m experiments check
echo "finish $(date -Is)"
