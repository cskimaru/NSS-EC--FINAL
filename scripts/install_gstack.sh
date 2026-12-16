#!/usr/bin/env bash
# Install gstack at the exact commit recorded in skills.lock.json.
# It is installed into the user skills folder because its skills call programs located there.
# Read its setup script before running this, it installs third-party tooling.
set -euo pipefail
cd "$(dirname "$0")/.."
read -r REPO COMMIT < <(python3 -c "
import json
e = next(x for x in json.load(open('skills.lock.json'))['external'] if x['name'] == 'gstack')
print(e['repo'], e['commit'])")
DEST="${HOME}/.claude/skills/gstack"
if [ ! -d "$DEST/.git" ]; then git clone "$REPO" "$DEST"; fi
git -C "$DEST" fetch --quiet origin "$COMMIT" || git -C "$DEST" fetch --quiet origin
git -C "$DEST" checkout --quiet "$COMMIT"
echo "gstack is at $(git -C "$DEST" rev-parse HEAD)"
echo "Now run: cd $DEST && ./setup"
