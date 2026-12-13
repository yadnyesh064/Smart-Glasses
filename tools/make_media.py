"""Build the demo video, GIF and still images.   python3 tools/make_media.py [video|stills|all]

Needs: pip install pillow numpy playwright && playwright install chromium ; ffmpeg ; cd cad/webgl && npm install
The video is a CONCEPT ANIMATION made from the STL models and a simulated first-person view.
It is not footage of working glasses.
"""
import os, sys, math, random, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import Renderer

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MEDIA = os.path.join(REPO, "media")
W, H, FPS = 1280, 720, 30
os.makedirs(MEDIA, exist_ok=True)

# ---------------- style ----------------
BG0, BG1 = (9, 14, 26), (19, 30, 52)
CYAN, TEAL, WHITE, MUTED, AMBER, GREEN, RED = (46, 230, 255), (0, 194, 199), (234, 242, 255), (138, 160, 192), (255, 196, 90), (110, 231, 160), (255, 80, 80)


def _font(names, size):
    for n in names:
        for pat in (n, ):
            for p in glob.glob(pat):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
    return ImageFont.load_default()


def F(size, bold=False):
    if bold:
        return _font(["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"], size)
    return _font(["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"], size)


def MONO(size):
    return _font(["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"], size)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def seg(t, a, b):
    return ease((t - a) / (b - a))


_bg_cache = {}
def background(w=W, h=H):
    if (w, h) in _bg_cache:
        return _bg_cache[(w, h)].copy()
    yy = np.linspace(0, 1, h)[:, None, None]; xx = np.linspace(-1, 1, w)[None, :, None]
    base = np.array(BG0)[None, None, :] * (1 - yy) + np.array(BG1)[None, None, :] * yy
    glow = np.exp(-((xx * 0.9) ** 2 + ((yy - 0.55) * 1.4) ** 2) * 3.0) * np.array([10, 40, 60])[None, None, :]
    arr = np.clip(base + glow, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.broadcast_to(arr, (h, w, 3)).copy(), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    for gx in range(0, w, 48):
        for gy in range(0, h, 48):
            d.point((gx, gy), fill=(70, 100, 150, 70))
    _bg_cache[(w, h)] = im
    return im.copy()


def over(base, layer, xy=(0, 0)):
    base.alpha_composite(layer, xy); return base


def txt(d, xy, s, font, fill=WHITE, anchor="la", alpha=255):
    d.text(xy, s, font=font, fill=tuple(fill[:3]) + (alpha,), anchor=anchor)


def pill(im, xy, s, font, fg=WHITE, bg=(10, 16, 30, 190), pad=(18, 10), anchor="mm", alpha=1.0, outline=None):
    d0 = ImageDraw.Draw(im); l, t, r, b = d0.textbbox((0, 0), s, font=font, anchor="la")
    w, h = r - l + pad[0] * 2, b - t + pad[1] * 2
    x, y = xy
    if anchor[0] == "m": x -= w / 2
    if anchor[0] == "r": x -= w
    if anchor[1] == "m": y -= h / 2
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    d.rounded_rectangle((x, y, x + w, y + h), radius=h / 2, fill=(bg[0], bg[1], bg[2], int(bg[3] * alpha)), outline=outline)
    d.text((x + pad[0], y + pad[1] - t), s, font=font, fill=tuple(fg[:3]) + (int(255 * alpha),))
    im.alpha_composite(layer)


def footer(im, s="Concept animation of an open-source design. Not yet built or tested."):
    d = ImageDraw.Draw(im); txt(d, (im.width / 2, im.height - 16), s, F(14), MUTED, "mm", 200)


def fade_to_bg(img, a):          # a=1 visible, 0 = background colour
    if a >= 0.999: return img
    bg = background(img.width, img.height); return Image.blend(bg.convert("RGB"), img.convert("RGB"), max(0, a)).convert("RGBA")


# ---------------- 3D helpers ----------------
ORDER = ["frame", "lenses", "rtemple", "ltemple", "rlid", "llid", "xiao", "amp", "speaker", "battery", "camera", "led",
         "pod", "cap", "oled", "eyelens", "splitter"]
EX = {  # exploded offset of each part relative to its parent (STL mm)
    "frame": (0, 0, 0), "lenses": (0, 45, 0),
    "rtemple": (75, -35, 0), "ltemple": (-75, -35, 0),
    "rlid": (45, 0, 0), "llid": (-45, 0, 0), "xiao": (55, 0, 0), "amp": (62, 0, 0), "speaker": (58, 0, 0),
    "camera": (0, 45, 0), "led": (0, 45, 10), "battery": (-58, 0, 0),
    "pod": (10, -95, 30), "cap": (-48, 0, 0), "oled": (48, 0, 0), "eyelens": (30, 0, 26), "splitter": (-8, 0, 40),
}
PARENT = {"rlid": "rtemple", "xiao": "rtemple", "amp": "rtemple", "speaker": "rtemple", "camera": "rtemple", "led": "rtemple",
          "llid": "ltemple", "battery": "ltemple", "cap": "pod", "oled": "pod", "eyelens": "pod", "splitter": "pod"}
STEPS = {  # assembly windows (seconds): part -> (start, end)
    "rtemple": (0.6, 1.6), "ltemple": (0.7, 1.7), "xiao": (1.5, 2.3), "amp": (1.7, 2.5), "speaker": (1.9, 2.7), "battery": (1.6, 2.4),
    "camera": (2.3, 2.9), "led": (2.5, 3.0), "rlid": (3.0, 3.7), "llid": (3.1, 3.8), "oled": (3.0, 3.8), "eyelens": (3.3, 4.1),
    "splitter": (3.6, 4.4), "cap": (4.3, 5.0), "pod": (5.0, 6.2), "lenses": (6.2, 6.9)}


def offsets(t, steps=STEPS, t_all_exploded=None):
    """Offset vector of every part at time t (1 = exploded, 0 = assembled), children follow parents."""
    e = {}
    for n in ORDER:
        a, b = steps.get(n, (0, 0.001))
        e[n] = 1.0 - seg(t, a, b) if n in steps else 0.0
    off = {}
    def get(n):
        if n in off: return off[n]
        p = PARENT.get(n); base = get(p) if p else (0, 0, 0)
        v = tuple(base[i] + EX[n][i] * e[n] for i in range(3)); off[n] = v; return v
    for n in ORDER: get(n)
    return {k: list(v) for k, v in off.items()}, e


LABELS = {"frame": "Front frame with clear lenses", "rtemple": "Printed electronics temple", "ltemple": "Printed battery temple",
          "xiao": "XIAO ESP32S3 Sense  camera, mic, microSD", "amp": "I2S amplifier", "speaker": "Small speaker",
          "battery": "500 mAh LiPo battery", "oled": "0.49 in OLED display", "eyelens": "Eyepiece lens", "splitter": "Beam splitter",
          "cap": "Black light-trap cap", "pod": "Optics pod", "camera": "Camera", "led": "Recording light"}


def draw_labels(im, anchors, names, alpha=1.0, only_side=None):
    d = ImageDraw.Draw(im, "RGBA"); f = F(17)
    left = sorted([n for n in names if anchors[n][0] < W / 2], key=lambda n: anchors[n][1])
    right = sorted([n for n in names if anchors[n][0] >= W / 2], key=lambda n: anchors[n][1])
    for side, group in (("l", left), ("r", right)):
        y_prev = 70
        for n in group:
            ax, ay = anchors[n]
            y = max(ay, y_prev + 40); y = min(y, H - 70); y_prev = y
            x = 40 if side == "l" else W - 40
            s = LABELS[n]; tw = d.textlength(s, font=f)
            tx = x if side == "l" else x - tw
            col = (46, 230, 255, int(255 * alpha))
            ex = tx + tw + 12 if side == "l" else tx - 12
            d.line([(ex, y), (ax, ay)], fill=(46, 230, 255, int(150 * alpha)), width=1)
            d.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), outline=col, width=2)
            d.rounded_rectangle((tx - 10, y - 17, tx + tw + 10, y + 17), radius=8, fill=(8, 14, 28, int(200 * alpha)), outline=(46, 230, 255, int(110 * alpha)))
            d.text((tx, y), s, font=f, fill=(234, 242, 255, int(255 * alpha)), anchor="lm")


# ---------------- scenes ----------------
def scene_title(t, R):
    az = 18 + 32 * t / 3.5
    g, _ = R.frame(az=az, el=12, dist=350, target=[0, -35, 14], led=0)
    im = background(); over(im, g)
    d = ImageDraw.Draw(im); a = seg(t, 0.2, 1.0)
    txt(d, (70, 78), "SMART GLASSES", F(64, True), WHITE, "lm", int(255 * a)); txt(d, (70 + d.textlength("SMART GLASSES ", font=F(64, True)), 78), "v1", F(64, True), CYAN, "lm", int(255 * a))
    txt(d, (72, 134), "Camera  |  private heads-up display  |  voice AI", F(24), MUTED, "lm", int(255 * seg(t, 0.5, 1.3)))
    footer(im); return im


def scene_assembly(t, R, spin=True):
    off, e = offsets(t)
    p = seg(t, 0.0, 6.9)
    az = 28 + 22 * p + (18 * seg(t, 6.9, 9.3) if spin else 0)
    el = 22 - 10 * p; dist = 640 - 250 * p
    led = 0.5 + 0.5 * math.sin((t - 7) * 5) if t > 6.9 else 0
    txtmsg = "Hello|glasses!" if t > 7.2 else ""
    g, anchors = R.frame(az=az, el=el, dist=dist, target=[0, -40, 0], off=off, led=max(0, led), text=txtmsg)
    im = background(); over(im, g)
    names = []
    for n, (a, b) in STEPS.items():
        if n in LABELS and t > a and t < 6.2 and n not in ("lenses",):
            names.append(n)
    alpha = seg(t, 0.4, 0.9) * (1 - seg(t, 5.6, 6.2))
    if names: draw_labels(im, anchors, [n for n in names], alpha=min(1, alpha + 0.3 * (t > 0.9)))
    d = ImageDraw.Draw(im)
    cap = "Printed housings + off-the-shelf modules"
    if t > 6.9: cap = "Assembled: clear lenses, one-eye display, camera and recording light"
    txt(d, (W / 2, 52), cap, F(26, True), WHITE, "mm", int(255 * seg(t, 0.2, 0.8)))
    footer(im); return im


OPT_STEPS = [("1", "The OLED shows route text", 0.7), ("2", "A small lens focuses the image", 1.9), ("3", "A beam splitter reflects it into your eye", 3.1),
             ("4", "You still see the real world through the glass", 4.3), ("5", "A black cap absorbs stray light, so the display stays private", 5.4)]
def scene_optics(t, R):
    path = seg(t, 1.0, 4.0)
    g, an = R.frame(az=0, el=74, dist=235, target=[80, -30, 0], xray=0.9, eye=1, path=path, text="<- LEFT|200 m",
                    hide=["frame", "lenses", "ltemple", "llid", "rlid", "led", "camera", "battery"])
    im = background(); over(im, g)
    d = ImageDraw.Draw(im)
    txt(d, (60, 66), "How the display works", F(40, True), WHITE, "lm", int(255 * seg(t, 0, 0.6)))
    y = 130
    for n, s, t0 in OPT_STEPS:
        a = seg(t, t0, t0 + 0.5)
        if a > 0:
            d.ellipse((60, y - 15, 90, y + 15), fill=(0, 194, 199, int(255 * a))); txt(d, (75, y), n, F(18, True), (5, 12, 22), "mm", int(255 * a))
            txt(d, (104, y), s, F(21), WHITE, "lm", int(255 * a))
        y += 46
    # real-world arrow toward the splitter from the front (top of the picture)
    sx, sy = an["splitter"]
    a = seg(t, 4.3, 4.9)
    if a > 0:
        d.line([(sx, sy - 190), (sx, sy - 40)], fill=(255, 196, 90, int(230 * a)), width=4)
        d.polygon([(sx - 10, sy - 52), (sx + 10, sy - 52), (sx, sy - 32)], fill=(255, 196, 90, int(230 * a)))
        txt(d, (sx + 16, sy - 150), "real world", F(18), AMBER, "lm", int(255 * a))
    ex, ey = an["splitter"]
    txt(d, (sx - 6, sy + 78), "to your eye", F(16), CYAN, "mm", int(255 * seg(t, 3.0, 3.6)))
    footer(im); return im


# ----- simulated first-person view -----
_city = {}
def city():
    if _city: return _city
    rnd = random.Random(7); SW = 3200
    sky = np.zeros((H, W, 3), np.uint8)
    top, mid, hor = np.array([14, 24, 58]), np.array([86, 70, 120]), np.array([246, 160, 112])
    for y in range(H):
        u = y / 470
        c = top + (mid - top) * min(1, u * 1.6) if u < 0.6 else mid + (hor - mid) * min(1, (u - 0.6) / 0.4)
        sky[y, :] = np.clip(c, 0, 255)
    sky = Image.fromarray(sky).convert("RGBA")
    far = Image.new("RGBA", (SW, H), (0, 0, 0, 0)); d = ImageDraw.Draw(far); x = -20
    while x < SW:
        w = rnd.randint(70, 150); h = rnd.randint(110, 260); d.rectangle((x, 470 - h, x + w, 470), fill=(52, 50, 92, 255)); x += w + rnd.randint(-10, 10)
    mid = Image.new("RGBA", (SW, H), (0, 0, 0, 0)); d = ImageDraw.Draw(mid); x = -30
    while x < SW:
        if 2020 < x < 2560: x = 2560; continue
        w = rnd.randint(110, 210); h = rnd.randint(170, 380); d.rectangle((x, 500 - h, x + w, 500), fill=(24, 28, 54, 255))
        for wx in range(x + 12, x + w - 14, 24):
            for wy in range(500 - h + 16, 480, 30):
                if rnd.random() < 0.33: d.rectangle((wx, wy, wx + 10, wy + 14), fill=(255, 206, 120, 255))
        x += w + rnd.randint(0, 14)
    # town hall with clock tower
    d.rectangle((2060, 330, 2520, 500), fill=(78, 66, 76, 255)); d.rectangle((2210, 130, 2370, 500), fill=(86, 72, 80, 255))
    d.polygon([(2200, 130), (2380, 130), (2290, 20)], fill=(58, 48, 62, 255))
    d.ellipse((2236, 170, 2344, 278), fill=(240, 232, 214, 255), outline=(40, 34, 40, 255), width=4)
    d.line([(2290, 224), (2290, 190)], fill=(30, 26, 30, 255), width=5); d.line([(2290, 224), (2316, 232)], fill=(30, 26, 30, 255), width=4)
    for wx in range(2086, 2200, 40):
        for wy in (360, 430): d.rectangle((wx, wy, wx + 20, wy + 40), fill=(255, 214, 140, 255))
    for wx in range(2400, 2500, 40):
        for wy in (360, 430): d.rectangle((wx, wy, wx + 20, wy + 40), fill=(255, 214, 140, 255))
    d.rectangle((2262, 340, 2318, 500), fill=(40, 30, 36, 255))
    _city.update(sky=sky, far=far, mid=mid); return _city


def pov_background(t_pan, dash_t):
    c = city(); im = c["sky"].copy()
    ox_far, ox_mid = int(t_pan * 0.5), int(t_pan)
    im.alpha_composite(c["far"].crop((ox_far, 0, ox_far + W, H))); im.alpha_composite(c["mid"].crop((ox_mid, 0, ox_mid + W, H)))
    d = ImageDraw.Draw(im, "RGBA"); d.rectangle((0, 500, W, H), fill=(38, 40, 52, 255))
    for y in range(500, H, 4):
        u = (y - 500) / 220; d.line([(0, y), (W, y)], fill=(30 + int(25 * u), 32 + int(25 * u), 44 + int(25 * u), 255))
    vx = 640 - t_pan * 0.05
    for k in range(10):
        u = ((k + dash_t) % 10) / 10.0; y = 500 + 220 * u ** 2; w = 3 + 36 * u ** 2; hh = 4 + 40 * u ** 2
        d.polygon([(vx - w, y), (vx + w, y), (vx + w * 1.25, y + hh), (vx - w * 1.25, y + hh)], fill=(240, 220, 150, 235))
    return im


_hud = {}
def hud_image(text, scale=5, color=(150, 255, 255)):
    key = (text, scale)
    if key in _hud: return _hud[key]
    m = Image.new("1", (64, 32), 0); d = ImageDraw.Draw(m); d.fontmode = "1"; f = MONO(10)
    for i, line in enumerate(text.split("|")): d.text((1, i * 11 - 1), line, font=f, fill=1)
    arr = np.array(m, bool); out = np.zeros((32 * scale, 64 * scale, 4), np.uint8)
    for y, x in zip(*np.nonzero(arr)): out[y * scale:y * scale + scale - 1, x * scale:x * scale + scale - 1] = (*color, 255)
    im = Image.fromarray(out, "RGBA"); glow = im.filter(ImageFilter.GaussianBlur(3)); glow = Image.blend(Image.new("RGBA", glow.size, 0), glow, 0.5)
    res = Image.new("RGBA", im.size); res.alpha_composite(glow); res.alpha_composite(im); _hud[key] = res; return res


def lens_mask():
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); d.rounded_rectangle((170, 18, 1110, 702), radius=150, fill=255)
    return m.filter(ImageFilter.GaussianBlur(5))
_mask = {}


def pov_frame(pan, dash, hud_text, hud_a=1.0, flash=0.0, rec=None):
    if "m" not in _mask:
        _mask["m"] = lens_mask()
        v = np.linspace(-1, 1, W)[None, :]; u = np.linspace(-1, 1, H)[:, None]; vig = np.clip(1 - 0.38 * (v ** 2 + u ** 2), 0, 1)
        _mask["v"] = vig
    scene = pov_background(pan, dash).convert("RGB"); arr = np.asarray(scene, np.float32) * _mask["v"][:, :, None]
    scene = Image.fromarray(arr.astype(np.uint8))
    dark = Image.new("RGB", (W, H), (7, 10, 18)); im = Image.composite(scene, dark, _mask["m"]).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA"); d.rounded_rectangle((170, 18, 1110, 702), radius=150, outline=(90, 104, 130, 160), width=3)
    # splitter hint
    d.polygon([(680, 120), (700, 112), (1030, 112), (1030, 300), (700, 300), (680, 292)], outline=(120, 230, 255, 40), fill=(120, 230, 255, 10))
    if hud_text:
        h = hud_image(hud_text); lay = Image.new("RGBA", im.size, 0); lay.alpha_composite(h, (708, 122))
        if hud_a < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * hud_a)))
        im.alpha_composite(lay)
    if flash > 0: im.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, int(255 * flash))))
    pill(im, (40, 34), "Simulated first-person view  |  demo script", F(15), MUTED, anchor="lm")
    return im


def subtitle(im, who, s, a=1.0, col=WHITE):
    pill(im, (W / 2, H - 52), "", F(22), anchor="mm", alpha=0)  # no-op keeps API symmetrical
    f = F(24); full = f"{who}  {s}"; d = ImageDraw.Draw(im)
    pill(im, (W / 2, H - 56), full, f, col, bg=(8, 12, 24, 215), pad=(26, 14), alpha=a)


def scene_pov(t, R):
    pan = 1750 * t / 12.5; dash = t * 1.6
    seq = [(0.8, 2.6, "Head north|on Main St"), (2.6, 4.6, "-> Turn|right in|200 m"), (4.6, 6.2, "-> Turn|right in|50 m"),
           (6.4, 7.6, "Listening|..."), (7.9, 8.8, "Photo|sent"), (8.8, 9.8, "Thinking|..."), (9.8, 12.6, "Town hall|with clock|tower")]
    text = ""; 
    for a, b, s in seq:
        if a <= t < b: text = s
    flash = max(0.0, 1 - (t - 7.7) / 0.3) if 7.7 <= t < 8.0 else 0.0
    im = pov_frame(pan, dash, text, hud_a=0.95, flash=flash)
    if 6.4 <= t < 8.0: subtitle(im, "You:", "“What building is that?”", seg(t, 6.4, 6.7))
    if 9.8 <= t: subtitle(im, "AI (spoken):", "“That looks like a town hall with a clock tower.”", seg(t, 9.8, 10.1))
    if t < 6.2:
        d = ImageDraw.Draw(im); pill(im, (W / 2, H - 56), "Google Maps → phone → Bluetooth → glasses display", F(22), WHITE, bg=(8, 12, 24, 215), pad=(26, 14), alpha=seg(t, 0.8, 1.2))
    return im


def scene_rec(t, R, cache={}):
    on = int(t * 2) % 2 == 0
    if on not in cache:
        g, _ = R.frame(az=24, el=10, dist=300, target=[0, -20, 6], led=1.0 if on else 0.0)
        cache[on] = g.resize((560, 315), Image.LANCZOS)
    rec_t = int(3 + t)
    im = pov_frame(1750 + 80 * t, 4 + t * 1.6, f"REC {('o' if on else ' ')}|00:{rec_t:02d}|SD card")
    d = ImageDraw.Draw(im, "RGBA")
    box = Image.new("RGBA", (580, 335), (8, 12, 24, 235)); bd = ImageDraw.Draw(box); bd.rounded_rectangle((0, 0, 579, 334), radius=16, outline=(46, 230, 255, 160), width=2)
    box.alpha_composite(cache[on], (10, 10)); im.alpha_composite(box, (670, 350))
    pill(im, (960, 330), "The recording light is visible to everyone nearby", F(19), WHITE, bg=(8, 12, 24, 225))
    return im


def node(im, cx, cy, title, sub, col, kind):
    d = ImageDraw.Draw(im, "RGBA"); w, h = 210, 150
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=22, fill=(14, 22, 40, 235), outline=col + (230,), width=3)
    if kind == "glasses":
        d.rounded_rectangle((cx - 52, cy - 38, cx - 6, cy - 6), radius=10, outline=WHITE, width=4); d.rounded_rectangle((cx + 6, cy - 38, cx + 52, cy - 6), radius=10, outline=WHITE, width=4); d.line([(cx - 6, cy - 22), (cx + 6, cy - 22)], fill=WHITE, width=4)
    elif kind == "phone":
        d.rounded_rectangle((cx - 22, cy - 44, cx + 22, cy + 6), radius=8, outline=WHITE, width=4); d.ellipse((cx - 3, cy - 2, cx + 3, cy + 4), fill=WHITE)
    elif kind == "server":
        for k in range(3): d.rounded_rectangle((cx - 40, cy - 46 + k * 18, cx + 40, cy - 32 + k * 18), radius=4, outline=WHITE, width=3)
    else:
        d.ellipse((cx - 38, cy - 44, cx + 38, cy + 4), outline=WHITE, width=4); d.arc((cx - 20, cy - 34, cx + 20, cy - 4), 200, 340, fill=col, width=4)
    txt(d, (cx, cy + 30), title, F(20, True), WHITE, "mm"); txt(d, (cx, cy + 54), sub, F(15), MUTED, "mm")


def scene_flow(t, R):
    im = background(); d = ImageDraw.Draw(im, "RGBA")
    X = [170, 480, 790, 1100]; Y = 300
    txt(d, (60, 70), "What happens when you ask a question", F(38, True), WHITE, "lm")
    labels = [("Bluetooth LE", 325), ("HTTPS", 635), ("API call", 945)]
    for (s, x) in labels:
        d.line([(x - 100, Y), (x + 100, Y)], fill=(138, 160, 192, 130), width=3); txt(d, (x, Y - 24), s, F(14), MUTED, "mm")
    srv_hi = 1.0 if 2.3 < t < 4.6 else 0.0
    node(im, X[0], Y, "Glasses", "camera, mic, display", CYAN, "glasses"); node(im, X[1], Y, "Phone", "Android app", CYAN, "phone")
    node(im, X[2], Y, "Your server", "holds the API key", AMBER if srv_hi else CYAN, "server"); node(im, X[3], Y, "AI model", "vision + language", CYAN, "cloud")
    # packets: (start,end,from_idx,to_idx,color)
    pk = [(0.6, 1.6, 0, 1, CYAN), (1.6, 2.6, 1, 2, CYAN), (2.6, 3.6, 2, 3, CYAN), (3.8, 4.6, 3, 2, GREEN), (4.6, 5.3, 2, 1, GREEN), (5.3, 6.0, 1, 0, GREEN)]
    for a, b, i, j, c in pk:
        if a <= t <= b:
            u = ease((t - a) / (b - a)); x = X[i] + (X[j] - X[i]) * u
            d.ellipse((x - 11, Y - 11, x + 11, Y + 11), fill=c + (255,)); d.ellipse((x - 20, Y - 20, x + 20, Y + 20), fill=c + (60,))
    caps = [(0.5, "1  Photo and your spoken question go to the phone"), (1.6, "2  The phone forwards them to your own server"), (2.6, "3  Your server adds the secret key and calls the AI model"),
            (3.8, "4  The answer comes back"), (5.3, "5  The phone speaks it and shows short text on the glasses")]
    cur = [c for c in caps if t >= c[0]]
    if cur: pill(im, (W / 2, 520), cur[-1][1], F(26, True), WHITE, bg=(8, 12, 24, 230), pad=(30, 16))
    txt(d, (W / 2, 590), "The API key never lives inside the phone app", F(18), AMBER, "mm", int(255 * seg(t, 2.6, 3.2)))
    footer(im); return im


def scene_end(t, R):
    g, _ = R.frame(az=-35 + 70 * t / 4.5, el=12, dist=420, target=[-20, -35, 10], led=0.6 + 0.4 * math.sin(t * 5))
    im = background(); over(im, g)
    d = ImageDraw.Draw(im); a = seg(t, 0.1, 0.8)
    txt(d, (70, 100), "Open source", F(54, True), WHITE, "lm", int(255 * a)); txt(d, (70, 160), "Build it, change it, make it yours.", F(26), MUTED, "lm", int(255 * a))
    items = ["Printable STL parts and source", "ESP32-S3 firmware (Arduino)", "Android app and AI proxy server", "Parts about ₹4,000–7,800"]
    for i, s in enumerate(items):
        al = seg(t, 0.6 + 0.3 * i, 1.0 + 0.3 * i); d.ellipse((72, 232 + i * 46 - 7, 86, 232 + i * 46 + 7), fill=CYAN + (int(255 * al),)); txt(d, (104, 232 + i * 46), s, F(24), WHITE, "lm", int(255 * al))
    pill(im, (70, 470), "github.com/your-username/smart-glasses", MONO(22), CYAN, bg=(8, 12, 24, 230), pad=(24, 14), anchor="lm", alpha=seg(t, 1.8, 2.4))
    footer(im); return im


SCENES = [("title", scene_title, 3.5), ("assembly", scene_assembly, 9.3), ("optics", scene_optics, 7.0), ("pov", scene_pov, 12.5),
          ("rec", scene_rec, 4.0), ("flow", scene_flow, 6.2), ("end", scene_end, 4.5)]


def build_video(path):
    R = Renderer(W, H, port=8771)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    starts = {}; total = 0
    for name, fn, dur in SCENES:
        n = int(dur * FPS); starts[name] = total / FPS
        for i in range(n):
            t = i / FPS; im = fn(t, R)
            a = min(seg(i, 0, 8), 1 - seg(i, n - 8, n)) if name not in ("title",) else 1 - seg(i, n - 8, n)
            if name == "end": a = seg(i, 0, 8)
            ff.stdin.write(fade_to_bg(im, a).convert("RGB").tobytes()); total += 1
        print(name, "done", flush=True)
    ff.stdin.close(); ff.wait(); R.close(); print("video frames", total, "starts", starts)
    return starts


def build_stills():
    R = Renderer(1600, 900, port=8772)
    # exploded
    off, _ = offsets(0.0)
    g, an = R.frame(az=34, el=20, dist=640, target=[0, -40, 0], off=off)
    im = background(1600, 900); over(im, g); draw_labels_wide(im, an, [n for n in LABELS if n not in ("camera", "led")], 1600, 900)
    d = ImageDraw.Draw(im); txt(d, (800, 56), "Exploded view", F(36, True), WHITE, "mm"); footer(im, "Preview of the first-draft design. Not yet built or tested.")
    im.convert("RGB").save(os.path.join(MEDIA, "exploded_view.png"))
    # optics
    g, an = R.frame(az=0, el=74, dist=235, target=[80, -30, 0], xray=0.9, eye=1, path=1.0, text="<- LEFT|200 m", hide=["frame", "lenses", "ltemple", "llid", "rlid", "led", "camera", "battery"])
    im = background(1600, 900); over(im, g); d = ImageDraw.Draw(im); txt(d, (70, 70), "How the display works", F(40, True), WHITE, "lm")
    y = 140
    for n, s, _ in OPT_STEPS:
        d.ellipse((70, y - 15, 100, y + 15), fill=TEAL + (255,)); txt(d, (85, y), n, F(18, True), (5, 12, 22), "mm"); txt(d, (114, y), s, F(21), WHITE, "lm"); y += 46
    footer(im, "Schematic x-ray view of the first-draft design."); im.convert("RGB").save(os.path.join(MEDIA, "optics_xray.png"))
    R.close()
    # hero banner
    R2 = Renderer(1600, 560, port=8773)
    g, _ = R2.frame(az=-30, el=11, dist=360, target=[-24, -35, 12], led=0.0)
    im = background(1600, 560); over(im, g); d = ImageDraw.Draw(im)
    txt(d, (80, 190), "SMART GLASSES", F(84, True), WHITE, "lm"); txt(d, (80 + d.textlength("SMART GLASSES ", font=F(84, True)), 190), "v1", F(84, True), CYAN, "lm")
    txt(d, (84, 262), "Camera  |  private heads-up display  |  Bluetooth  |  voice AI", F(28), MUTED, "lm")
    txt(d, (84, 330), "Open-source DIY prototype, parts about ₹4,000–7,800", F(22), WHITE, "lm")
    pill(im, (84, 400), "Early draft: not yet built or tested", F(18), AMBER, bg=(40, 30, 10, 220), anchor="lm", outline=(255, 196, 90, 140))
    im.convert("RGB").save(os.path.join(MEDIA, "hero_banner.png")); R2.close()
    # views strip
    R3 = Renderer(900, 600, port=8774); tiles = []
    for az, el, label in ((0, 0, "Front"), (40, 14, "Three-quarter"), (90, 0, "Side"), (0, 88, "Top")):
        g, _ = R3.frame(az=az, el=el, dist=330 if el < 80 else 360, target=[0, -40, 0] if az != 90 else [0, -45, 0], led=0.0)
        tile = background(900, 600); over(tile, g); ImageDraw.Draw(tile).text((24, 24), label, font=F(30, True), fill=WHITE); tiles.append(tile.resize((600, 400), Image.LANCZOS))
    R3.close()
    sheet = Image.new("RGBA", (1200, 800)); [sheet.alpha_composite(t, ((i % 2) * 600, (i // 2) * 400)) for i, t in enumerate(tiles)]
    sheet.convert("RGB").save(os.path.join(MEDIA, "views.png"))
    # POV + flow stills (no 3D needed except placeholder)
    pov_t = scene_pov(4.0, None); pov_t.convert("RGB").save(os.path.join(MEDIA, "pov_navigation.png"))
    scene_pov(11.5, None).convert("RGB").save(os.path.join(MEDIA, "pov_ai_answer.png"))
    scene_flow(5.8, None).convert("RGB").save(os.path.join(MEDIA, "system_flow.png"))
    print("stills done")


def draw_labels_wide(im, anchors, names, w, h):
    global W, H
    oW, oH = W, H; W, H = w, h
    try: draw_labels(im, anchors, names, 1.0)
    finally: W, H = oW, oH


def build_gif(mp4, gif, starts):
    a0, a1 = starts["assembly"] + 0.3, starts["assembly"] + 8.0
    p0, p1 = starts["pov"] + 0.5, starts["pov"] + 12.0
    fc = (f"[0:v]trim={a0}:{a1},setpts=PTS-STARTPTS[a];[0:v]trim={p0}:{p1},setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,"
          f"fps=12,scale=720:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-filter_complex", fc, "-loop", "0", gif], check=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("stills", "all"): build_stills()
    if what in ("video", "all"):
        mp4 = os.path.join(MEDIA, "demo_silent.mp4"); starts = build_video(mp4)
        build_gif(mp4, os.path.join(MEDIA, "demo.gif"), starts)
