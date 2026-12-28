"""Compositeur des Reels « La vie de club » — 1080x1920, 30 i/s.
Usage : python3 compose.py r1|r2 [--stills 0.3,3,7,10,13,16.5] [--out f.mp4]
"""
import json, sys, subprocess, math, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
from scen import R1, R2

W, H, FPS = 1080, 1920, 30
SRC = "/home/claude/golf/instagram/2027-01-v2/src/"
CRAIE = (242, 243, 238); SAUGE = (141, 156, 130); LIME = (181, 245, 82); NUIT = (15, 18, 14)

# ---------- textes (masques blancs sur noir rendus dans le navigateur) ----------
SHEET = {d["id"]: d for d in json.load(open("sheet.json"))}
PAGES = {}
def page(p, side):
    k = (p, side)
    if k not in PAGES:
        PAGES[k] = np.asarray(Image.open(f"pages/p{p}{side}.png").convert("L"))
    return PAGES[k]
def sprite(sid):
    d = SHEET[sid]; col = 0 if d["x"] < 960 else 1
    x = d["x"] - 960 * col
    a = page(d["page"], "LR"[col])[d["y"]:d["y"] + d["h"], x:x + d["w"]].astype(np.float32) / 255.0
    ys, xs = np.nonzero(a > 0.02)
    return dict(a=a, x0=int(xs.min()), x1=int(xs.max()) + 1, y0=int(ys.min()), y1=int(ys.max()) + 1)

def paste(dst, spr, x, y, color, alpha=1.0):
    """Colle le masque spr (origine de mise en page = coin haut-gauche du sprite) en (x, y)."""
    if alpha <= 0.003: return
    a = spr["a"]; h, w = a.shape
    x, y = int(round(x)), int(round(y))
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if X1 <= X0 or Y1 <= Y0: return
    m = a[Y0 - y:Y1 - y, X0 - x:X1 - x][..., None] * alpha
    roi = dst[Y0:Y1, X0:X1].astype(np.float32)
    dst[Y0:Y1, X0:X1] = (roi * (1 - m) + np.array(color, np.float32) * m).astype(np.uint8)

def blend_rgba(dst, img, x, y, alpha=1.0):
    """img : float32 HxWx4 (rgb 0-255, a 0-1)."""
    if alpha <= 0.003: return
    h, w = img.shape[:2]; x, y = int(round(x)), int(round(y))
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if X1 <= X0 or Y1 <= Y0: return
    s = img[Y0 - y:Y1 - y, X0 - x:X1 - x]
    m = s[..., 3:4] * alpha
    roi = dst[Y0:Y1, X0:X1].astype(np.float32)
    dst[Y0:Y1, X0:X1] = (roi * (1 - m) + s[..., :3] * m).astype(np.uint8)

# ---------- formes antialiasées (dessinées une fois, 4x puis réduites) ----------
def rrect_mask(w, h, r, ss=4):
    im = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
def ring_mask(w, h, r, t, ss=4):
    im = Image.new("L", (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    d.rounded_rectangle([t * ss, t * ss, (w - t) * ss - 1, (h - t) * ss - 1], (r - t) * ss, fill=0)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
def disc(d, ss=4):
    im = Image.new("L", (d * ss, d * ss), 0)
    ImageDraw.Draw(im).ellipse([0, 0, d * ss - 1, d * ss - 1], fill=255)
    return np.asarray(im.resize((d, d), Image.LANCZOS)).astype(np.float32) / 255.0

def ease_out(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def win(t, a, b, fi=0.35, fo=0.35):
    """1 entre a et b, fondus d'entrée/sortie."""
    if t < a or t > b: return 0.0
    return min(ease_io((t - a) / fi) if fi else 1, ease_io((b - t) / fo) if fo else 1)

# ---------- carte notification ----------
CX, CW, PAD, R, AV = 64, 880, 30, 38, 76
GAP = 18
def build_card(R_, i):
    tm, snd, ini, col, msg = R_["notifs"][i]; r = R_["id"]
    s_snd, s_tm, s_ini, s_msg = (sprite(f"{r}_n{i}_{k}") for k in ("snd", "tm", "ini", "msg"))
    msg_h = s_msg["y1"] - s_msg["y0"]
    h = PAD + 40 + 10 + msg_h + PAD + 4
    h = max(h, PAD * 2 + AV)
    layer = np.zeros((h, CW, 4), np.float32)        # texte + avatar, par-dessus le verre
    def put(spr, x, y, color, a=1.0):
        aa = spr["a"]; hh, ww = aa.shape
        x, y = int(round(x)), int(round(y))
        X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + ww, CW), min(y + hh, h)
        m = aa[Y0 - y:Y1 - y, X0 - x:X1 - x] * a
        L = layer[Y0:Y1, X0:X1]
        L[..., :3] = L[..., :3] * (1 - m[..., None]) + np.array(color, np.float32) * m[..., None]
        L[..., 3] = L[..., 3] + m * (1 - L[..., 3])
    # avatar pastel + initiales
    dm = disc(AV); ax, ay = PAD, PAD
    sub = layer[ay:ay + AV, ax:ax + AV]
    sub[..., :3] = np.array(col, np.float32); sub[..., 3] = dm
    iw = s_ini["x1"] - s_ini["x0"]; ih = s_ini["y1"] - s_ini["y0"]
    put(s_ini, ax + (AV - iw) / 2 - s_ini["x0"], ay + (AV - ih) / 2 - s_ini["y0"], NUIT)
    tx = PAD + AV + 24
    # expéditeur (encre alignée sur le haut de l'avatar + 6)
    put(s_snd, tx - s_snd["x0"], PAD + 6 - s_snd["y0"], CRAIE)
    # heure, alignée à droite, même ligne de base approx.
    put(s_tm, CW - PAD - (s_tm["x1"] - s_tm["x0"]) - s_tm["x0"],
        PAD + 6 + (s_snd["y1"] - s_snd["y0"]) - (s_tm["y1"] - s_tm["y0"]) - s_tm["y0"], SAUGE)
    # message
    put(s_msg, tx - s_msg["x0"], PAD + 40 + 14 - s_msg["y0"], (226, 229, 220))
    return dict(h=h, layer=layer, mask=rrect_mask(CW, h, R), ring=ring_mask(CW, h, R, 2))

# ---------- fond ----------
def load_bg(name, cx, dim=0.62, topk=0.34, tops=0.80):
    im = cv2.cvtColor(cv2.imread(SRC + name), cv2.COLOR_BGR2RGB)
    ih, iw = im.shape[:2]
    cw = int(ih * W / H); x0 = int(min(max(cx * iw - cw / 2, 0), iw - cw))
    crop = im[:, x0:x0 + cw]
    S = 1.12
    base = cv2.resize(crop, (int(W * S), int(H * S)), interpolation=cv2.INTER_CUBIC)
    # assombrissement + dégradés haut/bas vers la nuit
    f = base.astype(np.float32) * dim
    yy = np.linspace(0, 1, base.shape[0], dtype=np.float32)[:, None, None]
    top = np.clip(1 - yy / topk, 0, 1) ** 1.4 * tops
    bot = np.clip((yy - 0.66) / 0.34, 0, 1) ** 1.3 * 0.85
    k = np.maximum(top, bot)
    f = f * (1 - k) + np.array(NUIT, np.float32) * k
    return f.astype(np.uint8)

def frame_bg(base, t, T):
    s = 1.0 + 0.07 * (t / T)                 # zoom lent
    bh, bw = base.shape[:2]
    z = s / 1.12                              # base déjà agrandie de 12 %
    M = np.float32([[z, 0, (W - bw * z) / 2], [0, z, (H - bh * z) / 2 - 20 * t / T]])
    return cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def blur_q(img, sigma_full):
    q = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(q, (0, 0), sigma_full / 4)
    return cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)

# ---------- scénario ----------
def timeline(R_):
    n = len(R_["notifs"])
    gaps = [1.05, 0.95, 0.85, 0.78, 0.7, 0.62, 0.56, 0.52, 0.5]
    ts = [0.55]
    for g in gaps[:n - 1]: ts.append(ts[-1] + g)
    t_end_notifs = ts[-1] + 1.35
    P = (t_end_notifs, t_end_notifs + 3.2)            # chute
    S = (P[1], P[1] + 2.9)                            # partage
    E = (S[1], S[1] + 3.4)                            # fin
    return ts, P, S, E

def render(R_, out, stills=None):
    r = R_["id"]
    cx = 0.52 if r == "r1" else 0.47
    base = load_bg(R_["photo"], cx) if r == "r1" else load_bg(R_["photo"], cx, 0.5, 0.46, 0.9)
    ts, P, S, E = timeline(R_); T = E[1]
    cards = [build_card(R_, i) for i in range(len(ts))]
    lab, t1, t2 = sprite(f"{r}_label"), sprite(f"{r}_t1"), sprite(f"{r}_t2")
    p1, p2, s1, s2 = (sprite(f"{r}_{k}") for k in ("p1", "p2", "s1", "s2"))
    e1, e2, e3 = sprite("end1"), sprite("end2"), sprite("end3")
    logo = np.asarray(Image.open("/tmp/logo_225.png").convert("RGBA")).astype(np.float32)
    lw = 380; lh = int(logo.shape[0] * lw / logo.shape[1])
    logo = cv2.resize(logo, (lw, lh), interpolation=cv2.INTER_AREA)
    logo[..., 3] /= 255.0
    nuit = np.array(NUIT, np.float32)
    Y0 = 590                                            # haut de la pile
    TITLE_Y = 300

    def card_y(i, t):
        y = Y0
        for j in range(i + 1, len(ts)):
            if t >= ts[j]: y += (cards[j]["h"] + GAP) * ease_out((t - ts[j]) / 0.38)
        return y

    def draw(t):
        fr = frame_bg(base, t, T)
        # phase texte : le fond passe flou et sombre
        k_dark = ease_io((t - (P[0] - 0.25)) / 0.5)
        bl = blur_q(fr, 20)
        if k_dark > 0:
            deep = blur_q(fr, 46)
            deep = (deep.astype(np.float32) * 0.42 + nuit * 0.58)
            fr = (fr.astype(np.float32) * (1 - k_dark) + deep * k_dark).astype(np.uint8)
        out_ = fr
        # verre : nuit 52 % sur flou
        glass = (bl.astype(np.float32) * 0.48 + nuit * 0.52)
        stack_a = 1 - ease_io((t - (P[0] - 0.3)) / 0.45)
        for i, c in enumerate(cards):
            if t < ts[i] or stack_a <= 0: continue
            e = ease_out((t - ts[i]) / 0.32)
            y = card_y(i, t) - 46 * (1 - e)
            a = e * stack_a
            a *= np.clip(1 - (y - 1180) / 240, 0, 1)            # disparaît en bas
            if a <= 0.003: continue
            yy = int(round(y)); h = c["h"]
            Y0c, Y1c = max(yy, 0), min(yy + h, H)
            if Y1c <= Y0c: continue
            m = c["mask"][Y0c - yy:Y1c - yy][..., None] * a
            roi = out_[Y0c:Y1c, CX:CX + CW].astype(np.float32)
            g = glass[Y0c:Y1c, CX:CX + CW]
            roi = roi * (1 - m) + g * m
            rg = c["ring"][Y0c - yy:Y1c - yy][..., None] * a * 0.14
            roi = roi * (1 - rg) + np.array(CRAIE, np.float32) * rg
            L = c["layer"][Y0c - yy:Y1c - yy]
            lm = L[..., 3:4] * a
            roi = roi * (1 - lm) + L[..., :3] * lm
            out_[Y0c:Y1c, CX:CX + CW] = roi.astype(np.uint8)
        # étiquette + titre (présents pendant toute la pile)
        ta = win(t, 0.0, P[0] - 0.05, fi=0.0, fo=0.4)
        ti = ease_out(t / 0.5)
        paste(out_, lab, CX - 8, TITLE_Y - 64, LIME, ta)
        paste(out_, t1, CX - 8 - 0, TITLE_Y + 22 * (1 - ti), CRAIE, ta * ti)
        paste(out_, t2, CX - 8, TITLE_Y + 98 + 22 * (1 - ti), SAUGE, ta * ti)
        # chute
        yP = 760
        a1 = win(t, P[0], P[1], 0.35, 0.3); a2 = win(t, P[0] + 0.9, P[1], 0.35, 0.3)
        paste(out_, p1, CX - 8, yP + 18 * (1 - ease_out((t - P[0]) / 0.45)), CRAIE, a1)
        paste(out_, p2, CX - 8, yP + 112 + 18 * (1 - ease_out((t - P[0] - 0.9) / 0.45)), LIME, a2)
        # partage
        yS = 780
        b1 = win(t, S[0], S[1], 0.35, 0.3); b2 = win(t, S[0] + 0.7, S[1], 0.35, 0.3)
        paste(out_, s1, CX - 8, yS + 18 * (1 - ease_out((t - S[0]) / 0.45)), CRAIE, b1)
        paste(out_, s2, CX - 8, yS + 96 + 18 * (1 - ease_out((t - S[0] - 0.7) / 0.45)), SAUGE, b2)
        # fin
        c1 = win(t, E[0], E[1] + 1, 0.4, 0.01)
        ly = 700
        blend_rgba(out_, logo, (W - lw) / 2, ly + 16 * (1 - ease_out((t - E[0]) / 0.5)), c1)
        def center(s, y, color, a):
            wink = s["x1"] - s["x0"]
            paste(out_, s, (W - wink) / 2 - s["x0"], y, color, a)
        c2 = win(t, E[0] + 0.35, E[1] + 1, 0.4, 0.01)
        center(e1, ly + lh + 70, CRAIE, c2)
        c3 = win(t, E[0] + 0.6, E[1] + 1, 0.4, 0.01)
        center(e2, ly + lh + 160, SAUGE, c3)
        c4 = win(t, E[0] + 0.85, E[1] + 1, 0.4, 0.01)
        center(e3, ly + lh + 240, LIME, c4)
        return out_

    if stills:
        for s in stills:
            Image.fromarray(draw(s)).save(f"still_{r}_{s:05.2f}.png")
        return
    # son : un « pop » par notification + un coup sourd sur la chute et la fin
    sr = 48000; n = int(T * sr) + sr
    au = np.zeros(n, np.float32)
    def pop(t0, f0=1250, f1=760, dur=0.11, g=0.38):
        L = int(dur * sr); tt = np.arange(L) / sr
        f = f1 + (f0 - f1) * np.exp(-tt / 0.025)
        ph = 2 * np.pi * np.cumsum(f) / sr
        env = (1 - np.exp(-tt / 0.002)) * np.exp(-tt / 0.035)
        s = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env * g
        i0 = int(t0 * sr); au[i0:i0 + L] += s[: max(0, min(L, n - i0))]
    def thump(t0, g=0.5):
        L = int(0.6 * sr); tt = np.arange(L) / sr
        f = 48 + 70 * np.exp(-tt / 0.04)
        s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt / 0.18) * (1 - np.exp(-tt / 0.004)) * g
        i0 = int(t0 * sr); au[i0:i0 + L] += s[: max(0, min(L, n - i0))]
    for k, t0 in enumerate(ts): pop(t0, f0=1250 + 18 * k, g=0.34 + 0.012 * k)
    thump(P[0] + 0.02); thump(P[0] + 0.92, 0.4); thump(E[0] + 0.02, 0.45)
    au = np.tanh(au * 1.2) * 0.8
    au = au[: int(T * sr)]
    st = np.stack([au, au], 1)
    with wave.open(f"{r}.wav", "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(sr)
        wv.writeframes((st * 32767).astype("<i2").tobytes())
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", f"{r}.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    N = int(round(T * FPS))
    for f in range(N):
        p.stdin.write(draw(f / FPS).tobytes())
    p.stdin.close(); p.wait()
    print(out, "durée", round(T, 2), "s", N, "images")

if __name__ == "__main__":
    which = R1 if sys.argv[1] == "r1" else R2
    stills = None; out = f"{which['id']}.mp4"
    if "--stills" in sys.argv: stills = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]
    if "--out" in sys.argv: out = sys.argv[sys.argv.index("--out") + 1]
    render(which, out, stills)
