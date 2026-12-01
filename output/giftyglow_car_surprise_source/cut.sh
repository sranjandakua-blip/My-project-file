ffmpeg -v error -y -i dl/a.mp4 -i dl/b.mp4 -f lavfi -t 4.5 -i color=black:s=1080x1920:r=30 -f lavfi -t 4.5 -i anullsrc=r=48000:cl=stereo -filter_complex "[1:v]trim=22.7:25.15,setpts=PTS-STARTPTS,fps=30[v0];[1:a]atrim=22.7:25.15,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=2.39:d=0.06[a0];
[0:v]trim=0.0:8.25,setpts=PTS-STARTPTS,fps=30[v1];[0:a]atrim=0.0:8.25,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=8.19:d=0.06[a1];
[0:v]trim=9.25:10.05,setpts=PTS-STARTPTS,fps=30[v2];[0:a]atrim=9.25:10.05,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=0.74:d=0.06[a2];
[1:v]trim=0.0:38.2,setpts=PTS-STARTPTS,fps=30[v3];[1:a]atrim=0.0:38.2,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.02,afade=t=out:st=38.14:d=0.06[a3];
[3:a]anull[a4];[2:v]null[v4];
[v0][a0][v1][a1][v2][a2][v3][a3][v4][a4]concat=n=5:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -c:a pcm_s16le -ac 2 base.mov
