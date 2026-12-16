# usage: JOB=<job dir> pair.py out.jpg photo:clip@t[:fit=cx,cy,w] ...   photo full (grid) | photo with fit | video frame (grid)
import sys, subprocess, glob, io
from PIL import Image, ImageDraw
import os
J=os.environ.get('JOB', '.')
def grid(im):
    d=ImageDraw.Draw(im); w,h=im.size
    for i in range(1,10):
        c=(255,0,0) if i==5 else (255,255,0)
        d.line([(w*i/10,0),(w*i/10,h)],fill=c); d.line([(0,h*i/10),(w,h*i/10)],fill=c)
    return im
rows=[]
for a in sys.argv[2:]:
    parts=a.split(':'); ph=parts[0]; c,t=parts[1].split('@'); fit=None
    if len(parts)>2: fit=[float(x) for x in parts[2].split('=')[1].split(',')]
    P=Image.open(f'{J}/photos/2G2A{ph}.jpg').convert('RGB')
    iw,ih=P.size
    if fit:
        cx,cy,fw=fit; cw=min(iw*fw,ih*9/16); ch=min(ih,iw*fw*16/9)
        x=max(0,min(iw-cw,iw*cx-cw/2)); y=max(0,min(ih-ch,ih*cy-ch/2))
        F=P.crop((int(x),int(y),int(x+cw),int(y+ch)))
    else:
        cw=ih*9/16; F=P.crop((int((iw-cw)/2),0,int((iw+cw)/2),ih))
    f=glob.glob(f'{J}/raw/'+os.environ.get('GLOB','A_0021C{c}A*.MP4').replace('{c}',c)+'')[0]
    p=subprocess.run(['ffmpeg','-v','error','-ss',t,'-i',f,'-frames:v','1','-vf',os.environ.get('ROT','transpose=2')+',crop=1080:1920','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
    V=Image.open(io.BytesIO(p)).convert('RGB')
    P.thumbnail((400,600)); F=F.resize((338,600)); V=V.resize((338,600))
    row=Image.new('RGB',(400+338*2+20,600))
    row.paste(grid(P),(0,0)); row.paste(grid(F),(410,0)); row.paste(grid(V),(758,0))
    ImageDraw.Draw(row).text((4,4),f'{ph} / {c}@{t} fit={fit}',fill=(0,255,0))
    rows.append(row)
out=Image.new('RGB',(rows[0].width,600*len(rows)))
for i,r in enumerate(rows): out.paste(r,(0,600*i))
out.save(sys.argv[1],quality=85)
