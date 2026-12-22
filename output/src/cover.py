import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
FD='/usr/share/fonts/opentype/inter/'
def F(n,s): return ImageFont.truetype(FD+n,s)
W,H=1080,1920; GOLD=(255,201,74); WHITE=(255,255,255); RED=(214,38,50)
src, out, lang = sys.argv[1], sys.argv[2], sys.argv[3]
T = {'ru': dict(badge='ТОЛЬКО ДО НОВОГО ГОДА!', l1='ЭКОНОМЬТЕ', l3='НА КАЖДОЙ ДВЕРИ', b2='Эмалированные двери', addr='г. Шымкент, ул. Капал батыра, 5, 123Б'),
     'kz': dict(badge='ЖАҢА ЖЫЛҒА ДЕЙІН ҒАНА!', l1='ҮНЕМДЕҢІЗ', l3='ӘР ЕСІКТЕН', b2='Эмальді есіктер', addr='Шымкент қ., Қапал батыр к-сі, 5, 123Б')}[lang]
img=Image.open(src).convert('RGB').resize((W,H),Image.LANCZOS)
img=ImageEnhance.Brightness(img).enhance(1.10); img=ImageEnhance.Contrast(img).enhance(1.10); img=ImageEnhance.Color(img).enhance(1.06)
a=np.asarray(img).astype(np.float32); a[...,0]*=1.02; a[...,2]*=0.97
y=np.arange(H)[:,None]
top=np.clip(1-(y/960),0,1)**1.5*0.86          # dark at top for headline
bot=np.clip((y-1380)/(H-1380),0,1)**1.1*0.85   # dark at bottom for brand
dark=np.maximum(top,bot)[...,None]
a=a*(1-dark)+np.array([14,10,8])*dark
img=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).convert('RGBA')
d=ImageDraw.Draw(img)
def text(s,font,col,cy,track=0,shadow=0.5,blur=8,cx=W/2):
    w=sum(font.getlength(c)+track for c in s)-track; asc,des=font.getmetrics(); pad=blur*3
    L=Image.new('RGBA',(int(w)+pad*2,asc+des+pad*2),(0,0,0,0)); dd=ImageDraw.Draw(L); x=pad
    for c in s: dd.text((x,pad),c,font=font,fill=col+(255,)); x+=font.getlength(c)+track
    if shadow:
        al=L.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v:int(v*shadow))
        S=Image.new('RGBA',L.size,(0,0,0,0)); S.putalpha(al); img.alpha_composite(S,(int(cx-L.width/2),int(cy-L.height/2)+4))
    img.alpha_composite(L,(int(cx-L.width/2),int(cy-L.height/2)))
    return w
# red badge
bf=F('InterDisplay-Black.otf',50); bw=bf.getlength(T['badge'])+70
d.rounded_rectangle((W/2-bw/2,215,W/2+bw/2,307),46,fill=RED+(255,))
text(T['badge'],bf,WHITE,262,shadow=0)
text(T['l1'],F('InterDisplay-Black.otf',118),WHITE,430,track=8)
# huge price with soft gold glow
pf=F('InterDisplay-Black.otf',232)
glow=Image.new('RGBA',(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow); s='7 000 ₸'
gw=pf.getlength(s); gd.text((W/2-gw/2,535),s,font=pf,fill=GOLD+(150,)); glow=glow.filter(ImageFilter.GaussianBlur(30)); img.alpha_composite(glow)
text(s,pf,GOLD,650,shadow=0.55,blur=12)
text(T['l3'],F('InterDisplay-Bold.otf',78),WHITE,830,track=6)
L=330; d=ImageDraw.Draw(img)
d.line((W/2-L,345,W/2+L,345),fill=GOLD+(230,),width=4); d.line((W/2-L,900,W/2+L,900),fill=GOLD+(230,),width=4)
# bottom brand block (inside 3:4 grid-safe zone)
text('SHEF DOORS',F('InterDisplay-Black.otf',104),WHITE,1505,track=12)
d.line((W/2-300,1575,W/2+300,1575),fill=GOLD+(220,),width=3)
f2=F('InterDisplay-SemiBold.otf',50); p2=F('InterDisplay-Black.otf',58)
w1=f2.getlength(T['b2']+'  ·  '); w2=p2.getlength('25 000 ₸'); x0=W/2-(w1+w2)/2
text(T['b2']+'  ·  ',f2,WHITE,1635,cx=x0+w1/2); text('25 000 ₸',p2,GOLD,1632,cx=x0+w1+w2/2)
text(T['addr'],F('InterDisplay-Medium.otf',38),(235,230,220),1720,shadow=0.6)
img.convert('RGB').save(out,quality=95)
