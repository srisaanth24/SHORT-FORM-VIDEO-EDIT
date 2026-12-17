#!/usr/bin/env python3
"""Synthesise the /professionalshot SFX kit: short, royalty-free sounds made from noise and
sine maths, so no downloaded sound can raise a copyright claim.

    python3 make_sfx.py OUT_DIR     # writes OUT_DIR/<kind>.wav (48 kHz, 16-bit stereo)

Kinds: whoosh, whoosh_short, whoosh_long, swish, swoosh_up, pop, pop_soft, pop_bright, click,
tick, riser_short, hit, glitch, paper_slap, paper_whoosh, stamp, pen_tick, marker, shutter,
typewriter. Swap any file for your own sound with the same name.
"""
import os
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a, r, curve=3.0):
    """attack fraction a, release to the end, power-curve decay."""
    x = np.linspace(0, 1, n)
    e = np.where(x < a, x / max(a, 1e-6), (1 - (x - a) / max(1 - a, 1e-6)) ** curve)
    return np.clip(e, 0, 1)


def onepole_lp(x, fc):
    """time-varying one-pole low-pass; fc can be an array (Hz)."""
    fc = np.broadcast_to(np.asarray(fc, dtype=np.float64), x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # sounds are short (< 2 s), a Python loop is fine
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def bandnoise(d, f0, f1, q=0.6):
    n = rng.standard_normal(int(SR * d))
    fc = np.geomspace(f0, f1, len(n))
    lo = onepole_lp(onepole_lp(onepole_lp(n, fc), fc), fc)  # 18 dB/oct above fc
    hi = lo - onepole_lp(lo, fc * q)                         # 6 dB/oct below fc*q
    return hi


def norm(x, peak=0.89):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def stereo(x, width=0.0, pan_sweep=False):
    if pan_sweep:
        p = np.linspace(-0.8, 0.8, len(x))
    else:
        p = np.zeros(len(x))
    l = x * np.sqrt((1 - p) / 2) * np.sqrt(2)
    r = x * np.sqrt((1 + p) / 2) * np.sqrt(2)
    if width:
        d = int(SR * 0.0007 * width)
        r = np.concatenate([np.zeros(d), r[:-d] if d else r])
    return np.stack([l, r], 1)


def whoosh(d=0.45, f0=300, f1=3500, peak_at=0.6):
    n = int(SR * d)
    x = bandnoise(d, f0, f1)
    e = env(n, peak_at, 1, 2.2)
    return stereo(norm(x * e), 0.6, pan_sweep=True)


def pop(f=520, d=0.09, bright=0.0):
    tt = t(d)
    fr = f * (1 + 1.4 * np.exp(-tt * 60))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    x = np.sin(ph) * np.exp(-tt * 38)
    if bright:
        x += bright * np.sin(2 * ph) * np.exp(-tt * 70)
    x += 0.15 * rng.standard_normal(len(tt)) * np.exp(-tt * 400)
    return stereo(norm(x, 0.85))


def click(d=0.025, f=2500):
    tt = t(d)
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 300) + 0.4 * rng.standard_normal(len(tt)) * np.exp(-tt * 900)
    return stereo(norm(x, 0.7))


def riser(d=0.6):
    tt = t(d)
    fr = np.geomspace(200, 1800, len(tt))
    x = 0.5 * np.sin(2 * np.pi * np.cumsum(fr) / SR) + bandnoise(d, 500, 6000)
    x *= (tt / d) ** 2.2
    x[-int(SR * 0.01):] *= np.linspace(1, 0, int(SR * 0.01))
    return stereo(norm(x, 0.8), 0.5)


def hit(d=0.7):
    tt = t(d)
    fr = 55 + 120 * np.exp(-tt * 25)
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 5)
    x += 0.5 * bandnoise(d, 2000, 400) * np.exp(-tt * 18)
    return stereo(norm(np.tanh(x * 1.8)), 0.3)


def glitch(d=0.3):
    n = int(SR * d)
    x = np.zeros(n)
    pos = 0
    while pos < n:
        seg = int(SR * rng.uniform(0.008, 0.03))
        kind = rng.integers(0, 3)
        tt = np.arange(seg) / SR
        if kind == 0:
            s = np.sign(np.sin(2 * np.pi * rng.uniform(80, 1200) * tt))
        elif kind == 1:
            s = rng.standard_normal(seg)
        else:
            s = np.zeros(seg)
        x[pos:pos + seg] = s[: max(0, min(seg, n - pos))] * rng.uniform(0.3, 1)
        pos += seg
    return stereo(norm(x * env(n, 0.02, 1, 0.6), 0.6), 1.0)


def paper_slap(d=0.18):
    tt = t(d)
    x = bandnoise(d, 3000, 900) * np.exp(-tt * 30) + 0.6 * np.sin(2 * np.pi * 140 * tt) * np.exp(-tt * 45)
    return stereo(norm(x, 0.8), 0.4)


def paper_whoosh(d=0.35):
    n = int(SR * d)
    x = bandnoise(d, 1500, 5000) * env(n, 0.4, 1, 1.5)
    x *= 1 + 0.6 * np.sign(rng.standard_normal(n)) * (rng.random(n) < 0.02)  # crinkle
    return stereo(norm(x, 0.7), 0.7, pan_sweep=True)


def stamp(d=0.35):
    tt = t(d)
    x = np.sin(2 * np.pi * (90 + 60 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 14)
    x += 0.7 * bandnoise(d, 2500, 700) * np.exp(-tt * 40)
    return stereo(norm(np.tanh(2 * x)), 0.2)


def marker(d=0.4):
    n = int(SR * d)
    x = bandnoise(d, 3500, 4500, 0.8) * env(n, 0.1, 1, 0.8)
    x *= 0.7 + 0.3 * np.sin(2 * np.pi * 28 * t(d))
    return stereo(norm(x, 0.5))


def shutter():
    a = click(0.03, 1800)
    gap = np.zeros((int(SR * 0.05), 2))
    b = click(0.04, 1200)
    return np.concatenate([a, gap, b])


def typewriter(n=6, step=0.07):
    out = np.zeros((int(SR * (n * step + 0.05)), 2))
    for i in range(n):
        c = click(0.02, rng.uniform(1800, 3200)) * rng.uniform(0.6, 1)
        s = int(SR * i * step * rng.uniform(0.9, 1.1))
        out[s:s + len(c)] += c
    return out


KIT = {
    "whoosh": lambda: whoosh(0.45),
    "whoosh_short": lambda: whoosh(0.28, 500, 4500, 0.55),
    "whoosh_long": lambda: whoosh(0.9, 200, 3000, 0.7),
    "swish": lambda: whoosh(0.22, 1500, 7000, 0.45),
    "swoosh_up": lambda: whoosh(0.4, 250, 6000, 0.8),
    "pop": lambda: pop(520, 0.09, 0.3),
    "pop_soft": lambda: pop(380, 0.12, 0.0),
    "pop_bright": lambda: pop(820, 0.08, 0.6),
    "click": lambda: click(),
    "tick": lambda: click(0.015, 4200),
    "riser_short": lambda: riser(0.6),
    "hit": lambda: hit(),
    "glitch": lambda: glitch(),
    "paper_slap": lambda: paper_slap(),
    "paper_whoosh": lambda: paper_whoosh(),
    "stamp": lambda: stamp(),
    "pen_tick": lambda: click(0.04, 900),
    "marker": lambda: marker(),
    "shutter": lambda: shutter(),
    "typewriter": lambda: typewriter(),
}


def write(path, x):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "sfx"
    os.makedirs(out, exist_ok=True)
    for k, f in KIT.items():
        write(os.path.join(out, k + ".wav"), f())
    print(f"{len(KIT)} sounds -> {out}")


if __name__ == "__main__":
    main()
