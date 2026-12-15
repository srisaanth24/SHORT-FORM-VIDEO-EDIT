#!/usr/bin/env python3
"""Render a /shortsedit_v1 edit entirely in code: footage framing, punch-ins, grade,
B-roll with speed ramps, colour cards, transitions, word-synced animated captions (hero words,
gradients, glow, shadows, label boxes), text behind the speaker, stickers. Writes a silent
H.264 video plus <out>.cues.json (the plan with every SFX cue) for mix_audio.py.

    python3 render_short.py plan.json --out render.mp4
    python3 render_short.py plan.json --preview 0.4,1.2,2.5,6 --out sheet.jpg   # stills only
    python3 render_short.py plan.json --out part.mp4 --from 3 --to 6             # a section

Needs: numpy, opencv-python, pillow, ffmpeg on PATH; onnxruntime for behind-subject text.
Assets (fonts, models) come from fetch_assets.py (default ~/.cache/professionalshotss).
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PRESETS = os.path.join(HERE, "..", "presets.json")
ASSETS = os.path.expanduser("~/.cache/professionalshotss")
cv2.setNumThreads(2)

DEFAULT_TRANSITION = {"serif-swap": "whip", "pop-gradient": "zoom", "cinema-layered": "zoom",
                      "editorial-minimal": "blur", "collage": "whip", "regional-podcast": "zoom",
                      "card-montage": "cut"}


# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_back(p, s=1.6):
    p -= 1
    return 1 + p * p * ((s + 1) * p + s)


def hex_bgr(h):
    h = h.lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32) / 255.0


def fsize(pct, W, H):
    return pct * H / 100.0 * (1.75 if W > H else 1.0)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    s = d.get("streams", [{}])[0]
    num, den = (s.get("r_frame_rate", "30/1").split("/") + ["1"])[:2]
    return {"w": int(s.get("width", 0)), "h": int(s.get("height", 0)),
            "fps": float(num) / max(float(den), 1e-6), "dur": float(d.get("format", {}).get("duration", 0))}


# ---------------------------------------------------------------- fonts
VAR_FAMILIES = {
    "Inter": ("Inter[opsz,wght].ttf", "Inter-Italic[opsz,wght].ttf"),
    "Playfair Display": ("PlayfairDisplay[wght].ttf", "PlayfairDisplay-Italic[wght].ttf"),
    "Libre Caslon Text": ("LibreCaslonText[wght].ttf", None),
    "Montserrat": ("Montserrat[wght].ttf", None),
    "Noto Sans Tamil": ("NotoSansTamil[wdth,wght].ttf", None),
}
STATIC = {
    "Instrument Serif": {"Regular": "InstrumentSerif-Regular.ttf", "Italic": "InstrumentSerif-Italic.ttf"},
    "DM Serif Display": {"*": "DMSerifDisplay-Italic.ttf"},
    "Archivo Black": {"*": "ArchivoBlack-Regular.ttf"},
    "Anton": {"*": "Anton-Regular.ttf"},
    "Bebas Neue": {"*": "BebasNeue-Regular.ttf"},
    "Space Mono": {"*": "SpaceMono-Regular.ttf"},
}
WEIGHTS = {"Thin": 100, "ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600,
           "Bold": 700, "ExtraBold": 800, "Black": 900}


class Fonts:
    """Resolves (families, style) to a Pillow font. A TTF/OTF the person drops into the fonts
    folder named <FamilyNoSpaces>-<Style>.ttf (e.g. Satoshi-Black.otf) wins over the built-ins."""

    def __init__(self, folder):
        self.dir = folder
        self.files = {f.lower(): f for f in os.listdir(folder)} if os.path.isdir(folder) else {}
        self.cache = {}
        self.warned = set()

    def _resolve(self, family, style):
        base = style.replace("Italic", "").strip() or "Regular"
        italic = "Italic" in style
        key = family.replace(" ", "")
        for ext in (".ttf", ".otf"):
            for cand in (f"{key}-{style.replace(' ', '')}{ext}", f"{key}-{base}{ext}" if not italic else None):
                if cand and cand.lower() in self.files:
                    return os.path.join(self.dir, self.files[cand.lower()]), None, None
        if family in VAR_FAMILIES:
            up, it = VAR_FAMILIES[family]
            f = it if (italic and it) else up
            if f and f.lower() in self.files:
                return os.path.join(self.dir, f), base, italic
        if family.startswith("Poppins"):
            f = f"Poppins-{base}.ttf"
            if f.lower() in self.files:
                return os.path.join(self.dir, f), None, None
        if family in STATIC:
            m = STATIC[family]
            f = m.get(style) or m.get(base) or m.get("Italic" if italic else "Regular") or m.get("*")
            if f and f.lower() in self.files:
                return os.path.join(self.dir, f), None, None
        return None

    def get(self, families, style, size):
        size = max(6, int(round(size)))
        k = (tuple(families), style, size)
        if k in self.cache:
            return self.cache[k]
        for fam in families:
            r = self._resolve(fam, style)
            if not r:
                continue
            path, base, italic = r
            font = ImageFont.truetype(path, size)
            if base is not None:
                names = [n.decode() if isinstance(n, bytes) else n for n in font.get_variation_names()]
                want = [f"{base} Italic" if italic else base, base]
                hit = next((n for n in want if n in names), None)
                if hit:
                    font.set_variation_by_name(hit)
                else:
                    try:
                        axes = font.get_variation_axes()
                        vals = []
                        for ax in axes:
                            nm = ax["name"].decode() if isinstance(ax["name"], bytes) else ax["name"]
                            vals.append(WEIGHTS.get(base, 400) if nm.lower().startswith("weight") else ax["default"])
                        font.set_variation_by_axes(vals)
                    except Exception:
                        pass
            self.cache[k] = font
            return font
        if (tuple(families), style) not in self.warned:
            print(f"warning: none of {families} ({style}) found; using a fallback font", file=sys.stderr)
            self.warned.add((tuple(families), style))
        for fb in ("Inter[opsz,wght].ttf", "Poppins-Bold.ttf"):
            if fb.lower() in self.files:
                font = ImageFont.truetype(os.path.join(self.dir, self.files[fb.lower()]), size)
                self.cache[k] = font
                return font
        font = ImageFont.load_default(size)
        self.cache[k] = font
        return font


TAMIL = range(0x0B80, 0x0C00)


def has_tamil(s):
    return any(ord(c) in TAMIL for c in s)


# ---------------------------------------------------------------- sprites
class Sprite:
    """premultiplied float32 BGRA image + where its text origin (left, baseline) sits."""
    __slots__ = ("img", "ox", "oy", "adv", "cache")

    def __init__(self, img, ox, oy, adv):
        self.img, self.ox, self.oy, self.adv, self.cache = img, ox, oy, adv, {}

    def variant(self, blur, hblur=0, scale=1.0):
        key = (round(blur / 1.5), round(hblur / 6), round(scale * 50))
        v = self.cache.get(key)
        if v is None:
            im = self.img
            s = key[2] / 50.0
            ox, oy = self.ox, self.oy
            if abs(s - 1) > 1e-3:
                im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR if s < 1 else cv2.INTER_CUBIC)
                ox, oy = ox * s, oy * s
            if key[0] > 0:
                im = cv2.GaussianBlur(im, (0, 0), key[0] * 1.5)
            if key[1] > 0:
                k = key[1] * 6
                im = cv2.blur(im, (k * 2 + 1, 1))
            v = (im, ox, oy)
            if len(self.cache) < 400:
                self.cache[key] = v
        return v


def text_sprite(text, font, fill, pad=60, gradient=None, shadow=None, glow=None):
    """fill: BGR float colour; gradient: (top BGR, bottom BGR); shadow: (dx, dy, sigma, opacity);
    glow: (BGR, sigma, opacity)."""
    x0, y0, x1, y1 = font.getbbox(text, anchor="ls")
    w, h = int(x1 - min(x0, 0) + 2 * pad), int(y1 - y0 + 2 * pad)
    ox, oy = pad - min(x0, 0), pad - y0
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((ox, oy), text, font=font, fill=255, anchor="ls")
    a = np.asarray(m, np.float32) / 255.0
    if gradient is not None:
        top, bot = gradient
        ys = np.linspace(0, 1, h, dtype=np.float32)
        g0, g1 = (oy + y0) / h, (oy + y1) / h  # glyph top / bottom inside the sprite
        u = np.clip((ys - g0) / max(g1 - g0, 1e-3), 0, 1)[:, None, None]
        col = top[None, None, :] * (1 - u) + bot[None, None, :] * u
        rgb = col * a[:, :, None]
    else:
        rgb = fill[None, None, :] * a[:, :, None]
    out = np.dstack([rgb, a]).astype(np.float32)
    under = np.zeros_like(out)
    if glow is not None:
        gc, gs, go = glow
        ga = cv2.GaussianBlur(a, (0, 0), gs) * go
        under = np.dstack([gc[None, None, :] * ga[:, :, None], ga])
    if shadow is not None:
        dx, dy, ss, so = shadow
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sa = cv2.GaussianBlur(cv2.warpAffine(a, M, (w, h)), (0, 0), ss) * so
        sh = np.dstack([np.zeros((h, w, 3), np.float32), sa])
        under = under + sh * (1 - under[:, :, 3:4])
    out = out + under * (1 - out[:, :, 3:4])
    return Sprite(out, ox, oy, font.getlength(text))


def rect_sprite(w, h, color, pad=4, radius=0):
    w, h = int(w), int(h)
    a = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    if radius > 0:
        cv2.rectangle(a, (pad + radius, pad), (pad + w - radius, pad + h), 1.0, -1, cv2.LINE_AA)
        cv2.rectangle(a, (pad, pad + radius), (pad + w, pad + h - radius), 1.0, -1, cv2.LINE_AA)
        for cx, cy in ((pad + radius, pad + radius), (pad + w - radius, pad + radius),
                       (pad + radius, pad + h - radius), (pad + w - radius, pad + h - radius)):
            cv2.circle(a, (cx, cy), radius, 1.0, -1, cv2.LINE_AA)
    else:
        a[pad:pad + h, pad:pad + w] = 1.0
    out = np.dstack([color[None, None, :] * a[:, :, None], a]).astype(np.float32)
    return Sprite(out, pad, pad, w)


def blit(frame, img, x, y, opacity=1.0):
    """premultiplied BGRA float img onto uint8 BGR frame with its top-left at (x, y)."""
    if opacity <= 0.003:
        return
    H, W = frame.shape[:2]
    x, y = int(round(x)), int(round(y))
    h, w = img.shape[:2]
    fx0, fy0, fx1, fy1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    s = img[fy0 - y:fy1 - y, fx0 - x:fx1 - x]
    roi = frame[fy0:fy1, fx0:fx1].astype(np.float32) * (1.0 / 255)
    a = s[:, :, 3:4] * opacity
    roi = roi * (1 - a) + s[:, :, :3] * opacity
    frame[fy0:fy1, fx0:fx1] = np.clip(roi * 255 + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- footage
class Reader:
    """Sequential decoder. rate=None decodes at the file's own rate (B-roll ramps), else at `rate`."""

    def __init__(self, path, start=0.0, rate=None):
        info = probe(path)
        self.w, self.h = info["w"], info["h"]
        self.fps = rate or info["fps"] or 30
        self.t = start - 1.0 / self.fps
        vf = ["-vf", f"fps={rate}"] if rate else []
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path, "-map", "0:v:0", *vf,
                                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL)  # closing early is normal; keep it quiet
        self.n = self.w * self.h * 3
        self.last = np.zeros((self.h, self.w, 3), np.uint8)
        self.ended = False

    def next(self):
        if not self.ended:
            b = self.p.stdout.read(self.n)
            if len(b) < self.n:
                self.ended = True
            else:
                self.last = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
        self.t += 1.0 / self.fps
        return self.last

    def until(self, t_src, blur=False):
        """frames up to source time t_src; with blur, the average of the frames passed."""
        acc, k = None, 0
        while self.t + 1e-6 < t_src - 0.5 / self.fps and not self.ended:
            f = self.next()
            if blur:
                acc = f.astype(np.float32) if acc is None else acc + f
                k += 1
        if self.t < -0.5 / self.fps:
            self.next()
        if blur and k > 1:
            return (acc / k).astype(np.uint8)
        return self.last

    def close(self):
        try:
            self.p.stdout.close()
            self.p.kill()
        except Exception:
            pass


def grab(path, t):
    info = probe(path)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path, "-map", "0:v:0", "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    n = info["w"] * info["h"] * 3
    if len(r.stdout) < n:
        return np.zeros((info["h"], info["w"], 3), np.uint8)
    return np.frombuffer(r.stdout[:n], np.uint8).reshape(info["h"], info["w"], 3).copy()


def find_focus(path, assets, dur):
    """median face centre (source px) over a few frames; None if no face cascade or face."""
    xml = os.path.join(assets, "haarcascade_frontalface_default.xml")
    if not os.path.exists(xml):
        return None
    det = cv2.CascadeClassifier(xml)
    pts = []
    for i in range(7):
        f = grab(path, dur * (i + 0.5) / 7)
        k = 480.0 / max(f.shape[:2])
        g = cv2.cvtColor(cv2.resize(f, None, fx=k, fy=k), cv2.COLOR_BGR2GRAY)
        faces = det.detectMultiScale(g, 1.1, 5, minSize=(24, 24))
        if len(faces):
            x, y, w, h = max(faces, key=lambda r: r[2] * r[3])
            pts.append(((x + w / 2) / k, (y + h / 2) / k, h / k))
    if not pts:
        return None
    a = np.array(pts)
    return float(np.median(a[:, 0])), float(np.median(a[:, 1])), float(np.median(a[:, 2]))


def place(img, W, H, rel, focus, eye_y=0.36, extra=None):
    """cover-fit img into W x H at relative zoom `rel`, keeping `focus` (x, y) near (W/2, eye_y*H)."""
    h, w = img.shape[:2]
    S = max(W / w, H / h) * rel
    fx, fy = focus if focus else (w / 2, h * 0.42)
    tx = W / 2 - S * fx
    ty = H * eye_y - S * fy
    tx = min(0, max(W - S * w, tx))
    ty = min(0, max(H - S * h, ty))
    if extra:
        dx, dy = extra
        tx += dx
        ty += dy
    M = np.float32([[S, 0, tx], [0, S, ty]])
    place.last_M = M  # the footage transform, for plugins that must line things up with it
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC if S > 1.05 else cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- grade
class Grade:
    def __init__(self, g, W, H):
        c = g.get("contrast", 1.0)
        warm = g.get("warmth", 0.0)
        v = np.arange(256, dtype=np.float32)
        base = (128 + (v - 128) * c) * g.get("exposure", 1.0)
        self.lut = np.dstack([np.clip(base - warm * 14 * (v / 255), 0, 255),
                              np.clip(base + warm * 3 * (v / 255), 0, 255),
                              np.clip(base + warm * 16 * (v / 255), 0, 255)]).astype(np.uint8).reshape(1, 256, 3)
        self.sat = g.get("saturation", 1.0)
        vg = g.get("vignette", 0.0)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        mask = 1 - vg * 0.8 * np.clip((r - 0.45) / 0.75, 0, 1) ** 1.6
        self.vig = cv2.merge([(mask * 255).astype(np.uint8)] * 3) if vg > 0 else None
        self.grain = g.get("grain", 0.0)
        if self.grain > 0:
            rng = np.random.default_rng(3)
            self.noise = []
            for _ in range(6):
                n = rng.normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)
                n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
                self.noise.append(cv2.merge([n, n, n]))

    def apply(self, f, n=0, vignette=True):
        f = cv2.LUT(f, self.lut)
        if abs(self.sat - 1) > 0.01:
            g = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
            f = cv2.addWeighted(f, self.sat, g, 1 - self.sat, 0)
        if vignette and self.vig is not None:
            f = cv2.multiply(f, self.vig, scale=1 / 255.0)
        if self.grain > 0:
            k = self.grain * 1.6
            f = cv2.addWeighted(f, 1.0, self.noise[n % 6], k, -128 * k)
        return f


# ---------------------------------------------------------------- segmentation
class Segmenter:
    def __init__(self, assets):
        self.ok = False
        path = os.path.join(assets, "u2net_human_seg.onnx")
        try:
            import onnxruntime as ort
            if os.path.exists(path):
                so = ort.SessionOptions()
                so.intra_op_num_threads = 2
                self.s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
                self.inp = self.s.get_inputs()[0].name
                self.ok = True
        except Exception as e:
            print(f"warning: segmentation unavailable ({e}); behind-subject text is drawn in front", file=sys.stderr)
        self.mean = np.array([0.485, 0.456, 0.406], np.float32)
        self.std = np.array([0.229, 0.224, 0.225], np.float32)

    def mask(self, frame):
        H, W = frame.shape[:2]
        x = cv2.resize(frame, (320, 320), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255
        x = ((x - self.mean) / self.std).transpose(2, 0, 1)[None]
        o = self.s.run(None, {self.inp: x})[0][0, 0]
        o = (o - o.min()) / (o.max() - o.min() + 1e-6)
        o = np.clip((o - 0.35) / 0.4, 0, 1)
        m = cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(m, (0, 0), 2.0)[:, :, None]


# ---------------------------------------------------------------- captions
class Word:
    __slots__ = ("sprite", "x", "y", "appear", "end", "role", "behind", "kind", "line", "vis", "text", "beat", "size")


def build_captions(plan, p, fonts, W, H, face=None, blocks=None):
    out = []
    lay0 = dict(p.get("layout_landscape", p["layout"]) if W > H else p["layout"])
    colors = p["colors"]
    rv = p["reveal"]
    build = p["beat"]["build"]
    hero_cycle = []
    if "hero_grad" in colors:
        hero_cycle = [("grad", colors["hero_grad"])] + [("grad", g) for g in colors.get("hero_alt", []) if isinstance(g, list)]
    elif colors.get("hero_alt"):
        hero_cycle = [("solid", c) for c in [colors["hero"]] + [c for c in colors["hero_alt"] if isinstance(c, str)]]
    for bi, b in enumerate(plan["beats"]):
        card = b.get("card")
        lay = dict(lay0)
        if card and "card_x" in lay:
            lay.update({"mode": "side", "x": lay["card_x"], "y": lay["card_y"], "justify": lay.get("card_justify", "left")})
        if b.get("layout"):
            lay.update(b["layout"])
        lines = b["lines"]
        if build == "single" and any(w["role"] == "hero" for w in lines[0]) and "hero_y" in lay and not b.get("layout"):
            lay["y"] = lay["hero_y"]
        kind, hero_col = ("solid", colors.get("hero", colors["lead"]))
        if hero_cycle:
            kind, hero_col = hero_cycle[bi % len(hero_cycle)]
        k = 1.0
        for _attempt in range(6):  # shrink the beat until every line fits the safe width
            placed = []
            widths = []
            for ln in lines:
                row = []
                for w in ln:
                    role = w["role"] if w["role"] in p["fonts"] else "lead"
                    spec = p["fonts"][role]
                    fam = spec["families"]
                    if has_tamil(w["text"]):
                        fam = ["Noto Sans Tamil"] + fam
                    size = fsize(spec["size"], W, H) * k
                    font = fonts.get(fam, spec.get("style", "Regular"), size)
                    txt = w["text"].upper() if spec.get("allCaps") else w["text"]
                    row.append((w, role, font, size, txt))
                lead_sz = fsize(p["fonts"]["lead"]["size"], W, H) * k
                sp = lead_sz * 0.27
                wid = sum(r[2].getlength(r[4]) for r in row) + sp * (len(row) - 1)
                placed.append((row, sp))
                widths.append(wid)
            if lay["mode"] in ("side", "diagonal") and lay.get("justify", "left") == "left":
                maxw = W * (0.94 - lay["x"] / 100.0) - (0.07 * W * (len(lines) - 1) if lay["mode"] == "diagonal" else 0)
            else:
                maxw = W * 0.84
            worst = max(widths) / max(maxw, 1)
            if worst <= 1.0:
                break
            k *= 0.97 / worst
        gap = lay.get("line_gap", 1.0)
        heights = [max(r[3] for r in row) for row, _ in placed]
        total = sum(h * gap for h in heights)
        if lay["mode"] in ("side", "diagonal"):
            top = H * lay["y"] / 100.0
        else:
            top = H * lay["y"] / 100.0 - total / 2
        behind_ok = bool(b.get("behind_subject")) and not card
        if face is not None and not card and not b.get("layout"):
            fx0, fy0, fx1, fy1 = face
            fh = fy1 - fy0
            if behind_ok:
                cand = fy0 + 0.22 * fh - total  # block sits above the head, its last line tucked behind it
                if cand >= H * 0.07:
                    top = cand
                else:
                    behind_ok = False
            if not behind_ok and top < fy1 and top + total > fy0:
                below, above = fy1 + H * 0.025, fy0 - H * 0.025 - total
                if below + total <= H * 0.80:
                    top = below
                elif above >= H * 0.08:
                    top = above
                else:  # tight close-up: as low as the safe zone allows, on the chest
                    top = H * 0.80 - total
        top = clamp(top, H * 0.07, H * 0.80 - total)
        y = top
        for li, ((row, sp), wid, lh) in enumerate(zip(placed, widths, heights)):
            base_y = y + lh * 0.80
            X = W * lay["x"] / 100.0 + (W * 0.07 * li if lay["mode"] == "diagonal" else 0)
            just = lay.get("justify", "center")
            x = X if just == "left" else X - wid / 2 if just == "center" else X - wid
            if lay["mode"] == "label-bottom":
                bh = lh * 1.5
                s = rect_sprite(wid + lh * 0.9, bh, hex_bgr(colors.get("label_bg", "#000000")), radius=int(lh * 0.12))
                wd = Word()
                wd.sprite, wd.x, wd.y = s, x - lh * 0.45 - s.ox, base_y - lh * 1.05 - s.oy
                wd.appear, wd.end, wd.role, wd.behind, wd.kind, wd.line = b["start"], b["end"], "box", False, "box", li
                wd.text, wd.beat, wd.size = "", b["id"], lh
                out.append(wd)
            for (w, role, font, size, txt) in row:
                on_card = bool(card)
                if role == "hero":
                    if on_card:
                        fill, grad = hex_bgr(card.get("fg", colors.get("card_fg", "#111111"))), None
                    elif kind == "grad":
                        fill, grad = None, (hex_bgr(hero_col[0]), hex_bgr(hero_col[1]))
                    else:
                        fill, grad = hex_bgr(hero_col), None
                else:
                    on_box = lay["mode"] == "label-bottom"
                    fill = hex_bgr(card.get("fg", colors.get("card_fg", "#111111")) if on_card and not on_box
                                   else colors.get(role, colors["lead"]))
                    grad = None
                light = on_card is False and (grad is not None or float(fill.mean()) > 0.45)
                shadow = (0, size * 0.035, max(2.0, size * 0.11), 0.6) if light and lay["mode"] != "label-bottom" else None
                glow = None
                if role == "hero" and grad is not None:
                    glow = (grad[1], max(3.0, size * 0.18), 0.55 * colors.get("glow", 0.6) / 0.6)
                elif light and lay["mode"] != "label-bottom" and "Italic" in p["fonts"][role].get("style", ""):
                    glow = (np.zeros(3, np.float32), max(3.0, size * 0.16), 0.6)  # dark halo keeps thin serifs readable
                pad = int(max(40, size * 0.6))
                spr = text_sprite(txt, font, fill if fill is not None else np.ones(3, np.float32), pad=pad,
                                  gradient=grad, shadow=shadow, glow=glow)
                wd = Word()
                wd.sprite, wd.x, wd.y = spr, x - spr.ox, base_y - spr.oy
                if build in ("accumulate", "single"):
                    wd.appear = w["start"]
                else:
                    wd.appear = b["start"]
                wd.end, wd.role, wd.kind, wd.line = b["end"], role, "word", li
                wd.behind = behind_ok
                wd.text, wd.beat, wd.size = w["text"], b["id"], size
                out.append(wd)
                x += font.getlength(txt) + sp
            y += lh * gap
        if blocks is not None:
            ws = [w for w in out if w.kind == "word" and getattr(w, "line", None) is not None and w.end == b["end"] and w.appear >= b["start"] - 1e-6]
            if ws:
                xs0 = min(w.x + w.sprite.ox for w in ws)
                xs1 = max(w.x + w.sprite.ox + w.sprite.adv for w in ws)
                blocks.append({"start": b["start"], "end": b["end"], "card": bool(card),
                               "rect": (xs0, top, xs1, top + total), "label": lay["mode"] == "label-bottom"})
    return out


def draw_word(frame, wd, t, p, fps, W):
    if t < wd.appear - 1e-6 or t >= wd.end:
        return False
    rv, ex = p["reveal"], p["exit"]
    d = rv["frames"] / 30.0  # preset frame counts are at 30 fps, so timing is the same at 60 fps
    pr = 1.0 if d <= 0 or wd.kind == "box" else clamp((t - wd.appear) / d)
    e = ease_out(pr)
    op = rv.get("opacity_from", 0) / 100.0
    op = op + (1 - op) * e
    blur = rv.get("blur", 0) * (1 - e)
    dy = rv.get("rise", 0) * (1 - e) * (W / 1080.0)
    s0 = rv.get("scale_from", 100) / 100.0
    sc = s0 + (1 - s0) * (ease_back(pr) if wd.role == "hero" else e)
    dx, hb = 0.0, 0
    if ex["type"] in ("blurout", "smear") and ex["frames"] > 0:
        d2 = ex["frames"] / 30.0
        q = clamp((t - (wd.end - d2)) / d2)
        if q > 0:
            op *= 1 - q
            if ex["type"] == "blurout":
                blur += 26 * q
                sc *= 1 - (1 - ex.get("scale_to", 96) / 100.0) * q
            else:
                dx = 0.12 * W * q * q
                hb = 60 * q
    if op <= 0.003:
        return True
    img, ox, oy = wd.sprite.variant(blur, hb, sc)
    # scale around the word's own centre
    cx = wd.x + wd.sprite.ox + wd.sprite.adv / 2
    cy = wd.y + wd.sprite.oy
    x = cx - (wd.sprite.adv / 2) * sc - ox + dx
    y = cy - oy + dy
    blit(frame, img, x, y, op)
    return True


# ---------------------------------------------------------------- visuals: B-roll, cards, stickers
def ramp_map(b, fps):
    """list of (comp_t, src_t) keys for a B-roll clip (1x, or an accelerating speed ramp)."""
    s0 = b.get("src_in", 0.0)
    r = b.get("ramp")
    if not r:
        return [(b["start"], s0), (b["end"], s0 + b["end"] - b["start"])]
    s, n = float(r.get("speed", 4)), int(r.get("frames", 8))
    d = n / fps
    keys = []
    if r.get("at", "out") == "out":
        tr = b["end"] - d
        keys += [(b["start"], s0), (tr, s0 + tr - b["start"])]
        acc = keys[-1][1]
        for i in range(1, 9):
            um = (i - 0.5) / 8
            acc += (1 + (s - 1) * um * um) * d / 8
            keys.append((tr + i * d / 8, acc))
    else:
        acc = s0
        keys.append((b["start"], acc))
        for i in range(1, 9):
            um = 1 - (i - 0.5) / 8
            acc += (1 + (s - 1) * um * um) * d / 8
            keys.append((b["start"] + i * d / 8, acc))
        keys.append((b["end"], acc + b["end"] - b["start"] - d))
    return keys


def interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / max(t1 - t0, 1e-9)
    return keys[-1][1]


def speed_at(keys, t):
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return (v1 - v0) / max(t1 - t0, 1e-9)
    return 1.0


def card_image(c, p, W, H, grade):
    bg = c.get("bg") or p["colors"].get("card_bg", "#EEE9CF")
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (hex_bgr(bg) * 255).astype(np.uint8)
    if c.get("vignette"):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2)
        m = 1 - 0.38 * np.clip(r - 0.35, 0, 1) ** 1.3
        img = (img.astype(np.float32) * m[:, :, None]).astype(np.uint8)
    if c.get("grid"):
        step = int(W / 7)
        col = (hex_bgr(c.get("grid_color", "#2A2A2A")) * 255).tolist()
        for x in range(step // 2, W, step):
            cv2.line(img, (x, 0), (x, H), col, 2, cv2.LINE_AA)
        for y in range(step // 2, H, step):
            cv2.line(img, (0, y), (W, y), col, 2, cv2.LINE_AA)
    return img


def load_sticker(path, width_px):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    k = width_px / im.shape[1]
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    a = im[:, :, 3:4]
    pad = 8
    out = np.zeros((im.shape[0] + 2 * pad, im.shape[1] + 2 * pad, 4), np.float32)
    out[pad:-pad, pad:-pad] = np.dstack([im[:, :, :3] * a, a])
    return Sprite(out, pad, pad, im.shape[1])


def transition_fx(img, kind, k, direction):
    """k 0..1 intensity; direction -1 leaving, +1 arriving."""
    if kind == "cut" or k <= 0.01:
        return img
    H, W = img.shape[:2]
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    if kind == "zoom":
        s = 1 + 0.28 * k
        M = cv2.getRotationMatrix2D((W / 8, H / 8), 0, s)
        small = cv2.warpAffine(small, M, (W // 4, H // 4), borderMode=cv2.BORDER_REFLECT)
        small = cv2.GaussianBlur(small, (0, 0), 0.5 + 5 * k)
    elif kind == "whip":
        sh = -direction * 0.35 * k * (W / 4)
        M = np.float32([[1, 0, sh], [0, 1, 0]])
        small = cv2.warpAffine(small, M, (W // 4, H // 4), borderMode=cv2.BORDER_REFLECT)
        kk = int(1 + 30 * k) | 1
        small = cv2.blur(small, (kk, 1))
    else:  # blur
        small = cv2.GaussianBlur(small, (0, 0), 0.5 + 7 * k)
    big = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    mix = clamp(k * 2.5)
    return cv2.addWeighted(img, 1 - mix, big, mix, 0)


# ---------------------------------------------------------------- the renderer
class Renderer:
    def __init__(self, plan, plan_dir, assets, preview=False):
        self.plan = plan
        self.p = json.load(open(PRESETS, encoding="utf-8"))["presets"][plan["preset"]]
        for k, v in (plan.get("preset_overrides") or {}).items():  # shallow merge per section
            self.p[k] = dict(self.p.get(k, {}), **v) if isinstance(v, dict) else v
        g = dict(self.p.get("grade", {}))
        g.update(plan.get("grade", {}))
        self.W, self.H, self.fps = int(plan["width"]), int(plan["height"]), float(plan["fps"])
        self.dir = plan_dir
        self.assets = assets
        self.grade = Grade(g, self.W, self.H)
        self.fonts = Fonts(os.path.join(assets, "fonts"))
        src = plan.get("source") or {}
        self.src = self._abs(src.get("path")) if src.get("path") else None
        self.src_info = probe(self.src) if self.src else None
        self.focus = None
        self.face_h = None
        if self.src:
            if src.get("focus"):
                fx, fy = src["focus"]
                self.focus = (fx * self.src_info["w"], fy * self.src_info["h"])
            else:
                f = find_focus(self.src, assets, self.src_info["dur"] or 1)
                if f:
                    self.focus = (f[0], f[1])
                    self.face_h = f[2]
        self.zoom = float(src.get("zoom", 1.0))
        self.face = self.face_rect() if self.src else None
        self.blocks = []
        self.words = build_captions(plan, self.p, self.fonts, self.W, self.H, self.face, self.blocks)
        self.broll = [dict(b, path=self._abs(b["path"])) for b in plan.get("broll", [])]
        for b in self.broll:
            b["keys"] = ramp_map(b, self.fps)
            b["info"] = probe(b["path"])
            if b.get("focus"):
                b["focus_px"] = (b["focus"][0] * b["info"]["w"], b["focus"][1] * b["info"]["h"])
        cards = list(plan.get("cards", []))
        for b in plan["beats"]:
            if b.get("card"):
                cards.append(dict(b["card"], start=b["start"], end=b["end"]))
        self.cards = [dict(c, img=card_image(c, self.p, self.W, self.H, self.grade)) for c in cards]
        self.stickers = []
        for s in plan.get("stickers", []):
            spr = load_sticker(self._abs(s["path"]), s.get("w", 0.3) * self.W)
            if spr:
                self.stickers.append(dict(s, sprite=spr))
        self.trans = plan.get("transition") or DEFAULT_TRANSITION.get(plan["preset"], "cut")
        self.tdur = 5 / 30.0
        self.overlays = sorted([("broll", b["start"], b["end"], b) for b in self.broll] +
                               [("card", c["start"], c["end"], c) for c in self.cards], key=lambda o: o[1])
        self.bounds = sorted({round(o[1], 4) for o in self.overlays} | {round(o[2], 4) for o in self.overlays})
        self.seg = Segmenter(assets) if any(w.behind for w in self.words) else None
        if self.seg and not self.seg.ok:
            for w in self.words:
                w.behind = False
            self.seg = None
        self.mask = None
        self.preview = preview
        self.readers = {}
        self.plugins = []
        names = list(plan.get("plugins", []))
        if plan.get("accents") and "accents.py" not in [os.path.basename(n) for n in names]:
            names.append(os.path.join(HERE, "plugins", "accents.py"))
        for path in names:
            path = path if os.path.isabs(path) else (os.path.join(HERE, "plugins", path) if os.path.exists(os.path.join(HERE, "plugins", path)) else self._abs(path))
            import importlib.util
            spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "setup"):
                mod.setup(self.ctx())
            self.plugins.append(mod)

    def ctx(self):
        """what a plugin gets: sizes, plan, preset, fonts and drawing helpers."""
        return {"W": self.W, "H": self.H, "fps": self.fps, "plan": self.plan, "preset": self.p, "fonts": self.fonts,
                "face": self.face, "blit": blit, "text_sprite": text_sprite, "rect_sprite": rect_sprite,
                "hex_bgr": hex_bgr, "ease_out": ease_out, "ease_back": ease_back, "clamp": clamp,
                "fsize": fsize, "words": self.words, "assets": self.assets, "dir": self.dir,
                "segment": self.segment, "preview": self.preview,
                "head_M": lambda: getattr(self, "head_M", None),
                "src_shape": lambda: getattr(self, "head_shape", (self.H, self.W))}

    def segment(self, frame, n=None, every=2):
        """person mask (H x W x 1 float) for plugins; None when the model is unavailable.
        With a frame number n, a mask computed within the last `every` frames is reused (and shared
        between plugins), which keeps segmentation to ~30 masks per second of 60 fps video."""
        if getattr(self, "_seg2", None) is None:
            self._seg2 = self.seg or Segmenter(self.assets)
            self._segc = (None, None)
        if not self._seg2.ok:
            return None
        cn, cm = self._segc
        if n is not None and cn is not None and not self.preview and 0 <= n - cn < every:
            return cm
        m = self._seg2.mask(frame)
        self._segc = (n, m)
        return m

    def run_plugins(self, stage, f, t, n, src):
        for m in self.plugins:
            fn = getattr(m, stage, None)
            if fn:
                r = fn(f, t, n, src, self.ctx())
                if r is not None:
                    f = r
        return f

    def face_rect(self):
        """face box in output px at the widest framing used, padded for hair, chin and punch-ins."""
        if not self.focus or not self.face_h:
            return None
        w, h = self.src_info["w"], self.src_info["h"]
        rects = []
        for rel in sorted({1.0} | {k["scale"] / 100.0 for k in self.plan.get("punch", [])}):
            S = max(self.W / w, self.H / h) * rel * self.zoom
            fx, fy = self.focus
            tx = min(0, max(self.W - S * w, self.W / 2 - S * fx))
            ty = min(0, max(self.H - S * h, self.H * 0.36 - S * fy))
            cx, cy, fh = S * fx + tx, S * fy + ty, S * self.face_h
            rects.append((cx - fh * 0.75, cy - fh * 0.9, cx + fh * 0.75, cy + fh * 0.62))
        # the union over every framing the edit uses (each punch-in moves the face)
        return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))

    def _abs(self, p):
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(self.dir, p))

    # punch-ins: hold cuts + eased pushes
    def rel_scale(self, t):
        eases = sorted([k for k in self.plan.get("punch", []) if k.get("kind") == "ease"], key=lambda k: k["t"])
        if eases:  # smooth, held camera moves: glide to each new scale, then stay there
            s = 1.0
            for k in eases:
                if t < k["t"]:
                    break
                u = clamp((t - k["t"]) / max(k.get("dur", 0.6), 1e-3))
                e = u * u * (3 - 2 * u)
                s = s + (k["scale"] / 100.0 - s) * e
            return s * self.zoom
        s = 1.0
        for k in self.plan.get("punch", []):
            if k.get("kind", "cut") == "cut" and k["t"] <= t:
                s = k["scale"] / 100.0
        for k in self.plan.get("punch", []):
            if k.get("kind") == "push":
                d = k.get("dur", 0.35)
                u = t - k["t"]
                if 0 <= u < d + 0.9:
                    amt = k.get("push", 6) / 100.0
                    s *= 1 + amt * (ease_out(clamp(u / d)) if u < d else 1 - ease_out(clamp((u - d) / 0.9)))
        return s * self.zoom

    def head(self, t, n, raw):
        if raw is None:
            return np.zeros((self.H, self.W, 3), np.uint8)
        f = place(raw, self.W, self.H, self.rel_scale(t), self.focus)
        self.head_M, self.head_shape = place.last_M, raw.shape[:2]
        return self.grade.apply(f, n)

    def overlay_at(self, t):
        cur = None
        for o in self.overlays:
            if o[1] <= t < o[2]:
                cur = o  # later ones win
        return cur

    def broll_frame(self, b, t, n):
        st = interp(b["keys"], t)
        fast = speed_at(b["keys"], t) > 1.6
        if self.preview:
            raw = grab(b["path"], st)
        else:
            r = self.readers.get(id(b))
            if r is None:
                r = self.readers[id(b)] = Reader(b["path"], start=b.get("src_in", 0.0))
            raw = r.until(st, blur=fast)
        u = clamp((t - b["start"]) / max(b["end"] - b["start"], 1e-3))
        f = place(raw, self.W, self.H, 1.0 + 0.06 * u, b.get("focus_px"), eye_y=0.42)
        f = self.grade.apply(f, n)
        dk = b.get("darken", 0.85)
        if dk < 1:
            f = cv2.convertScaleAbs(f, alpha=dk)
        return f

    def base(self, t, n, raw_head):
        o = self.overlay_at(t)
        if o is None:
            img, src = self.head(t, n, raw_head), "head"
        elif o[0] == "broll":
            img, src = self.broll_frame(o[3], t, n), "broll"
        else:
            img, src = o[3]["img"].copy(), "card"
        # transitions around overlay boundaries
        for T in self.bounds:
            if T - self.tdur <= t < T:
                img = transition_fx(img, self.trans, (t - (T - self.tdur)) / self.tdur, -1)
            elif T <= t < T + self.tdur:
                img = transition_fx(img, self.trans, 1 - (t - T) / self.tdur, +1)
        return img, src

    def scrim(self, f, t):
        """darken a soft area behind captions that sit on bright footage, so white text reads."""
        for bl in self.blocks:
            if bl["card"] or bl["label"] or not (bl["start"] <= t < bl["end"]):
                continue
            x0, y0, x1, y1 = bl["rect"]
            px, py = (x1 - x0) * 0.30 + 40, (y1 - y0) * 0.55 + 40
            X0, Y0 = int(max(0, x0 - px)), int(max(0, y0 - py))
            X1, Y1 = int(min(self.W, x1 + px)), int(min(self.H, y1 + py))
            if X1 - X0 < 8 or Y1 - Y0 < 8:
                continue
            roi = f[Y0:Y1, X0:X1]
            luma = float(cv2.cvtColor(cv2.resize(roi, (32, 32)), cv2.COLOR_BGR2GRAY).mean())
            k = clamp((luma - 85) / 110) * 0.68
            if k <= 0.02:
                continue
            m = bl.get("mask")
            if m is None or m.shape[:2] != roi.shape[:2]:
                h, w = roi.shape[:2]
                yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
                r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
                m = np.clip(1.15 - r, 0, 1) ** 1.2
                m = cv2.GaussianBlur(m, (0, 0), 6)[:, :, None]
                bl["mask"] = m
            f[Y0:Y1, X0:X1] = (roi.astype(np.float32) * (1 - k * m)).astype(np.uint8)

    def frame(self, t, n, raw_head):
        f, src = self.base(t, n, raw_head)
        f = self.run_plugins("after_base", f, t, n, src)
        if src != "card":
            self.scrim(f, t)
        behind = [w for w in self.words if w.behind and w.appear <= t < w.end]
        front = []
        if behind and src == "head":
            if self.preview or self.mask is None or n % 2 == 0:
                self.mask = self.seg.mask(f)
            m = self.mask
            keep = []
            for w in behind:
                vis = getattr(w, "vis", None) if not self.preview else None
                if vis is None:
                    a = w.sprite.img[:, :, 3]
                    x0, y0 = int(w.x), int(w.y)
                    h, ww = a.shape
                    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(self.W, x0 + ww), min(self.H, y0 + h)
                    if X1 > X0 and Y1 > Y0:
                        aa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
                        vis = float((aa * (1 - m[Y0:Y1, X0:X1, 0])).sum() / max(aa.sum(), 1e-3))
                    else:
                        vis = 1.0
                    if not self.preview:
                        w.vis = vis
                (keep if vis >= 0.6 else front).append(w)
            behind = keep
            clean = f.copy()
            for w in behind:
                draw_word(f, w, t, self.p, self.fps, self.W)
            f = (f.astype(np.float32) * (1 - m) + clean.astype(np.float32) * m).astype(np.uint8)
        else:
            for w in behind:
                draw_word(f, w, t, self.p, self.fps, self.W)
        for s in self.stickers:
            if s["start"] <= t < s["end"]:
                # fade in with a speed-ramped scale (fast, then settling) and motion blur; fade out the same way
                pr = clamp((t - s["start"]) / 0.22)
                q = clamp((t - (s["end"] - 0.16)) / 0.16)
                e = ease_out(pr)
                sc = (1.35 - 0.35 * e) * (1 - 0.15 * q * q)
                op = e * (1 - q)
                blur = 10 * (1 - e) + 12 * q
                img, ox, oy = s["sprite"].variant(blur, 0, sc)
                cx, cy = s.get("x", 0.5) * self.W, s.get("y", 0.5) * self.H
                blit(f, img, cx - img.shape[1] / 2, cy - img.shape[0] / 2, op)
        for w in self.words:
            if not w.behind:
                draw_word(f, w, t, self.p, self.fps, self.W)
        for w in front:
            draw_word(f, w, t, self.p, self.fps, self.W)
        return self.run_plugins("after_text", f, t, n, src)

    def cues(self):
        sfx = list(self.plan.get("sfx", []))
        kit = self.p.get("sfx", {})
        if True:
            for o in self.overlays:
                kind = kit.get("broll" if o[0] == "broll" else "card") or "whoosh_short"
                sfx.append({"t": round(max(0, o[1] - 0.12), 3), "kind": kind, "gain_db": -15, "auto": True})
                r = o[3].get("ramp") if o[0] == "broll" else None
                if r:
                    tr = o[2] - r.get("frames", 8) / self.fps if r.get("at", "out") == "out" else o[1]
                    sfx.append({"t": round(max(0, tr - 0.05), 3), "kind": kit.get("ramp", "whoosh"), "gain_db": -13, "auto": True})
        for s in self.stickers:
            sfx.append({"t": round(s["start"], 3), "kind": kit.get("icon", "pop_bright"), "gain_db": -16, "auto": True})
        for m in self.plugins:
            if hasattr(m, "cues"):
                sfx += m.cues(self.ctx())
        sfx.sort(key=lambda c: c["t"])
        kept = []
        for c in sfx:  # never two cues within 80 ms
            if kept and c["t"] - kept[-1]["t"] < 0.08:
                continue
            kept.append(c)
        return kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", default=ASSETS)
    ap.add_argument("--preview", help="comma-separated times: render a contact sheet of stills to --out")
    ap.add_argument("--cell", type=int, default=360, help="preview cell height")
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="veryfast", help="x264 preset (slow/slower for a master)")
    ap.add_argument("--maxrate", help="e.g. 40M: caps peaks for platforms (with --crf)")
    a = ap.parse_args()

    plan = json.load(open(a.plan, encoding="utf-8"))
    plan_dir = os.path.dirname(os.path.abspath(a.plan))
    R = Renderer(plan, plan_dir, a.assets, preview=bool(a.preview))
    W, H, fps = R.W, R.H, R.fps

    if a.preview:
        times = [float(x) for x in a.preview.split(",") if x.strip()]
        cells = []
        for t in times:
            n = int(round(t * fps))
            raw = grab(R.src, t) if R.src else None
            f = R.frame(t, n, raw)
            k = a.cell / H
            c = cv2.resize(f, (int(W * k), a.cell), interpolation=cv2.INTER_AREA)
            cv2.putText(c, f"{t:.2f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(c, f"{t:.2f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
            cells.append(c)
        cols = min(len(cells), 6)
        rows = math.ceil(len(cells) / cols)
        sheet = np.zeros((rows * cells[0].shape[0], cols * cells[0].shape[1], 3), np.uint8)
        for i, c in enumerate(cells):
            r_, c_ = divmod(i, cols)
            sheet[r_ * c.shape[0]:(r_ + 1) * c.shape[0], c_ * c.shape[1]:(c_ + 1) * c.shape[1]] = c
        cv2.imwrite(a.out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f"preview of {len(times)} frames -> {a.out}")
        return

    dur = float(plan.get("duration", 0))
    if R.src_info:
        dur = min(dur or R.src_info["dur"], R.src_info["dur"])
    t1 = min(a.t1, dur) if a.t1 else dur
    n0, n1 = int(round(a.t0 * fps)), int(math.floor(t1 * fps))
    reader = Reader(R.src, start=a.t0, rate=fps) if R.src else None
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf),
                            "-profile:v", "high", *(["-maxrate", a.maxrate, "-bufsize", a.maxrate] if a.maxrate else []),
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    t_start = time.time()
    for n in range(n0, n1):
        t = n / fps
        raw = reader.next() if reader else None
        f = R.frame(t, n, raw)
        enc.stdin.write(np.ascontiguousarray(f).tobytes())
        if (n - n0) % 90 == 0 and n > n0:
            el = time.time() - t_start
            print(f"  {t:6.2f}s  {(n - n0) / el:5.1f} fps", flush=True)
    enc.stdin.close()
    enc.wait()
    if reader:
        reader.close()
    for r in R.readers.values():
        r.close()
    cues = dict(plan)
    cues["sfx"] = R.cues()
    cues["source"] = dict(plan.get("source") or {}, path=R.src)
    cues["broll"] = [{k: v for k, v in b.items() if k not in ("keys", "info", "focus_px")} for b in R.broll]
    cp = os.path.splitext(a.out)[0] + ".cues.json"
    json.dump(cues, open(cp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{n1 - n0} frames in {time.time() - t_start:.1f}s -> {a.out}; SFX cues -> {cp}")


if __name__ == "__main__":
    main()
