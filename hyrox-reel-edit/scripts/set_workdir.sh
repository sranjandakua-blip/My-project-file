#!/usr/bin/env bash
# Repoint every hardcoded path in scripts/ and edl/ to a new work root.
# Usage: bash scripts/set_workdir.sh /new/scratch/root
#   -> W becomes /new/scratch/root/W, SFX library /new/scratch/root/dl_sfx/lib
set -e
NEW="${1:?give new root dir}"
OLD="/tmp/claude-0/s/385846606383/scratchpad"
cd "$(dirname "$0")/.."
grep -rl "$OLD" scripts examples | xargs -r sed -i "s#$OLD#$NEW#g"
mkdir -p "$NEW/W"/{raw,mus3,thr,r,photos_board,gt,build,out} "$NEW/dl_sfx/lib"
cp assets/cta.png "$NEW/W/gt/cta.png"
echo "paths now point to $NEW"
