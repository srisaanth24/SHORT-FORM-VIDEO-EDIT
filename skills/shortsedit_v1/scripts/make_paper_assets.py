"""Paper-cut assets in the old-notebook style, built from real paper textures (SubtlePatterns),
a real paperclip photo (Wikimedia Commons) and the official NotebookLM logo (LobeHub icons).
Every asset is an RGBA PNG with a soft baked drop shadow, saved to assets/paper/<name>.png."""
import os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A = 'assets'; OUT = 'assets/paper'; os.makedirs(OUT, exist_ok=True)
F = os.path.expanduser('~/.cache/professionalshotss/fonts/') + ''
rng = np.random.default_rng(11)

def font(name, size): return ImageFont.truetype(F + name, size)
def caveat(size, w=700):
    f = font('Caveat[wght].ttf', size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def poppins(style, size): return font(f'Poppins-{style}.ttf', size)

def tex(name, w, h, tint=(255, 255, 255), age=0.0):
    t = cv2.imread(f'{A}/{name}')[:, :, ::-1]
    reps = (h // t.shape[0] + 1, w // t.shape[1] + 1, 1)
    im = np.tile(t, reps)[:h, :w].astype(np.float32)
    im = im * (np.array(tint, np.float32) / 255.0)
    if age > 0:  # brown edge burn + blotches for old paper
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / (0.18 * min(w, h))
        burn = np.clip(1 - d, 0, 1) ** 1.6 * age
        blot = cv2.GaussianBlur(rng.random((h // 8 + 1, w // 8 + 1)).astype(np.float32), (0, 0), 3)
        blot = cv2.resize(blot, (w, h)) * age * 0.35
        k = 1 - (burn + blot)[:, :, None] * np.array([0.10, 0.28, 0.55], np.float32)
        im = im * k
    return np.clip(im, 0, 255).astype(np.uint8)

def torn_poly(w, h, sides='b', amp=9, step=7):
    """polygon of a rectangle whose listed sides (t/r/b/l) are torn."""
    def edge(p0, p1, torn):
        n = max(2, int(math.dist(p0, p1) / step))
        pts = []
        off = 0.0
        for i in range(n):
            u = i / n
            x = p0[0] + (p1[0] - p0[0]) * u; y = p0[1] + (p1[1] - p0[1]) * u
            if torn:
                off = 0.6 * off + rng.normal(0, amp * 0.6)
                nx, ny = -(p1[1] - p0[1]), (p1[0] - p0[0]); L = math.hypot(nx, ny)
                o = abs(off) + rng.random() * amp * 0.5
                x += nx / L * o; y += ny / L * o
            pts.append((x, y))
        return pts
    c = [(0, 0), (w, 0), (w, h), (0, h)]
    return (edge(c[0], c[1], 't' in sides) + edge(c[1], c[2], 'r' in sides) +
            edge(c[2], c[3], 'b' in sides) + edge(c[3], c[0], 'l' in sides))

def mask_from_poly(w, h, poly, ss=2):
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
    return m.resize((w, h), Image.LANCZOS)

def rgba(arr, mask):
    im = Image.fromarray(arr).convert('RGBA'); im.putalpha(mask); return im

def shadow(im, dx=7, dy=11, blur=11, op=0.38, pad=36):
    W, H = im.size
    out = Image.new('RGBA', (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: int(v * op))
    sh = Image.new('RGBA', im.size, (20, 14, 8, 0)); sh.putalpha(a)
    out.alpha_composite(sh, (pad + dx, pad + dy))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad))
    return out

def tape(w, h, color=(236, 222, 188), op=0.78):
    arr = tex('paper_fibers.png', w, h, color)
    poly = torn_poly(w, h, 'lr', amp=4, step=5)
    im = rgba(arr, mask_from_poly(w, h, poly).point(lambda v: int(v * op)))
    return im

def stick(base, piece, xy, rot=0):
    p = piece.rotate(rot, resample=Image.BICUBIC, expand=True)
    base.alpha_composite(p, (int(xy[0] - p.width / 2), int(xy[1] - p.height / 2)))

def grunge(mask_img, amount=0.35, seed=3):
    r = np.random.default_rng(seed)
    a = np.asarray(mask_img, np.float32) / 255
    n = cv2.GaussianBlur(r.random(a.shape).astype(np.float32), (0, 0), 1.6)
    n2 = cv2.GaussianBlur(r.random(a.shape).astype(np.float32), (0, 0), 6)
    keep = ((n * 0.6 + n2 * 0.4) > amount * 0.75).astype(np.float32)
    return Image.fromarray((a * (0.55 + 0.45 * keep) * 255).astype(np.uint8))

def save(im, name, sh=True):
    (shadow(im) if sh else im).save(f'{OUT}/{name}.png')

# 1. old notebook backdrop sheet ---------------------------------------------------------------
w, h = 990, 640
arr = tex('lined_paper.png', w, h, (246, 232, 200), age=0.9)
im = Image.fromarray(arr); d = ImageDraw.Draw(im)
for x in (118, 124): d.line([(x, 0), (x, h)], fill=(214, 86, 86), width=2)
d.text((150, 22), 'Study hack!', font=caveat(62), fill=(32, 64, 160))
d.line([(152, 92), (430, 86)], fill=(32, 64, 160), width=4)
mask = mask_from_poly(w, h, torn_poly(w, h, 'b', amp=11))
md = ImageDraw.Draw(mask)
for y in (150, 320, 490): md.ellipse([46, y - 17, 80, y + 17], fill=0)   # punch holes
sheet = rgba(np.asarray(im), mask)
stick(sheet, tape(170, 54), (70, 20), -28); stick(sheet, tape(170, 54), (w - 70, 22), 25)
save(sheet, 'backdrop')

# 2. PDF page ----------------------------------------------------------------------------------
w, h = 300, 390
im = Image.fromarray(tex('paper.png', w, h, (252, 250, 245))); d = ImageDraw.Draw(im)
d.rectangle([0, 0, w, 74], fill=(214, 40, 40))
d.text((24, 37), 'PDF', font=poppins('Black', 46), fill=(255, 255, 255), anchor='lm')
d.text((24, 112), 'English Notes', font=poppins('Bold', 30), fill=(30, 30, 34), anchor='lm')
for i, y in enumerate(range(150, 370, 26)):
    d.line([(24, y), (w - 24 - (60 if i % 3 == 2 else 0), y)], fill=(150, 150, 158), width=7)
mask = Image.new('L', (w, h), 255); ImageDraw.Draw(mask).polygon([(w - 54, h), (w, h - 54), (w, h)], fill=0)
pdf = rgba(np.asarray(im), mask)
ImageDraw.Draw(pdf).polygon([(w - 54, h), (w, h - 54), (w - 54, h - 54)], fill=(222, 216, 204, 255))
save(pdf, 'pdf')

# 3. NotebookLM card ---------------------------------------------------------------------------
w, h = 360, 330
im = Image.fromarray(tex('white_paperboard.png', w, h, (252, 249, 240))); card = im.convert('RGBA')
logo = Image.open(os.environ.get('NOTEBOOKLM_LOGO', 'assets/notebooklm.png')).convert('RGBA').resize((170, 170), Image.LANCZOS)
card.alpha_composite(logo, ((w - 170) // 2, 46))
ImageDraw.Draw(card).text((w / 2, 268), 'NotebookLM', font=poppins('Bold', 40), fill=(28, 28, 32), anchor='mm')
card.putalpha(mask_from_poly(w, h, torn_poly(w, h, '', amp=0)))
stick(card, tape(150, 46, (214, 232, 246)), (w / 2, 8), -4)
save(card, 'nblm')

# 4. Tamil video player on torn notebook paper -------------------------------------------------
w, h = 420, 330
im = Image.fromarray(tex('lined_paper.png', w, h, (248, 238, 212), age=0.5)).convert('RGBA'); d = ImageDraw.Draw(im)
d.rounded_rectangle([26, 26, w - 26, 238], radius=22, fill=(24, 24, 28))
d.ellipse([w / 2 - 46, 132 - 46, w / 2 + 46, 132 + 46], fill=(230, 40, 40))
d.polygon([(w / 2 - 14, 132 - 24), (w / 2 - 14, 132 + 24), (w / 2 + 26, 132)], fill=(255, 255, 255))
d.rounded_rectangle([46, 210, w - 46, 220], radius=5, fill=(90, 90, 96))
d.rounded_rectangle([46, 210, 46 + (w - 92) * 0.62, 220], radius=5, fill=(230, 40, 40))
d.ellipse([46 + (w - 92) * 0.62 - 10, 205, 46 + (w - 92) * 0.62 + 10, 225], fill=(255, 255, 255))
d.text((34, 286), 'Tamil video', font=caveat(56), fill=(32, 64, 160), anchor='lm')
im.putalpha(mask_from_poly(w, h, torn_poly(w, h, 'tb', amp=8)))
save(im, 'player')

# 5. TAMIL tag sticker -------------------------------------------------------------------------
w, h = 230, 96
tag = Image.new('RGBA', (w + 16, h + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
d.rounded_rectangle([0, 0, w + 15, h + 15], radius=22, fill=(255, 255, 255, 255))
d.rounded_rectangle([8, 8, w + 7, h + 7], radius=16, fill=(255, 212, 58, 255))
d.text(((w + 16) / 2, (h + 16) / 2 + 2), 'TAMIL', font=font('PermanentMarker-Regular.ttf', 54), fill=(20, 20, 20), anchor='mm')
save(tag, 'tag_tamil')

# 6/7. chat bubbles ----------------------------------------------------------------------------
def bubble(text, fill, ink, name, w=None, tick=False):
    f = font('Kalam-Bold.ttf', 50)
    tw = int(f.getlength(text)) + (60 if tick else 0)
    w = w or tw + 70; h = 118
    b = Image.new('RGBA', (w + 20, h + 54), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    for grow, col in ((10, (255, 255, 255, 255)), (0, (24, 24, 24, 255))):
        d.rounded_rectangle([10 - grow / 2, 10 - grow / 2, w + 10 + grow / 2, h + 10 + grow / 2], radius=44, fill=col)
        d.polygon([(70 - grow, h + 4), (130 + grow, h + 4), (52 - grow, h + 50 + grow)], fill=col)
    d.rounded_rectangle([15, 15, w + 5, h + 5], radius=40, fill=fill)
    d.polygon([(76, h), (122, h), (58, h + 40)], fill=fill)
    d.text((45, h / 2 + 12), text, font=f, fill=ink, anchor='lm')
    if tick:
        x0 = 45 + f.getlength(text) + 18; y0 = h / 2 + 10
        d.line([(x0, y0), (x0 + 14, y0 + 16), (x0 + 42, y0 - 18)], fill=(30, 150, 70), width=9, joint='curve')
    save(b, name)
bubble('PDF puriyala?', (255, 255, 255), (20, 20, 24), 'bubble1')
bubble('Tamil video ready!', (214, 247, 214), (14, 60, 26), 'bubble2', tick=True)

# 8. rubber stamps -----------------------------------------------------------------------------
def stamp(lines, color, name, w=None, round_=False):
    f = font('RubikMonoOne-Regular.ttf', 50)
    tw = max(f.getlength(t) for t in lines)
    w = w or int(tw + 80); h = 70 + 62 * len(lines)
    m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m)
    if round_:
        d.ellipse([4, 4, w - 4, h - 4], outline=255, width=10); d.ellipse([20, 20, w - 20, h - 20], outline=255, width=4)
    else:
        d.rounded_rectangle([4, 4, w - 4, h - 4], radius=14, outline=255, width=10)
        d.rounded_rectangle([18, 18, w - 18, h - 18], radius=8, outline=255, width=4)
    for i, t in enumerate(lines):
        d.text((w / 2, 35 + 62 * i + 31 + 4), t, font=f, fill=255, anchor='mm')
    m = grunge(m, 0.42, seed=len(name))
    im = Image.new('RGBA', (w, h), color + (0,)); im.putalpha(m.point(lambda v: int(v * 0.92)))
    save(im, name, sh=False)
stamp(['TEST', 'READY'], (206, 34, 30), 'stamp_test')
stamp(['FREE'], (206, 34, 30), 'stamp_free', w=300, round_=True)
stamp(['OPEN', 'SOURCE'], (30, 70, 190), 'stamp_oss')

# 9. paperclip cut-out (Wikimedia photo, white and the yellow ruler keyed out) ------------------
src = cv2.imread(f'{A}/paperclip_src.png')
hsv = cv2.cvtColor(src, cv2.COLOR_BGR2HSV)
white = (hsv[:, :, 1] < 40) & (hsv[:, :, 2] > 200)
yellow = (hsv[:, :, 0] > 18) & (hsv[:, :, 0] < 40) & (hsv[:, :, 1] > 120)
a = (~(white | yellow)).astype(np.uint8) * 255
a[:, int(src.shape[1] * 0.93):] = 0
a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
a = cv2.GaussianBlur(a, (0, 0), 1.0)
clip = Image.fromarray(cv2.cvtColor(src, cv2.COLOR_BGR2RGB)).convert('RGBA'); clip.putalpha(Image.fromarray(a))
clip = clip.resize((int(clip.width * 240 / clip.height), 240), Image.LANCZOS)
save(clip, 'paperclip')

# 10. light-touch stickers ---------------------------------------------------------------------
def kraft_label(text, name, fill=(184, 138, 85), ink=(255, 255, 255), fnt=None):
    f = fnt or font('PermanentMarker-Regular.ttf', 54)
    w = int(f.getlength(text)) + 60; h = 96
    arr = tex('paper_2.png', w, h, fill)
    im = rgba(arr, mask_from_poly(w, h, torn_poly(w, h, 'lr', amp=6))); d = ImageDraw.Draw(im)
    d.text((w / 2, h / 2 + 2), text, font=f, fill=ink, anchor='mm')
    stick(im, tape(110, 40), (w / 2, 4), 6)
    save(im, name)
kraft_label('TOP 5 FREE', 'label_top5')
kraft_label('AI AGENTS', 'label_agents', fill=(32, 32, 36), ink=(245, 245, 245), fnt=font('SpecialElite-Regular.ttf', 52))

def star(name, r=70):
    s = Image.new('RGBA', (2 * r + 30, 2 * r + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    def pts(R, k):
        return [(r + 15 + (R if i % 2 == 0 else R * 0.45) * math.sin(i * math.pi / 5),
                 r + 15 - (R if i % 2 == 0 else R * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(pts(r + 10, 0), fill=(255, 255, 255, 255)); d.polygon(pts(r, 0), fill=(255, 205, 40, 255))
    save(s, name)
star('star')

w = h = 250
note = Image.fromarray(tex('paper_1.png', w, h, (255, 236, 120))).convert('RGBA'); d = ImageDraw.Draw(note)
d.text((w / 2, h / 2 - 10), 'A to Z', font=caveat(86), fill=(30, 30, 30), anchor='mm')
d.line([(46, h / 2 + 46), (w - 46, h / 2 + 40)], fill=(220, 50, 50), width=6)
d.text((w / 2, h - 40), 'ore edathula', font=caveat(40), fill=(60, 60, 60), anchor='mm')
save(note, 'note_az')

def burst(name, text):
    R = 120; s = Image.new('RGBA', (2 * R + 30, 2 * R + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    def pts(Ro, Ri, n=14):
        return [(R + 15 + (Ro if i % 2 == 0 else Ri) * math.cos(i * math.pi / n), R + 15 + (Ro if i % 2 == 0 else Ri) * math.sin(i * math.pi / n)) for i in range(2 * n)]
    d.polygon(pts(R + 10, R * 0.78 + 10), fill=(255, 255, 255, 255)); d.polygon(pts(R, R * 0.78), fill=(235, 45, 45, 255))
    d.polygon(pts(R * 0.78, R * 0.62), fill=(255, 205, 40, 255))
    d.text((R + 15, R + 17), text, font=font('PermanentMarker-Regular.ttf', 62), fill=(25, 25, 25), anchor='mm')
    save(s, name)
burst('burst_new', 'NEW!')

# 11. memes as taped paper photos ---------------------------------------------------------------
def meme_photo(path, name, width=860):
    m = Image.open(path).convert('RGB'); m = m.crop((4, 4, m.width - 4, m.height - 4))
    k = width / m.width; m = m.resize((width, int(m.height * k)), Image.LANCZOS)
    bx, top, bot = 22, 22, 56
    w, h = width + 2 * bx, m.height + top + bot
    base = Image.fromarray(tex('white_paperboard.png', w, h, (252, 250, 244))).convert('RGBA')
    base.paste(m, (bx, top))
    base.putalpha(mask_from_poly(w, h, torn_poly(w, h, 'b', amp=5, step=6)))
    stick(base, tape(190, 56), (70, 6), -32); stick(base, tape(190, 56), (w - 70, 8), 30)
    save(base, name)
for f in sorted(os.listdir('memes')):
    if f.endswith('.png'):
        meme_photo(f'memes/{f}', 'meme_' + f[:-4])
print(sorted(os.listdir(OUT)))
