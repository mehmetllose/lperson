# lPerson alternatif uygulama ikonları (1.1.85): Okyanus, Kış, Kağıt, Orman, Gece.
# Kullanım: python gen-app-icons.py <lperson_launcher.png> <çıktı klasörü>
# Android'de eski takma adların (neon, sunset, line, gold, retro) yerine geçer; böylece seçili ikonu olan telefonda ikon kaybolmaz.
import sys, math, random, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1], pathlib.Path(sys.argv[2])
S = 1296  # 432 x 3
logo = np.asarray(Image.open(src).convert("RGB").resize((S, S), Image.LANCZOS)).astype(np.float32)
sat = logo.max(2) - logo.min(2)
yellow = Image.fromarray(((sat > 40) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
acc = np.asarray(yellow) > 0
al_y = np.clip((255 - logo[..., 2]) / 235, 0, 1)
al_g = np.clip((255 - logo.mean(2)) / (255 - 112), 0, 1)
A = Image.fromarray((np.where(acc, al_y, 0) * 255).astype(np.uint8))      # çubuk + kişi + l
B = Image.fromarray((np.where(acc, 0, al_g) * 255).astype(np.uint8))      # halka + yazı

def grad(c1, c2):
    t = np.linspace(0, 1, S, dtype=np.float32)[:, None, None]
    a = np.array(c1, np.float32) * (1 - t) + np.array(c2, np.float32) * t
    return Image.fromarray(np.broadcast_to(a, (S, S, 3)).astype(np.uint8).copy())
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def wave(d, y, amp, n, ph, fill):
    d.polygon([(x, y + amp * math.sin(x / S * math.pi * 2 * n + ph)) for x in range(0, S + 1, 4)] + [(S, S), (0, S)], fill=fill)
def glow(im, box, col, blur):
    l = Image.new("L", (S, S)); ImageDraw.Draw(l).ellipse(box, fill=255)
    im.paste(Image.new("RGB", (S, S), col), (0, 0), l.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v // 2))

def okyanus():
    im = grad(rgb("#1487a8"), rgb("#03304a")); d = ImageDraw.Draw(im)
    wave(d, 930, 26, 2.2, .4, rgb("#0b5674")); wave(d, 990, 24, 2.6, 2.2, rgb("#084560")); wave(d, 1045, 20, 2.0, 4.1, rgb("#05344b"))
    return im, "#7ff0dc", "#ffffff"
def kis():
    im = grad(rgb("#e9f5ff"), rgb("#a9d0f2")); d = ImageDraw.Draw(im); r = random.Random(4)
    for _ in range(46):
        x, y, q = r.randrange(S), r.randrange(S), r.choice([5, 7, 9, 12]); d.ellipse((x - q, y - q, x + q, y + q), fill=(255, 255, 255))
    wave(d, 1010, 26, 1.1, .8, rgb("#f4faff")); wave(d, 1050, 18, 1.6, 3, (255, 255, 255))
    return im, "#2f7de1", "#1b3a5f"
def kagit():
    im = Image.new("RGB", (S, S), rgb("#f6eedb")); d = ImageDraw.Draw(im)
    for y in range(230, S, 92): d.line((0, y, S, y), fill=rgb("#dfd5bd"), width=5)
    d.line((262, 0, 262, S), fill=rgb("#eab3a4"), width=6)
    return im, "#d9472b", "#2b2b3a"
def orman():
    im = grad(rgb("#2f7a52"), rgb("#0f3a27")); d = ImageDraw.Draw(im)
    def pine(x, y, h, c):
        for k in range(3):
            w = h * (.2 + .1 * k); t = y - h + h * .26 * k
            d.polygon([(x, t), (x - w, t + h * .46), (x + w, t + h * .46)], fill=c)
    for i, x in enumerate(range(150, S, 118)): pine(x, 1090, 200 + (i * 53) % 70, rgb("#1b5238"))
    for i, x in enumerate(range(90, S, 150)): pine(x, 1170, 190 + (i * 37) % 60, rgb("#0c2f20"))
    return im, "#c6ec6f", "#fbf7e8"
def gece():
    im = grad(rgb("#3a2a7a"), rgb("#120b33")); r = random.Random(11)
    glow(im, (800, 200, 1080, 480), rgb("#8f7be8"), 60); d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y, q = r.randrange(S), r.randrange(S), r.choice([2, 3, 4, 5]); d.ellipse((x - q, y - q, x + q, y + q), fill=rgb("#d9d2ff"))
    m = Image.new("L", (S, S)); md = ImageDraw.Draw(m)
    md.ellipse((905, 262, 1015, 372), fill=255); md.ellipse((873, 246, 983, 356), fill=0)
    im.paste(Image.new("RGB", (S, S), rgb("#ffe6a8")), (0, 0), m)
    return im, "#ffc977", "#f1edff"

SLOTS = {"okyanus": "neon", "kis": "sunset", "kagit": "line", "orman": "gold", "gece": "retro"}
DP = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
for name, fn in (("okyanus", okyanus), ("kis", kis), ("kagit", kagit), ("orman", orman), ("gece", gece)):
    im, ca, cb = fn()
    im.paste(Image.new("RGB", (S, S), rgb(cb)), (0, 0), B); im.paste(Image.new("RGB", (S, S), rgb(ca)), (0, 0), A)
    slot = SLOTS[name]
    p = out / "res" / "drawable-nodpi"; p.mkdir(parents=True, exist_ok=True)
    im.resize((432, 432), Image.LANCZOS).save(p / f"lperson_launcher_{slot}.png")
    c = im.crop((216, 216, 1080, 1080)); q = c.width
    def shaped(rad):
        m = Image.new("L", (q, q)); ImageDraw.Draw(m).rounded_rectangle((0, 0, q - 1, q - 1), rad, fill=255)
        o = c.convert("RGBA"); o.putalpha(m); return o
    sq, ro = shaped(int(q * .22)), shaped(q // 2)
    for dp, n in DP.items():
        p = out / "res" / f"mipmap-{dp}"; p.mkdir(parents=True, exist_ok=True)
        sq.resize((n, n), Image.LANCZOS).save(p / f"ic_launcher_{slot}.png"); ro.resize((n, n), Image.LANCZOS).save(p / f"ic_launcher_{slot}_round.png")
    (out / "web").mkdir(exist_ok=True); sq.resize((144, 144), Image.LANCZOS).save(out / "web" / f"app-icon-{name}.png")
