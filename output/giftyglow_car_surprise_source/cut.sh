# timeline (src in out speed) -> base.mov ; lamp/end sections are black placeholders with the 'thank you' audio
ffmpeg -v error -y -i dl/a.mp4 -i dl/b.mp4 -f lavfi -t 1.7 -i anullsrc=r=48000:cl=stereo -f lavfi -t 4.5 -i color=black:s=1080x1920:r=30 -f lavfi -t 4.5 -i anullsrc=r=48000:cl=stereo -filter_complex "
[1:v]trim=22.70:25.15,setpts=PTS-STARTPTS,fps=30[v1];[1:a]atrim=22.70:25.15,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.40:d=0.05[a1];
[0:v]trim=0.80:4.95,setpts=(PTS-STARTPTS)/2.44,fps=30,trim=0:1.7[v2];[2:a]anull[a2];
[0:v]trim=4.95:8.25,setpts=PTS-STARTPTS,fps=30[v3];[0:a]atrim=4.95:8.25,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=3.20:d=0.08[a3];
[1:v]trim=0.90:2.30,setpts=PTS-STARTPTS,fps=30[v4];[1:a]atrim=0.90:2.30,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=1.37:d=0.03[a4];
[1:v]trim=2.85:4.65,setpts=PTS-STARTPTS,fps=30[v5];[1:a]atrim=2.85:4.65,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=1.75:d=0.05[a5];
[1:v]trim=14.20:16.75,setpts=PTS-STARTPTS,fps=30[v6];[1:a]atrim=14.20:16.75,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.50:d=0.05[a6];
[1:v]trim=17.45:19.75,setpts=PTS-STARTPTS,fps=30[v7];[1:a]atrim=17.45:19.75,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.25:d=0.05[a7];
[1:a]atrim=36.85:37.75,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=0.85:d=0.05,adelay=2700|2700,apad=whole_dur=4.5[a9];
[3:v]null[v8];
[v1][a1][v2][a2][v3][a3][v4][a4][v5][a5][v6][a6][v7][a7][v8][a9]concat=n=8:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -c:a pcm_s16le -ac 2 base.mov
