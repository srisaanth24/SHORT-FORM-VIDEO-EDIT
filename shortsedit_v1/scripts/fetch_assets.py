#!/usr/bin/env python3
"""Download what the renderer uses (once per machine), all free and open-licensed:
Google Fonts (OFL) TTFs, the U2-Net human-segmentation model (for text behind the person and
cut-outs), OpenCV's frontal-face cascade (to frame the face) and Microsoft Fluent Emoji 3D desk
props (MIT) for paper-cut scenes. A paper texture photo (e.g. from Pexels) can be added to
props/paper_texture_pexels.png.

    python3 fetch_assets.py [--dir ~/.cache/professionalshotss] [--no-seg]

Already-downloaded files are skipped. Pip packages needed: numpy opencv-python pillow
(+ onnxruntime for text-behind-subject).
"""
import argparse
import os
import sys
import urllib.request

GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "Inter[opsz,wght].ttf": GF + "inter/Inter%5Bopsz,wght%5D.ttf",
    "Inter-Italic[opsz,wght].ttf": GF + "inter/Inter-Italic%5Bopsz,wght%5D.ttf",
    "InstrumentSerif-Regular.ttf": GF + "instrumentserif/InstrumentSerif-Regular.ttf",
    "InstrumentSerif-Italic.ttf": GF + "instrumentserif/InstrumentSerif-Italic.ttf",
    "PlayfairDisplay[wght].ttf": GF + "playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
    "PlayfairDisplay-Italic[wght].ttf": GF + "playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf",
    "DMSerifDisplay-Italic.ttf": GF + "dmserifdisplay/DMSerifDisplay-Italic.ttf",
    "LibreCaslonText[wght].ttf": GF + "librecaslontext/LibreCaslonText%5Bwght%5D.ttf",
    "Montserrat[wght].ttf": GF + "montserrat/Montserrat%5Bwght%5D.ttf",
    "ArchivoBlack-Regular.ttf": GF + "archivoblack/ArchivoBlack-Regular.ttf",
    "Anton-Regular.ttf": GF + "anton/Anton-Regular.ttf",
    "BebasNeue-Regular.ttf": GF + "bebasneue/BebasNeue-Regular.ttf",
    "SpaceMono-Regular.ttf": GF + "spacemono/SpaceMono-Regular.ttf",
    "NotoSansTamil[wdth,wght].ttf": GF + "notosanstamil/NotoSansTamil%5Bwdth,wght%5D.ttf",
}
for st in ["Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]:
    FONTS[f"Poppins-{st}.ttf"] = GF + f"poppins/Poppins-{st}.ttf"

FLUENT = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/"
PROPS = ["File folder", "Clipboard", "Pencil", "Scissors", "Triangular ruler", "Straight ruler", "Keyboard",
         "Sparkles", "Star", "Pushpin", "Page facing up", "Clapper board", "Television", "Paperclip",
         "Light bulb", "Graduation cap", "Books", "Spiral notepad", "Thinking face"]  # Fluent Emoji 3D, MIT
for _p in ["Silkscreen-Bold.ttf", "Silkscreen-Regular.ttf"]:
    FONTS[_p] = GF + "silkscreen/" + _p

OTHER = {
    "haarcascade_frontalface_default.xml":
        "https://raw.githubusercontent.com/opencv/opencv/4.x/data/haarcascades/haarcascade_frontalface_default.xml",
}
SEG = {"u2net_human_seg.onnx": "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"}


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return "have"
    tmp = path + ".part"
    try:
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        os.replace(tmp, path)
        return "ok"
    except Exception as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        return f"FAILED ({e})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.expanduser("~/.cache/professionalshotss"))
    ap.add_argument("--no-seg", action="store_true")
    a = ap.parse_args()
    fd = os.path.join(a.dir, "fonts")
    os.makedirs(fd, exist_ok=True)
    bad = 0
    for name, url in FONTS.items():
        r = get(url, os.path.join(fd, name))
        bad += r.startswith("FAILED")
        if r != "have":
            print(f"{r:6} fonts/{name}")
    pd = os.path.join(a.dir, "props")
    os.makedirs(pd, exist_ok=True)
    for name in PROPS:
        fn = name.lower().replace(" ", "_") + "_3d.png"
        r = get(FLUENT + urllib.request.quote(name) + "/3D/" + fn, os.path.join(pd, fn))
        bad += r.startswith("FAILED")
    items = dict(OTHER)
    if not a.no_seg:
        items.update(SEG)
    for name, url in items.items():
        r = get(url, os.path.join(a.dir, name))
        bad += r.startswith("FAILED")
        print(f"{r:6} {name}")
    print(f"assets in {a.dir}" + (f" ({bad} failed: the renderer falls back where it can)" if bad else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
