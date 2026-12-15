#!/bin/bash
# download all raw videos, 4 in parallel
W=/tmp/claude-0/s/385846606383/scratchpad/W
mkdir -p $W/raw
cd $W
cat vids.tsv | xargs -P 4 -L 1 bash -c 'f=raw/$1; [ -s "$f" ] || python3 -m gdown "$0" -O "$f.part" -q && mv "$f.part" "$f" 2>/dev/null; echo done $1'
echo ALLDONE
