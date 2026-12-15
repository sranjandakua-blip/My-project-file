#!/bin/bash
# strips.sh outname "clip start dur" ...   -> 10fps strips stacked
W=/tmp/claude-0/s/385846606383/scratchpad/W; cd $W; mkdir -p pk; out=$1; shift; L=()
for spec in "$@"; do set -- $spec; f=$(ls raw/A_0021C$1A*); rot="transpose=2,"; case $1 in 651|652|653|694) rot="";; esac
ffmpeg -v error -y -ss $2 -t $3 -i $f -vf "fps=10,${rot}scale=-2:150,drawtext=text='$1 %{eif\:t*10+$2*10\:d}':x=2:y=2:fontsize=12:fontcolor=yellow:box=1:boxcolor=black,tile=30x1" -frames:v 1 pk/$1_$2.jpg; L+=("pk/$1_$2.jpg"); done
python3 -I -c "
import sys
from PIL import Image
ims=[Image.open(x) for x in sys.argv[2:]];ims=[i.crop(i.getbbox()) for i in ims]
o=Image.new('RGB',(max(i.width for i in ims),sum(i.height for i in ims)));y=0
for i in ims:o.paste(i,(0,y));y+=i.height
o.save(sys.argv[1],quality=80)" pk/$out.jpg "${L[@]}"
