set -e
U=/root/.claude/uploads/947b96b0-3741-5b0a-b923-42d6bb54666a
C1=$U/9ae84025-IMG_4342.mov; C2=$U/8f67f528-IMG_4346.mov; C4=$U/5335f05e-IMG_4356.mov
cd /tmp/claude-0/s/255900576346/scratchpad/w/seg
G="eq=contrast=1.05:saturation=1.07:gamma=0.98,colorbalance=rm=0.02:gm=0.0:bm=-0.02:rh=0.02:bh=-0.02,unsharp=5:5:0.4"
OUT="-an -r 30 -c:v libx264 -preset fast -crf 14 -pix_fmt yuv420p"
# name src start dur x0 x1 y w h  (pan x0->x1)
crop(){ ffmpeg -v error -y -ss $3 -t $4 -i $2 -vf "crop=$8:$9:'$5+($6-$5)*t/$4':$7,scale=1080:1920:flags=lanczos,$G,fps=30" $OUT $1.mp4; }
blur(){ ffmpeg -v error -y -ss $3 -t $4 -i $2 -vf "scale=1080:1920,boxblur=28:2,eq=brightness=-0.04:saturation=0.9,$G,fps=30" $OUT $1.mp4; }
full(){ ffmpeg -v error -y -ss $3 -t $4 -i $2 -vf "scale=1080:1920:flags=lanczos,$G,fps=30" $OUT $1.mp4; }
full A1 $C1 0.20 3.80
full A2 $C2 0.50 5.55
crop B1 $C1 0.30 1.30 0 120 0 900 1600
crop B2 $C2 0.20 2.15 300 360 0 750 1333
crop B3 $C4 5.80 3.05 0 60 0 700 1244
blur B4 $C2 2.40 2.90
crop B5 $C4 0.00 2.65 1260 1200 0 844 1500
crop B6 $C1 2.00 2.00 0 90 0 844 1500
blur B7 $C4 3.00 2.10
full A4 $C4 0.15 9.15
for f in *.mp4; do echo $f $(ffprobe -v error -show_entries format=duration -of csv=p=0 $f); done

# --- v2: added showroom clips IMG_8912 / IMG_8916 / IMG_8917 as cutaways ---
# B1 = IMG_8912 (1.95s push-in), B2 = 4346 panel crop 1.5s, B3 = IMG_8916 stretched to 3.05s,
# B4 = IMG_8917 blurred+darkened (savings card bg), B7 = IMG_8916 blurred+darkened (New Year card bg),
# end card bg = last frame of IMG_8912 (seg/endsrc.png)

# --- v3: enamel close-ups cut from 4K IMG_8916 / IMG_8917, crop tracks the camera tilt ---
# CU1 (8917 1.8s+1.35s): black handle + grooved panel  -> cutaway on "эмалированные двери" (5.40-6.75)
# CU3 (8916 1.3s+1.5s): grooved enamel panel macro      -> "эмалированное покрытие"
# CU2 (8916 0.35s+2.45s, slowed to 2.65s): silver handle + mouldings -> "обновляйте интерьер без лишних затрат"

# --- v4: IMG_0391 / IMG_1935 added as silent cutaways ---
# R1 = IMG_0391 src 6.0-7.75 (corridor dolly) on "Ждём вас в нашем шоуруме" (25.50-27.25), A4 resumes with 1.75s offset
# R2 = IMG_1935 src 2.0-4.0 (push-in to glass doors, 720p upscaled) replaces B6 on "Успейте воспользоваться"
