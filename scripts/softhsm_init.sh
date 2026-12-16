#!/usr/bin/env bash
# Create two SoftHSM2 tokens (primary and standby) in a project-local directory.
# Usage: scripts/softhsm_init.sh   then   export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .softhsm/tokens
cat > .softhsm/softhsm2.conf <<CONF
directories.tokendir = $PWD/.softhsm/tokens
objectstore.backend = file
log.level = ERROR
CONF
export SOFTHSM2_CONF="$PWD/.softhsm/softhsm2.conf"
for label in nss-primary nss-standby; do
  softhsm2-util --init-token --free --label "$label" --so-pin "${SO_PIN:-so-change-me}" --pin "${USER_PIN:-user-change-me}"
done
softhsm2-util --show-slots
echo "Library path is usually /usr/lib/softhsm/libsofthsm2.so or /usr/lib/x86_64-linux-gnu/softhsm/libsofthsm2.so"
