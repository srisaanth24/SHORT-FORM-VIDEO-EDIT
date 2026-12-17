"""Meme cards behind the speaker, from plan.json "memecards":

  {"path": "memes/m1.png", "start": 4.1, "end": 5.7, "w": 0.86}

The meme is framed as a white-bordered card with a soft glow, placed above the head so the
head overlaps its bottom edge (the person is cut out with the segmentation model and laid
back on top). It arrives with an edge fade (the card's edges appear first, then the centre)
and a speed-ramped zoom (fast, then settling) with motion blur, and leaves the same way.
"""
import cv2
import numpy as np

STATE = {"cards": [], "mask": None, "mask_n": -99}


def _card(path, width):
    im = cv2.imread(path)
    im = im[4:-4, 4:-4]
    k = width / im.shape[1]
    im = cv2.resize(im, (int(width), int(im.shape[0] * k)), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]
    b, r, pad = 12, 26, 70
    H2, W2 = h + 2 * b + 2 * pad, w + 2 * b + 2 * pad
    a = np.zeros((H2, W2), np.float32)
    x0, y0, x1, y1 = pad, pad, pad + w + 2 * b, pad + h + 2 * b
    cv2.rectangle(a, (x0 + r, y0), (x1 - r, y1), 1.0, -1, cv2.LINE_AA)
    cv2.rectangle(a, (x0, y0 + r), (x1, y1 - r), 1.0, -1, cv2.LINE_AA)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cv2.circle(a, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
    rgb = np.ones((H2, W2, 3), np.float32)
    rgb[pad + b:pad + b + h, pad + b:pad + b + w] = im.astype(np.float32) / 255
    inner = np.zeros_like(a)
    inner[pad + b:pad + b + h, pad + b:pad + b + w] = 1
    a_img = np.maximum(a * (1 - inner), np.minimum(a, inner))
    glow = cv2.GaussianBlur(a, (0, 0), 22) * 0.75
    gcol = np.array([0.25, 0.75, 1.0], np.float32)  # warm gold glow (BGR)
    prem = np.dstack([rgb * a_img[:, :, None], a_img])
    under = np.dstack([gcol[None, None, :] * glow[:, :, None], glow])
    prem = prem + under * (1 - prem[:, :, 3:4])
    # edge distance (0 at the card edge, 1 at its centre) for the edge-fade reveal
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    e = np.minimum(np.minimum(xx - x0, x1 - xx) / ((x1 - x0) / 2), np.minimum(yy - y0, y1 - yy) / ((y1 - y0) / 2))
    return prem.astype(np.float32), np.clip(e, 0, 1).astype(np.float32)


def setup(ctx):
    W, H = ctx["W"], ctx["H"]
    face = ctx["face"]
    for c in ctx["plan"].get("memecards", []):
        img, edge = _card(c["path"] if c["path"].startswith("/") else f'{ctx["dir"]}/{c["path"]}', c.get("w", 0.86) * W)
        if face:
            fx0, fy0, fx1, fy1 = face
            bottom = fy0 + 0.30 * (fy1 - fy0)   # the head covers the card's lower edge
        else:
            bottom = H * 0.42
        cy = bottom - img.shape[0] / 2 + 70
        cy = max(cy, H * 0.075 + img.shape[0] / 2 - 70)
        STATE["cards"].append(dict(c, img=img, edge=edge, cx=W / 2, cy=cy))


def after_base(f, t, n, src, ctx):
    if src != "head":
        return f
    active = [c for c in STATE["cards"] if c["start"] <= t < c["end"]]
    if not active:
        return f
    clamp, ease_out = ctx["clamp"], ctx["ease_out"]
    orig = f.copy()
    boxes = []
    for c in active:
        pin = clamp((t - c["start"]) / 0.35)
        pout = clamp((t - (c["end"] - 0.30)) / 0.30)
        e_in = ease_out(pin)
        hold = clamp((t - c["start"]) / max(c["end"] - c["start"], 1e-3))
        sc = (1.22 - 0.22 * e_in) * (1 + 0.035 * hold) * (1 + 0.10 * pout * pout)
        blur = 14 * (1 - e_in) + 16 * pout * pout
        # edge fade: edges first on the way in, the centre goes first on the way out
        a_in = np.clip((e_in * 1.6 - c["edge"]) / 0.6, 0, 1)
        a_out = np.clip(((1 - pout) * 1.6 - (1 - c["edge"])) / 0.6, 0, 1)
        m = (a_in * a_out)[:, :, None]
        img = c["img"] * m
        if abs(sc - 1) > 1e-3:
            img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
        if blur > 0.5:
            img = cv2.GaussianBlur(img, (0, 0), blur)
        x = c["cx"] - img.shape[1] / 2
        y = c["cy"] - img.shape[0] / 2
        ctx["blit"](f, img, x, y, 1.0)
        boxes.append((int(max(0, x)), int(max(0, y)), int(min(ctx["W"], x + img.shape[1])), int(min(ctx["H"], y + img.shape[0]))))
    # lay the person back on top so the head overlaps the card
    mk = ctx["segment"](orig, n)
    if mk is not None:
        for X0, Y0, X1, Y1 in boxes:
            if X1 > X0 and Y1 > Y0:
                mm = mk[Y0:Y1, X0:X1]
                f[Y0:Y1, X0:X1] = (f[Y0:Y1, X0:X1].astype(np.float32) * (1 - mm) +
                                   orig[Y0:Y1, X0:X1].astype(np.float32) * mm).astype(np.uint8)
    return f


def cues(ctx):
    out = []
    for c in ctx["plan"].get("memecards", []):
        out.append({"t": round(max(0, c["start"] - 0.06), 3), "kind": "whoosh", "gain_db": -13, "auto": True})
        out.append({"t": round(max(0, c["end"] - 0.28), 3), "kind": "swish", "gain_db": -18, "auto": True})
    return out
