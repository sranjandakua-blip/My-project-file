#!/bin/bash
# Download every file in a "drive_id<TAB>name" list (e.g. usable.tsv from exclude.py), 4 at a time.
# usage: bash dl.sh usable.tsv <dest_dir>      (public Drive files only; private ones -> Drive connector)
set -e
LIST="${1:?list}"; DEST="${2:?dest dir}"; mkdir -p "$DEST"
export DEST
xargs -P 4 -L 1 bash -c 'f="$DEST/$1"; [ -s "$f" ] || { python3 -m gdown "https://drive.google.com/uc?id=$0" -O "$f.part" -q && mv "$f.part" "$f"; }; echo done $1' < "$LIST"
echo ALLDONE
