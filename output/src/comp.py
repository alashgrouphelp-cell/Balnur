import subprocess, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
TOTAL = 38.65
NF = int(round(TOTAL * FPS))
SEG = '/tmp/claude-0/s/255900576346/scratchpad/w/seg/'
FD = '/usr/share/fonts/opentype/inter/'
def F(name, size): return ImageFont.truetype(FD + name, size)

GOLD = (255, 201, 74); RED = (235, 59, 59); WHITE = (255, 255, 255); GREEN = (37, 211, 102)

# ---------------- timeline of base footage ----------------
# (file, start_t, end_t, kind)
timeline = [('A1', 0.00, 3.80, 'a'), ('A2', 3.80, 5.40, 'a'), ('CU1', 5.40, 6.75, 'b'), ('A2', 6.75, 9.35, 'a', 2.95)]
L0 = 9.35
for name, a, b in [('B1', 0, 1.95), ('CU3', 1.95, 3.45), ('B3', 3.45, 6.50), ('B4', 6.50, 9.40),
                   ('CU2', 9.40, 12.05), ('R2', 12.05, 14.05), ('B7', 14.05, 16.15)]:
    timeline.append((name, L0 + a, L0 + b, 'b'))
timeline += [('R1', 25.50, 27.25, 'b'), ('A4', 27.25, 34.65, 'a', 1.75)]
END_T = 34.65

def read_frames(name):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', SEG + name + '.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       stdout=subprocess.PIPE, check=True)
    a = np.frombuffer(p.stdout, np.uint8)
    return a.reshape(-1, H, W, 3)

# ---------------- helpers ----------------
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def clamp01(x): return min(max(x, 0.0), 1.0)

def text_img(runs, font, tracking=0, shadow=0.35, blur=5, off=3):
    """runs: list of (text, color). returns RGBA with soft subtle shadow"""
    # measure
    widths = []
    total = 0
    for txt, col in runs:
        w = 0
        for ch in txt:
            w += font.getlength(ch) + tracking
        widths.append(w); total += w
    asc, desc = font.getmetrics()
    pad = blur * 3 + off
    w = int(total - tracking + pad * 2); h = asc + desc + pad * 2
    txt_l = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt_l)
    x = pad
    for txt, col in runs:
        for ch in txt:
            d.text((x, pad), ch, font=font, fill=col + (255,))
            x += font.getlength(ch) + tracking
    if shadow > 0:
        a = txt_l.split()[3].filter(ImageFilter.GaussianBlur(blur))
        a = a.point(lambda v: int(v * shadow))
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); sh.putalpha(a)
        out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        out.alpha_composite(sh, (0, off))
        out.alpha_composite(txt_l)
        return out
    return txt_l

def paste(base, im, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 0.002:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if alpha < 0.999:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def rrect(w, h, r, fill, outline=None, ow=0, shadow=0.0):
    pad = 30 if shadow else 0
    im = Image.new('RGBA', (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        s = Image.new('L', im.size, 0); ImageDraw.Draw(s).rounded_rectangle((pad, pad + 8, pad + w, pad + h + 8), r, fill=int(255 * shadow))
        s = s.filter(ImageFilter.GaussianBlur(14)); sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(s); im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill, outline=outline, width=ow)
    return im

def compose(card, items):
    """items: list of (img, cx, cy) relative to card"""
    for im, cx, cy in items:
        card.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return card

# ---------------- subtitles ----------------
# word timings (final timeline seconds) from ASR token timestamps
subs_words = [
    # clip 1 (offset: t = src - 0.20)
    (0.24, 'Компания'), (0.92, 'SHEF DOORS*'), (1.60, 'запускает'), (2.24, 'новогоднюю*'), (3.08, 'акцию!*'),
]
c2 = 3.80 - 0.50
subs_words += [(c2 + s, w) for s, w in [(0.64, 'Только*'), (1.12, 'до*'), (1.36, 'Нового*'), (1.76, 'года!*'),
                                         (2.16, 'Эмалированные'), (3.04, 'двери'), (3.48, 'всего'), (3.88, 'за'), (4.12, '25 000 ₸*')]]
c3 = 9.35 - 0.30
subs_words += [(c3 + s, w) for s, w in [(0.48, 'Стильный'), (1.04, 'дизайн,'), (1.64, 'качественное'), (2.36, 'эмалированное*'), (3.20, 'покрытие'),
                                         (3.80, 'и'), (4.00, 'выгодная*'), (4.52, 'цена*'), (4.92, 'напрямую'), (5.64, 'от'), (5.84, 'производителя.'),
                                         (6.96, 'Экономьте'), (7.64, '7 000 ₸*'), (8.72, 'на'), (8.92, 'каждой'), (9.32, 'двери'),
                                         (9.72, 'и'), (9.84, 'обновляйте'), (10.48, 'интерьер'), (11.00, 'без'), (11.24, 'лишних'), (11.68, 'затрат.'),
                                         (12.40, 'Успейте'), (13.00, 'воспользоваться'), (13.76, 'специальным'), (14.40, 'предложением'),
                                         (15.16, 'до*'), (15.32, 'Нового*'), (15.76, 'года!*')]]
c4 = 25.50 - 0.15
subs_words += [(c4 + s, w) for s, w in [(0.36, 'Ждём'), (0.72, 'вас'), (0.96, 'в'), (1.08, 'нашем'), (1.40, 'шоуруме'),
                                         (2.00, 'по'), (2.20, 'адресу:'), (2.64, 'г.'), (2.64, 'Шымкент,'), (3.64, 'ул.'), (3.96, 'Капал'), (4.36, 'батыра,'),
                                         (4.88, '5,'), (5.16, '123Б.'), (6.40, 'Для'), (6.64, 'заказа'), (7.04, 'и'), (7.20, 'консультаций'),
                                         (7.88, 'пишите'), (8.32, 'нам'), (8.56, 'в'), (8.60, 'WhatsApp!*')]]
# phrase groups (indices into subs_words, as counts)
groups_sizes = [2, 3,  4, 2, 2, 1,  2, 3, 3, 3,  2, 3, 3, 3, 2, 2, 3,  5, 4, 5, 4, 4]
# end times (when phrase should disappear) — at next phrase start or after speech pause
phrases = []
i = 0
for n in groups_sizes:
    ws = subs_words[i:i + n]; i += n
    phrases.append([ws[0][0], None, ws])
assert i == len(subs_words), (i, len(subs_words))
speech_end = {3.80: 3.62, 9.35: 9.00, 25.50: 25.05, 34.65: 34.25}
for k, p in enumerate(phrases):
    nxt = phrases[k + 1][0] if k + 1 < len(phrases) else 99
    last = p[2][-1][0]
    p[1] = min(nxt, last + 0.75)
    for seg_end, sp_end in speech_end.items():
        if p[0] < seg_end <= nxt: p[1] = min(nxt, max(sp_end, last + 0.45))
    p[0] = max(0.0, p[0] - 0.08)

SUB_FONT = F('InterDisplay-Bold.otf', 62)
SUB_Y = 1395
SUB_MAXW = 880

def build_phrase_img(ws):
    tokens = []
    for _, w in ws:
        hl = w.endswith('*'); w = w.rstrip('*')
        col = GOLD if hl else WHITE
        if w.startswith('25 000') or w.startswith('7 000'): col = GOLD
        tokens.append((w, col))
    # line wrap
    space = SUB_FONT.getlength(' ')
    lines = [[]]; lw = 0
    for w, c in tokens:
        ww = SUB_FONT.getlength(w)
        if lines[-1] and lw + space + ww > SUB_MAXW:
            lines.append([]); lw = 0
        lw += (space if lines[-1] else 0) + ww; lines[-1].append((w, c))
    imgs = []
    for ln in lines:
        runs = []
        for j, (w, c) in enumerate(ln):
            runs.append(((' ' if j else '') + w, c))
        imgs.append(text_img(runs, SUB_FONT, shadow=0.45, blur=6, off=3))
    lh = 78
    wmax = max(im.width for im in imgs); hh = imgs[0].height + lh * (len(imgs) - 1)
    out = Image.new('RGBA', (wmax, hh), (0, 0, 0, 0))
    for j, im in enumerate(imgs):
        out.alpha_composite(im, ((wmax - im.width) // 2, j * lh))
    return out

phrase_imgs = [build_phrase_img(p[2]) for p in phrases]

def draw_subs(frame, t):
    for k, (a, b, ws) in enumerate(phrases):
        if a <= t < b:
            im = phrase_imgs[k]
            p = ease_out((t - a) / 0.22)
            fo = clamp01((b - t) / 0.12)
            paste(frame, im, W / 2, SUB_Y + 22 * (1 - p), alpha=p * fo, scale=0.94 + 0.06 * p)

# ---------------- snow ----------------
rng = np.random.default_rng(3)
NS = 70
snow = dict(x=rng.uniform(0, W, NS), y=rng.uniform(-H, H, NS), r=rng.uniform(2.5, 7.5, NS),
            vy=rng.uniform(60, 150, NS), ph=rng.uniform(0, 6.28, NS), a=rng.uniform(0.45, 0.9, NS))
def draw_snow(frame, t, strength):
    if strength <= 0: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ys = (snow['y'] + snow['vy'] * t) % (H + 40) - 20
    xs = snow['x'] + 25 * np.sin(t * 0.9 + snow['ph'])
    for x, y, r, a in zip(xs, ys, snow['r'], snow['a']):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a * strength)))
    lay = lay.filter(ImageFilter.GaussianBlur(1.2))
    frame.alpha_composite(lay)

def snow_strength(t):
    def win(a, b, f=0.5): return clamp01(min((t - a) / f, (b - t) / f))
    return max(win(0.0, 3.8) * 0.55, win(23.40, 25.5) * 0.8, win(34.65, 40, 0.6) * 0.7)

# ---------------- bottom gradient (cinematic, subtle) ----------------
def make_grad(maxa):
    g = np.zeros((H, W, 4), np.uint8)
    y = np.arange(H)
    a = np.clip((y - 1080) / (1920 - 1080), 0, 1) ** 1.3 * maxa
    g[:, :, 3] = (a * 255).astype(np.uint8)[:, None]
    return Image.fromarray(g, 'RGBA')
GRAD_A = make_grad(0.42)
GRAD_B = make_grad(0.62)

# ---------------- graphics ----------------
# Hook badge
hook_txt = text_img([('ТОЛЬКО ДО НОВОГО ГОДА!', WHITE)], F('InterDisplay-Black.otf', 58), tracking=1, shadow=0)
hw, hh = hook_txt.width + 50, 112
hook = rrect(hw, hh, 64, (214, 38, 50, 245), shadow=0.35)
hook = compose(hook, [(hook_txt, hook.width / 2, hook.height / 2 + 2)])
hook_sub = text_img([('НОВОГОДНЯЯ АКЦИЯ ', WHITE), ('SHEF DOORS', GOLD)], F('InterDisplay-Bold.otf', 44), tracking=3, shadow=0.55, blur=5)

def draw_hook(frame, t):
    # in A1 (0 - 3.8), shrinks away at 3.8
    if t > 4.15: return
    p = ease_back((t - 0.15) / 0.45)
    out = clamp01((4.1 - t) / 0.3)
    paste(frame, hook, W / 2, 330, alpha=clamp01((t - 0.15) / 0.15) * out, scale=max(0.01, p) * (0.9 + 0.1 * out))
    p2 = ease_out((t - 0.9) / 0.4)

# Price card
lbl_font = F('InterDisplay-SemiBold.otf', 40)
price_lbl = text_img([('ЭМАЛИРОВАННЫЕ ДВЕРИ', WHITE)], lbl_font, tracking=4, shadow=0)
old_price = text_img([('32 000 ₸', (215, 215, 220))], F('InterDisplay-Bold.otf', 76), shadow=0)
new_price = text_img([('25 000 ₸', GOLD)], F('InterDisplay-Black.otf', 150), shadow=0)
only_txt = text_img([('ТОЛЬКО ДО НОВОГО ГОДА', WHITE)], F('InterDisplay-Bold.otf', 34), tracking=4, shadow=0)
PC_W, PC_H = 800, 430
price_bg = rrect(PC_W, PC_H, 44, (24, 22, 26, 215), outline=GOLD + (200,), ow=3, shadow=0.35)

def draw_price(frame, t):
    a0, a1 = 5.35, 9.35
    if not (a0 <= t < a1 + 0.3): return
    p = ease_back((t - a0) / 0.45); fo = clamp01((a1 + 0.25 - t) / 0.25)
    card = price_bg.copy(); cx0 = card.width / 2; top = 30
    compose(card, [(price_lbl, cx0, top + 62)])
    # old price with strike
    op_y = top + 140
    oa = 1.0 if t < 7.42 else 1 - 0.45 * ease_out((t - 7.42) / 0.3)
    op = old_price.copy()
    if oa < 1: op.putalpha(op.split()[3].point(lambda v: int(v * oa)))
    card.alpha_composite(op, (int(cx0 - op.width / 2), int(op_y - op.height / 2)))
    s = ease_out((t - 6.80) / 0.35)
    if s > 0:
        d = ImageDraw.Draw(card)
        x0 = cx0 - op.width / 2 + 20; x1 = cx0 + op.width / 2 - 20
        d.line((x0, op_y + 10, x0 + (x1 - x0) * s, op_y - 4 + 10 - 10 * s), fill=RED + (255,), width=9)
    # new price
    q = ease_back((t - 7.42) / 0.5)
    if t >= 7.42:
        npi = new_price
        sc = max(0.01, q)
        im = npi.resize((max(1, int(npi.width * sc)), max(1, int(npi.height * sc))), Image.BICUBIC)
        card.alpha_composite(im, (int(cx0 - im.width / 2), int(top + 285 - im.height / 2)))
    if t >= 7.9:
        o = ease_out((t - 7.9) / 0.4)
        oi = only_txt.copy(); oi.putalpha(oi.split()[3].point(lambda v: int(v * o)))
        card.alpha_composite(oi, (int(cx0 - oi.width / 2), int(top + 395 - oi.height / 2)))
    paste(frame, card, W / 2, 420, alpha=clamp01((t - a0) / 0.15) * fo, scale=max(0.01, 0.85 + 0.15 * p))

# Savings card (B4: 15.85 - 18.75)
sv1 = text_img([('ЭКОНОМИЯ', WHITE)], F('InterDisplay-Black.otf', 96), tracking=6, shadow=0.5, blur=8)
sv2 = text_img([('7 000 ₸', GOLD)], F('InterDisplay-Black.otf', 210), shadow=0.5, blur=10, off=4)
sv3 = text_img([('НА КАЖДОЙ ДВЕРИ', WHITE)], F('InterDisplay-Bold.otf', 70), tracking=5, shadow=0.5, blur=8)
def draw_savings(frame, t):
    a, b = 15.85, 18.75
    if not (a <= t < b + 0.05): return
    fo = clamp01((b - t) / 0.25)
    p1 = ease_out((t - a - 0.05) / 0.35)
    paste(frame, sv1, W / 2 - 120 * (1 - p1), 640, alpha=p1 * fo)
    p2 = ease_back((t - 16.69) / 0.5)
    if t >= 16.69: paste(frame, sv2, W / 2, 840, alpha=clamp01((t - 16.69) / 0.12) * fo, scale=max(0.01, p2))
    p3 = ease_out((t - 17.95) / 0.35)
    paste(frame, sv3, W / 2 + 120 * (1 - p3), 1040, alpha=p3 * fo)
    # thin gold lines
    if p1 > 0:
        d = ImageDraw.Draw(frame); L = 300 * p1 * fo
        d.line((W / 2 - L, 545, W / 2 + L, 545), fill=GOLD + (int(230 * fo),), width=4)
        d.line((W / 2 - L, 1125, W / 2 + L, 1125), fill=GOLD + (int(230 * fo),), width=4)

# New year card (B7: 23.40 - 25.50)
ny1 = text_img([('УСПЕЙТЕ', WHITE)], F('InterDisplay-Bold.otf', 72), tracking=10, shadow=0.5, blur=8)
ny2 = text_img([('ДО НОВОГО', GOLD)], F('InterDisplay-Black.otf', 132), shadow=0.5, blur=10, off=4)
ny3 = text_img([('ГОДА!', GOLD)], F('InterDisplay-Black.otf', 132), shadow=0.5, blur=10, off=4)
def draw_ny(frame, t):
    a, b = 23.40, 25.50
    if not (a <= t < b + 0.05): return
    fo = clamp01((b - t) / 0.2)
    p1 = ease_out((t - a - 0.05) / 0.35)
    paste(frame, ny1, W / 2, 660 + 25 * (1 - p1), alpha=p1 * fo)
    p2 = ease_back((t - 24.21) / 0.45)
    if t >= 24.21:
        paste(frame, ny2, W / 2, 830, alpha=clamp01((t - 24.21) / 0.12) * fo, scale=max(0.01, p2))
        paste(frame, ny3, W / 2, 990, alpha=clamp01((t - 24.35) / 0.12) * fo, scale=max(0.01, ease_back((t - 24.35) / 0.45)))

# icons
def pin_icon(sz, col):
    S = sz * 4; im = Image.new('RGBA', (S, int(S * 1.3)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = S / 2
    d.ellipse((0, 0, S, S), fill=col + (255,))
    d.polygon([(S * 0.12, r * 1.35), (S * 0.88, r * 1.35), (S / 2, S * 1.28)], fill=col + (255,))
    d.ellipse((S * 0.32, S * 0.32, S * 0.68, S * 0.68), fill=(0, 0, 0, 0))
    return im.resize((sz, int(sz * 1.3)), Image.LANCZOS)

def wa_icon(sz):
    S = sz * 4; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, S - 1, S - 1), fill=GREEN + (255,))
    # speech bubble ring
    m = S * 0.2; lw = int(S * 0.055)
    d.ellipse((m, m, S - m, S - m), outline=WHITE + (255,), width=lw)
    d.polygon([(S * 0.27, S * 0.66), (S * 0.21, S * 0.82), (S * 0.38, S * 0.76)], fill=WHITE + (255,))
    # handset: thick arc + end blobs
    c = S / 2; rr = S * 0.16
    hs = Image.new('RGBA', (S, S), (0, 0, 0, 0)); hd = ImageDraw.Draw(hs)
    hd.arc((c - rr, c - rr, c + rr, c + rr), 100, 260, fill=WHITE + (255,), width=int(S * 0.07))
    for ang in (100, 260):
        x = c + rr * math.cos(math.radians(ang)) * 0.95; y = c + rr * math.sin(math.radians(ang)) * 0.95
        e = S * 0.055; hd.ellipse((x - e, y - e, x + e, y + e), fill=WHITE + (255,))
    hs = hs.rotate(-40, center=(c, c), resample=Image.BICUBIC)
    im.alpha_composite(hs)
    return im.resize((sz, sz), Image.LANCZOS)

# Address chip (A4 27.30 - 34.65)
addr_font = F('InterDisplay-SemiBold.otf', 46)
addr1 = text_img([('г. Шымкент', WHITE)], F('InterDisplay-Bold.otf', 52), shadow=0)
addr2 = text_img([('ул. Капал батыра, 5, 123Б', WHITE)], addr_font, shadow=0)
pin = pin_icon(54, GOLD)
AC_W, AC_H = 760, 190
addr_card = rrect(AC_W, AC_H, 36, (24, 22, 26, 205), outline=GOLD + (170,), ow=2, shadow=0.3)
compose(addr_card, [(pin, 30 + 80, 30 + AC_H / 2), (addr1, 30 + 140 + addr1.width / 2, 30 + 62), (addr2, 30 + 140 + addr2.width / 2, 30 + 128)])
wa_big = wa_icon(150)
wa_txt = text_img([('WhatsApp', WHITE)], F('InterDisplay-Bold.otf', 54), shadow=0.55, blur=6)

def draw_addr(frame, t):
    a, b = 27.30, 34.65
    if not (a <= t < b + 0.3): return
    fo = clamp01((b + 0.25 - t) / 0.25)
    p = ease_out((t - a) / 0.4)
    paste(frame, addr_card, W / 2 + 0 * (1 - p), 360 - 40 * (1 - p), alpha=p * fo)
    if t >= 33.20:
        q = ease_back((t - 33.20) / 0.45)
        paste(frame, wa_big, W / 2, 600, alpha=clamp01((t - 33.2) / 0.1) * fo, scale=max(0.01, q))

# End card
end_logo = text_img([('SHEF DOORS', WHITE)], F('InterDisplay-Black.otf', 128), tracking=14, shadow=0.5, blur=10, off=4)
end_tag = text_img([('ЭМАЛИРОВАННЫЕ ДВЕРИ', (235, 228, 214))], F('InterDisplay-Medium.otf', 40), tracking=9, shadow=0.4)
end_price = text_img([('25 000 ₸', GOLD)], F('InterDisplay-Black.otf', 140), shadow=0.5, blur=10, off=4)
end_badge_t = text_img([('ТОЛЬКО ДО НОВОГО ГОДА!', WHITE)], F('InterDisplay-Black.otf', 52), tracking=1, shadow=0)
end_badge = rrect(end_badge_t.width + 30, 100, 50, (214, 38, 50, 250), shadow=0.3)
compose(end_badge, [(end_badge_t, end_badge.width / 2, end_badge.height / 2 + 2)])
end_addr1 = text_img([('г. Шымкент, ул. Капал батыра, 5, 123Б', WHITE)], F('InterDisplay-SemiBold.otf', 44), shadow=0.45)
end_pin = pin_icon(40, GOLD)
end_wa = wa_icon(120)
end_wa_t1 = text_img([('Для заказа и консультации', WHITE)], F('InterDisplay-SemiBold.otf', 44), shadow=0.45)
end_wa_t2 = text_img([('пишите в ', WHITE), ('WhatsApp!', GREEN)], F('InterDisplay-Bold.otf', 52), shadow=0.45)

def draw_end(frame, t):
    a = END_T
    if t < a: return
    def ap(d, dur=0.45): return ease_out((t - a - d) / dur)
    p = ap(0.25, 0.6)
    paste(frame, end_logo, W / 2, 420, alpha=p, scale=0.92 + 0.08 * p)
    d = ImageDraw.Draw(frame); Lh = 330 * ap(0.4, 0.6)
    d.line((W / 2 - Lh, 330, W / 2 + Lh, 330), fill=GOLD + (230,), width=3)
    d.line((W / 2 - Lh, 510, W / 2 + Lh, 510), fill=GOLD + (230,), width=3)
    q = ap(0.6); paste(frame, end_tag, W / 2, 580 + 20 * (1 - q), alpha=q)
    q = ap(0.75); paste(frame, end_price, W / 2, 700, alpha=q, scale=max(0.01, ease_back((t - a - 0.75) / 0.5)))
    q = ap(1.0); paste(frame, end_badge, W / 2, 870, alpha=q, scale=max(0.01, ease_back((t - a - 1.0) / 0.5)))
    q = ap(1.3)
    tw = end_pin.width + 16 + end_addr1.width
    paste(frame, end_pin, W / 2 - tw / 2 + end_pin.width / 2, 1035 + 20 * (1 - q), alpha=q)
    paste(frame, end_addr1, W / 2 - tw / 2 + end_pin.width + 16 + end_addr1.width / 2, 1040 + 20 * (1 - q), alpha=q)
    q = ap(1.6, 0.5)
    paste(frame, end_wa, W / 2, 1195, alpha=q, scale=max(0.01, ease_back((t - a - 1.6) / 0.5)))
    q = ap(1.8); paste(frame, end_wa_t1, W / 2, 1330 + 20 * (1 - q), alpha=q)
    q = ap(1.95); paste(frame, end_wa_t2, W / 2, 1400 + 20 * (1 - q), alpha=q)

# ---------------- render ----------------
def main(only=None):
    cache = {}
    out_path = sys.argv[1]
    frames_to_render = only if only is not None else range(NF)
    enc = None
    if only is None:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-i', '/tmp/claude-0/s/255900576346/scratchpad/w/aud/mix.wav',
                                '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high',
                                '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                                '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-t', str(TOTAL), out_path], stdin=subprocess.PIPE)
    endbg = None
    prev_last = None
    for fi in frames_to_render:
        t = fi / FPS
        if t >= END_T:
            if endbg is None:
                last = Image.open(SEG + 'endsrc.png').convert('RGB')
                endbg = last.filter(ImageFilter.GaussianBlur(26))
                arr = np.asarray(endbg).astype(np.float32)
                arr = arr * 0.42 + np.array([18, 10, 6]) ; endbg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                cache.clear()
            # cross-fade from live A4 last frame into the end background
            k = clamp01((t - END_T) / 0.35)
            base = Image.blend(Image.fromarray(read_cached(cache, 'A4')[-1]), endbg, k) if k < 1 else endbg
            frame = base.convert('RGBA')
        else:
            for si, ent in enumerate(timeline):
                name, a, b, kind = ent[:4]; off = ent[4] if len(ent) > 4 else 0.0
                if a <= t < b: break
            fr = read_cached(cache, name)
            idx = min(int(round((t - a + off) * FPS)), len(fr) - 1)
            img = Image.fromarray(fr[idx])
            # short dissolve between consecutive B-roll shots
            if si > 0 and t - a < 0.2 and timeline[si - 1][3] == 'b' and kind == 'b':
                pf = read_cached(cache, timeline[si - 1][0])
                img = Image.blend(Image.fromarray(pf[-1]), img, (t - a) / 0.2)
            # subtle punch-in for A-roll start
            if kind == 'a':
                z = 1.0 + 0.035 * clamp01(1 - (t - a) / 0.5) ** 2 + 0.02 * (t - a) / (b - a)
                if z > 1.001:
                    cw, ch = W / z, H / z
                    img = img.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) * 0.35, (W + cw) / 2, (H - ch) * 0.35 + ch))
            frame = img.convert('RGBA')
            frame.alpha_composite(GRAD_B if kind == 'b' else GRAD_A)
        draw_snow(frame, t, snow_strength(t))
        draw_hook(frame, t); draw_price(frame, t); draw_savings(frame, t); draw_ny(frame, t); draw_addr(frame, t); draw_end(frame, t)
        draw_subs(frame, t)
        rgb = frame.convert('RGB')
        if enc: enc.stdin.write(rgb.tobytes())
        else: rgb.save(out_path % fi, quality=88)
        if fi % 150 == 0: print('frame', fi, flush=True)
    if enc: enc.stdin.close(); enc.wait()

def read_cached(cache, name):
    if name not in cache:
        # keep at most 3 segments in memory
        if len(cache) >= 3: cache.pop(next(iter(cache)))
        cache[name] = read_frames(name)
    return cache[name]

if __name__ == '__main__':
    if len(sys.argv) > 2:
        main([int(x) for x in sys.argv[2].split(',')])
    else:
        main()
