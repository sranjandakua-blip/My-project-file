#!/bin/bash
# Frame strips (10 fps) of short clip ranges stacked into one image, to pick exact in/peak times.
# usage: RAW=<raw dir> ROT=transpose=2 bash strips.sh <out.jpg> "<clip key> <start s> <dur s>" ...
#   clip key is matched as *C<key>A* (Canon) or *<key>*; set ROT=none for upright clips
RAW="${RAW:-raw}"; ROT="${ROT:-transpose=2}"; out=$1; shift; L=(); tmp=$(mktemp -d)
for spec in "$@"; do set -- $spec
  f=$(ls "$RAW"/*C$1A* 2>/dev/null | head -1); [ -n "$f" ] || f=$(ls "$RAW"/*$1* | head -1)
  r="$ROT,"; [ "$ROT" = none ] && r=""
  ffmpeg -v error -y -ss $2 -t $3 -i "$f" -vf "fps=10,${r}scale=-2:150,drawtext=text='$1 %{eif\:t*10+$2*10\:d}':x=2:y=2:fontsize=12:fontcolor=yellow:box=1:boxcolor=black,tile=30x1" -frames:v 1 "$tmp/$1_$2.jpg"
  L+=("$tmp/$1_$2.jpg"); done
python3 -I -c "
import sys
from PIL import Image
ims=[Image.open(x) for x in sys.argv[2:]];ims=[i.crop(i.getbbox()) for i in ims]
o=Image.new('RGB',(max(i.width for i in ims),sum(i.height for i in ims)));y=0
for i in ims:o.paste(i,(0,y));y+=i.height
o.save(sys.argv[1],quality=80)" "$out" "${L[@]}"
rm -rf "$tmp"; echo "$out"
