ffmpeg -v error -y -i dl/a.mp4 -i dl/b.mp4 -f lavfi -t 4.5 -i color=black:s=1080x1920:r=30 -filter_complex "[1:v]trim=22.7:25.15,setpts=PTS-STARTPTS,fps=30[v0];[1:a]atrim=22.7:25.15,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.39:d=0.06[a0];
[0:v]trim=1.2:4.95,setpts=PTS-STARTPTS,fps=30[v1];[0:a]atrim=1.2:4.95,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=3.69:d=0.06[a1];
[0:v]trim=4.95:8.25,setpts=PTS-STARTPTS,fps=30[v2];[0:a]atrim=4.95:8.25,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=3.24:d=0.06[a2];
[1:v]trim=0.9:2.3,setpts=PTS-STARTPTS,fps=30[v3];[1:a]atrim=0.9:2.3,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=1.34:d=0.06[a3];
[1:v]trim=2.85:4.65,setpts=PTS-STARTPTS,fps=30[v4];[1:a]atrim=2.85:4.65,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=1.74:d=0.06[a4];
[1:v]trim=5.45:7.8,setpts=PTS-STARTPTS,fps=30[v5];[1:a]atrim=5.45:7.8,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.29:d=0.06[a5];
[1:v]trim=8.7:16.8,setpts=PTS-STARTPTS,fps=30[v6];[1:a]atrim=8.7:16.8,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=8.04:d=0.06[a6];
[1:v]trim=17.4:19.75,setpts=PTS-STARTPTS,fps=30[v7];[1:a]atrim=17.4:19.75,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.29:d=0.06[a7];
[1:a]atrim=36.85:37.75,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=0.85:d=0.05,adelay=2700|2700,apad=whole_dur=4.5[a8];[2:v]null[v8];
[v0][a0][v1][a1][v2][a2][v3][a3][v4][a4][v5][a5][v6][a6][v7][a7][v8][a8]concat=n=9:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -c:a pcm_s16le -ac 2 base.mov
