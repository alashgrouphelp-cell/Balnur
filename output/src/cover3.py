import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
FD='/tmp/claude-0/s/255900576346/scratchpad/fonts/'
def F(w,s): return ImageFont.truetype(FD+f'M{w}.ttf',s)
W,H=1080,1920; WHITE=(255,255,255); NAVY=(27,52,104)
src,out=sys.argv[1:3]; L1,L2,P=(sys.argv[3:6] if len(sys.argv)>5 else ('ИНТЕРЬЕРГЕ','СӘЙКЕС ЕСІК','ТАҢДАҢЫЗ!'))
im=Image.open(src).convert('RGB')
s=H/im.height; im=im.resize((round(im.width*s),H),Image.LANCZOS)
x0=(im.width-W)//2; img=im.crop((x0,0,x0+W,H))
a=np.asarray(img).astype(np.float32); y=np.arange(H)[:,None]
g=np.clip((y-820)/(1700-820),0,1); g=(g*g*(3-2*g))*float(os.environ.get('GS','0.88'))
g=g[...,None]; a=a*(1-g)+np.array([int(v) for v in os.environ.get('GC','8,8,14').split(',')])*g
img=Image.fromarray(np.clip(a,0,255).astype(np.uint8)); d=ImageDraw.Draw(img)
def ctext(s,font,cy,track=0):
    w=sum(font.getlength(c) for c in s)+track*(len(s)-1); x=W/2-w/2
    for c in s: d.text((x,cy),c,font=font,fill=WHITE,anchor='lm'); x+=font.getlength(c)+track
f=F(800,92)
while max(f.getlength(L1),f.getlength(L2))>900: f=F(800,f.size-2)
ctext(L1,f,1210); ctext(L2,f,1310)
pf=F(700,44); t=P; pw=pf.getlength(t)+80; ph=88; cy=1438
d.rounded_rectangle((W/2-pw/2,cy-ph/2,W/2+pw/2,cy+ph/2),20,fill=NAVY,outline=(150,170,215),width=3)
ctext(t,pf,cy+2)
sf=F(700,36); ctext('SHEF',sf,1580,track=2); ctext('DOORS',sf,1620,track=2)
img.save(out,quality=95)
