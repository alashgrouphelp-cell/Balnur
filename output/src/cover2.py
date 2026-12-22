import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
FD='/tmp/claude-0/s/255900576346/scratchpad/fonts/'
def F(w,s): return ImageFont.truetype(FD+f'M{w}.ttf',s)
W,H=1080,1920; WHITE=(255,255,255); NAVY=(27,52,104)
src,out,lang=sys.argv[1:4]
T={'kz':('ҮНЕМДЕҢІЗ','7 000 ₸','ӘР ЕСІКТЕН!'),'ru':('ЭКОНОМИЯ','7 000 ₸','НА КАЖДОЙ ДВЕРИ!')}[lang]
img=Image.open(src).convert('RGB')
# slight zoom so the doors fill the frame like the reference
img=img.resize((int(W*1.06),int(H*1.06)),Image.LANCZOS).crop((int(W*0.03),0,int(W*0.03)+W,H))
img=ImageEnhance.Brightness(img).enhance(1.05); img=ImageEnhance.Contrast(img).enhance(1.06)
a=np.asarray(img).astype(np.float32)
y=np.arange(H)[:,None]
g=np.clip((y-620)/(1600-620),0,1); g=(g*g*(3-2*g))*0.93   # smooth fade to near-black
g=g[...,None]; a=a*(1-g)+np.array([6,8,14])*g
img=Image.fromarray(np.clip(a,0,255).astype(np.uint8)); d=ImageDraw.Draw(img)
def ctext(s,font,cy,col=WHITE,track=0):
    w=sum(font.getlength(c) for c in s)+track*(len(s)-1)
    bb=font.getbbox('ЖH'); x=W/2-w/2
    for c in s:
        d.text((x,cy),c,font=font,fill=col,anchor='lm'); x+=font.getlength(c)+track
    return w
f1=F(800,132); f2=F(800,176)
# fit line 1 to width
while sum(f1.getlength(c) for c in T[0])>900: f1=F(800,f1.size-4)
ctext(T[0],f1,1025); ctext(T[1],f2,1168)
# pill
pf=F(700,52); pw=pf.getlength(T[2])+90; ph=104; cy=1330
d.rounded_rectangle((W/2-pw/2,cy-ph/2,W/2+pw/2,cy+ph/2),24,fill=NAVY+(255,),outline=(150,170,215),width=3)
ctext(T[2],pf,cy+2)
sf=F(700,44); ctext('SHEF',sf,1505,track=2); ctext('DOORS',sf,1553,track=2)
img.save(out,quality=95)
