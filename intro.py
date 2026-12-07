# A+4Effort Movie Production - studio intro (ident), v2.
# usage: python intro.py [W H]  ->  A4EFFORT_intro_WxH.mp4 (+ _sheet.jpg, _final.png) next to this script
# Brand (from the "A+4Effort Movie Production - Logo & YouTube Banner" artifact):
#   bg #0F0F0E, bone #EDEAE2, depth #77736B, hatch #55524C, accent amber #E8A33D, typeface Jost.
# v2: 50 fps, motion blur (sub-frame accumulation), eased motion everywhere, construction guides,
#     wipe fill, x->+ plus, match-move transition into the lockup, letters revealed from behind the mark,
#     outro that collapses to the amber + and a point of light.
import os, sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/') + '/'
FONT = D + 'fonts/'
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1920, 1080)
SS = 2                                    # spatial supersampling
FPS, DUR, SR = 50, 9.6, 48000
N = int(round(FPS * DUR))
SHUTTER = 0.5                             # 180-degree shutter
BG = np.array((15, 15, 14), np.float32); BONE = (237, 234, 226); GREY = (119, 115, 107)
HATCH = (85, 82, 76); AMBER = (232, 163, 61)
rng = np.random.default_rng(24)

# ------------------------------------------------------------------ geometry (svg units, from the artifact)
FACE = [(78.4, 48), (132.4, 48), (104.5, 150), (195.5, 150), (160, 20), (214, 20), (249.5, 150), (275.5, 150),
        (275.5, 185), (259.1, 185), (285, 280), (231, 280), (205.1, 185), (94.9, 185), (40.9, 185)]
DEPTH = (-13.0, 15.0)
GHOST_BACK = [(27.9, 200), (81.9, 200), (56, 295), (2, 295)]
GHOST_FRONT = [(40.9, 185), (94.9, 185), (69, 280), (15, 280)]
GHOST_LINES = [((40.9, 185), (27.9, 200)), ((94.9, 185), (81.9, 200)), ((69, 280), (56, 295)), ((15, 280), (2, 295))]
PC = (150.0, 247.0); PARM = 21.0          # plus centre and half-length
VB = (0, 18, 287, 279)

# ------------------------------------------------------------------ layout (artifact's 1600x800 board, px)
MARK_W, MARK_H = 411, 400
SV = MARK_W / VB[2]                       # svg unit -> board px
EFF_SIZE, EFF_TRACK = 195, 0.14
SUB_SIZE, SUB_TRACK = 30, 0.5

def jost(size, wght):
    f = ImageFont.truetype(FONT + 'Jost.ttf', max(1, int(round(size))))
    f.set_variation_by_axes([wght]); return f

def track_width(text, f, track):
    return sum(f.getlength(c) for c in text) + track * f.size * (len(text) - 1)

EFF_W = track_width('EFFORT', jost(EFF_SIZE, 400), EFF_TRACK)
ROW_W = MARK_W + 26 + EFF_W
BLOCK_H = MARK_H + 23 + 2 + 16 + SUB_SIZE + 16 + 1
K = min(W * 0.80 / ROW_W, H * 0.62 / BLOCK_H)
KB = 1.30                                 # mark scale while it is built alone, relative to the lockup

# ------------------------------------------------------------------ easing
def cl(x): return min(1.0, max(0.0, x))
def eio3(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout3(x): x = cl(x); return 1 - (1 - x) ** 3
def eoutx(x): x = cl(x); return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
def eiox(x):
    x = cl(x)
    if x in (0.0, 1.0): return x
    return 2 ** (20 * x - 10) / 2 if x < .5 else (2 - 2 ** (-20 * x + 10)) / 2
def eback(x, s=1.4): x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def seg(t, a, b): return cl((t - a) / (b - a))

# ------------------------------------------------------------------ timeline (s)
T_GUIDE0, T_SK0, T_SK1 = 0.35, 0.45, 1.95       # construction guides + outline sketch
T_GFADE = (1.75, 2.45)
T_DEP = (1.85, 2.75)                             # extrusion
T_GHOST = (2.05, 2.70)
T_FILL = (2.55, 3.15)                            # bone fill wipe
T_PLUS = (3.15, 3.65)                            # x -> +
T_MOVE = (3.75, 4.75)                            # match-move into the lockup
T_RULE = (4.35, 5.15); T_RULE2 = (4.55, 5.35)
T_SUB = (4.75, 5.75)
T_OUT_TXT = (7.30, 7.95)                         # word slides back behind the mark
T_OUT_FILL = (7.85, 8.25)                        # then the build runs in reverse:
T_OUT_DEP = (8.00, 8.40)                         #   fill wipes off, depth retracts,
T_OUT_LINE = (8.10, 8.55)                        #   outline and ghost un-draw
T_OUT_MARK = (8.00, 8.60)                        # the + travels to frame centre
T_PLUS_END = (8.70, 9.10)                        # + -> x -> point
T_DOT_END = (9.05, 9.30)
MOTION = [(1.85, 2.8, 5), (3.1, 3.7, 6), (3.7, 5.1, 8), (7.25, 8.0, 6), (8.0, 8.7, 14), (8.7, 9.35, 6)]   # (from, to, sub-frames)   # windows that get motion blur

# ------------------------------------------------------------------ caches
_xx = np.arange(W * SS, dtype=np.float32)[None, :]
_yy = np.arange(H * SS, dtype=np.float32)[:, None]
ANG = math.radians(-35)
CA, SA = math.cos(ANG), math.sin(ANG)
U = _xx * CA + _yy * SA                   # coordinate across the hatch lines (screen space)

def mark_pose(t):
    """lockup scale/origin (board px -> screen px) and the mark's current scale/origin"""
    push = 1.0 + 0.03 * eio3(seg(t, 0.4, 9.0))
    k = K * push
    ox = W / 2 - ROW_W * k / 2; oy = H / 2 - BLOCK_H * k / 2
    kb = k * KB
    bx0 = W / 2 - MARK_W * kb / 2; by0 = H / 2 - MARK_H * kb / 2
    m = eiox(seg(t, *T_MOVE))
    km = kb + (k - kb) * m
    mx0 = bx0 + (ox - bx0) * m; my0 = by0 + (oy - by0) * m
    return k, ox, oy, km, mx0, my0

def make_P(km, mx0, my0, post=None):
    def P(p, off=(0, 0), d=1.0):
        x = mx0 + (p[0] + off[0] * d - VB[0]) * SV * km
        y = my0 + (p[1] + off[1] * d - VB[1]) * SV * km
        if post: x, y = post(x, y)
        return (x * SS, y * SS)
    return P

def perimeter_partial(pts, frac, closed=True):
    P_ = pts + [pts[0]] if closed else pts
    seglen = [math.dist(P_[i], P_[i + 1]) for i in range(len(P_) - 1)]
    L = sum(seglen) * frac; out = [P_[0]]
    for i, s in enumerate(seglen):
        if L >= s: out.append(P_[i + 1]); L -= s
        else:
            a, b = P_[i], P_[i + 1]
            out.append((a[0] + (b[0] - a[0]) * L / s, a[1] + (b[1] - a[1]) * L / s)); break
    return out

def blend(arr, mask, color):
    c = np.array(color, np.float32)
    arr += (c - arr) * mask[..., None]

def poly_mask(polys, size):
    m = Image.new('L', size, 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon(p, fill=255)
    return np.asarray(m).astype(np.float32) / 255

def draw_lines(arr, lines, color, width, alpha=1.0):
    if alpha <= 0.002: return
    m = Image.new('L', (arr.shape[1], arr.shape[0]), 0); d = ImageDraw.Draw(m)
    for pts in lines:
        if len(pts) > 1: d.line(pts, fill=255, width=max(1, int(round(width))), joint='curve')
    blend(arr, np.asarray(m).astype(np.float32) / 255 * alpha, color)

# ------------------------------------------------------------------ one (sub)frame
def render(t):
    Ws, Hs = W * SS, H * SS
    k, ox, oy, km, mx0, my0 = mark_pose(t)
    lw = 2.2 * SV * km * 0.55 * SS                      # hairline weight

    # outro: the mark shrinks slightly towards the + and fades; the + travels to frame centre
    o = eiox(seg(t, *T_OUT_MARK))
    pcx = mx0 + (PC[0] - VB[0]) * SV * km; pcy = my0 + (PC[1] - VB[1]) * SV * km
    sc = 1 - 0.12 * o
    post = (lambda x, y: (pcx + (x - pcx) * sc, pcy + (y - pcy) * sc)) if o > 0 else None
    P = make_P(km, mx0, my0, post)

    layer = np.empty((Hs, Ws, 3), np.float32); layer[:] = BG      # everything except the +

    # 1. construction guides: every face edge extended, staggered, then fading
    if T_GUIDE0 <= t < T_GFADE[1]:
        ga = (1 - eio3(seg(t, *T_GFADE))) * 0.30
        lines = []
        for i in range(len(FACE)):
            a, b = FACE[i], FACE[(i + 1) % len(FACE)]
            g = eoutx(seg(t, T_GUIDE0 + i * 0.045, T_GUIDE0 + i * 0.045 + 0.9))
            if g <= 0: continue
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); dx /= L; dy /= L
            ext = (L / 2 + 70) * g
            lines.append([P((mx - dx * ext, my - dy * ext)), P((mx + dx * ext, my + dy * ext))])
        draw_lines(layer, lines, BONE, max(1, SS * 0.9), ga)

    us_face = [P(p)[0] * CA + P(p)[1] * SA for p in FACE]

    # 2. extrusion with hatching that sweeps in
    dd = eback(seg(t, *T_DEP), 1.1) * (1 - eio3(seg(t, *T_OUT_DEP)))
    if dd > 0.001:
        polys = [[P(p, DEPTH, dd) for p in FACE]]
        for i in range(len(FACE)):
            a, b = FACE[i], FACE[(i + 1) % len(FACE)]
            polys.append([P(a), P(b), P(b, DEPTH, dd), P(a, DEPTH, dd)])
        m = poly_mask(polys, (Ws, Hs)) * min(1.0, seg(t, T_DEP[0], T_DEP[0] + 0.25))
        sp = 5 * SV * km * SS
        ph = (U - (pcx * CA + pcy * SA) * SS) / sp                                 # hatch phase locked to the mark
        hl = np.clip((0.5 - np.abs((ph % 1.0) - 0.5)) / 0.065 - 0.5, 0, 1)        # soft-edged lines
        u_lo, u_hi = min(us_face) - 40 * SS, max(us_face) + 40 * SS
        sw = u_lo + (u_hi - u_lo) * eio3(seg(t, T_DEP[0] + 0.15, T_DEP[1] + 0.2))
        hl = hl * np.clip((sw - U) / (30 * SS), 0, 1)
        blend(layer, m, GREY)
        blend(layer, m * hl * 0.85, HATCH)

    # 3. ghost leg, drawn as a line
    if t >= T_GHOST[0]:
        g = eio3(seg(t, *T_GHOST)) * (1 - eio3(seg(t, *T_OUT_LINE)))
        draw_lines(layer, [[P(p) for p in perimeter_partial(GHOST_BACK, g)]] + [[P(a), P(b)] for a, b in GHOST_LINES if g > 0.6],
                   BONE, lw, 0.45)
        draw_lines(layer, [[P(p) for p in perimeter_partial(GHOST_FRONT, g)]], BONE, lw, 1.0)

    # 4. face: outline sketch, then a wipe fill along the hatch angle
    sk = eio3(seg(t, T_SK0, T_SK1)) * (1 - eio3(seg(t, *T_OUT_LINE)))
    fill = eio3(seg(t, *T_FILL)) * (1 - eio3(seg(t, *T_OUT_FILL)))
    if dd > 0.001 and fill < 1:
        # the face stays an open wireframe in front of the depth until the fill wipes in
        blend(layer, poly_mask([[P(p) for p in FACE]], (Ws, Hs)), tuple(BG))
    if sk > 0:
        draw_lines(layer, [[P(p) for p in perimeter_partial(FACE, sk)]], BONE, lw * 1.15, 1.0)
    if fill > 0:
            fm = poly_mask([[P(p) for p in FACE]], (Ws, Hs))
            thr = min(us_face) - 60 * SS + (max(us_face) - min(us_face) + 120 * SS) * fill
            fm = fm * np.clip((thr - U) / (55 * SS), 0, 1)
            blend(layer, fm, BONE)

    # 5. wordmark - revealed from behind the mark as it moves into place
    if t >= T_MOVE[0] + 0.2:
        txt = Image.new('L', (Ws, Hs), 0); dtx = ImageDraw.Draw(txt)
        f = jost(EFF_SIZE * k * SS, 400)
        x0 = (ox + (MARK_W + 26) * k) * SS; base = (oy + (MARK_H - 22 - 6) * k) * SS
        travel = (EFF_W + 80) * k * SS
        shift = -(1 - eoutx(seg(t, T_MOVE[0] + 0.25, T_MOVE[0] + 1.35))) * travel - eiox(seg(t, *T_OUT_TXT)) * travel
        x = x0 + shift
        for ch in 'EFFORT':
            dtx.text((x, base), ch, font=f, fill=255, anchor='ls')
            x += f.getlength(ch) + EFF_TRACK * f.size
        tm = np.asarray(txt).astype(np.float32) / 255
        edge = P((276, 160))[0] + 6 * SS                  # letters live "behind" the mark's right edge
        tm[:, :max(0, min(Ws, int(edge)))] = 0
        blend(layer, tm, BONE)
    # rules
    if t >= T_RULE[0]:
        out_r = eiox(seg(t, T_OUT_TXT[0] + 0.05, T_OUT_TXT[1] + 0.05))
        xa = (ox + 331 * k) * SS; xb = (ox + ROW_W * k) * SS
        m = Image.new('L', (Ws, Hs), 0); dm = ImageDraw.Draw(m)
        p1 = eoutx(seg(t, *T_RULE)) * (1 - out_r)
        y1 = (oy + (MARK_H + 23) * k) * SS
        if p1 > 0: dm.rectangle([xa, y1, xa + (xb - xa) * p1, y1 + max(SS, 2 * k * SS)], fill=255)
        blend(layer, np.asarray(m).astype(np.float32) / 255, BONE)
        m2 = Image.new('L', (Ws, Hs), 0); dm2 = ImageDraw.Draw(m2)
        p2 = eoutx(seg(t, *T_RULE2)) * (1 - out_r)
        xa2 = (ox + (331 + 106) * k) * SS; y2 = (oy + (MARK_H + 23 + 2 + 16 + SUB_SIZE + 16) * k) * SS
        if p2 > 0: dm2.rectangle([xa2, y2, xa2 + (xb - xa2) * p2, y2 + max(SS, 1 * k * SS)], fill=255)
        blend(layer, np.asarray(m2).astype(np.float32) / 255 * 0.4, BONE)
    # MOVIE ... PRODUCTION: tracking settles while fading in; fades out with the retract
    if t >= T_SUB[0]:
        a = eout3(seg(t, *T_SUB)) * (1 - eio3(seg(t, T_OUT_TXT[0], T_OUT_TXT[0] + 0.35)))
        if a > 0.003:
            tr = SUB_TRACK + 0.9 * (1 - eoutx(seg(t, T_SUB[0], T_SUB[1] + 0.4)))
            f = jost(SUB_SIZE * k * SS, 500)
            sub = Image.new('L', (Ws, Hs), 0); ds = ImageDraw.Draw(sub)
            y = (oy + (MARK_H + 23 + 2 + 16 + SUB_SIZE * 0.86) * k) * SS
            xL = (ox + (331 + 106) * k) * SS; xR = (ox + ROW_W * k) * SS
            x = xL
            for ch in 'MOVIE': ds.text((x, y), ch, font=f, fill=255, anchor='ls'); x += f.getlength(ch) + tr * f.size
            x = xR - track_width('PRODUCTION', f, tr)
            for ch in 'PRODUCTION': ds.text((x, y), ch, font=f, fill=255, anchor='ls'); x += f.getlength(ch) + tr * f.size
            blend(layer, np.asarray(sub).astype(np.float32) / 255 * a, BONE)

    arr = layer

    # 6. the amber +: grows from a point while turning from x to +; at the end it travels to centre,
    #    turns back to x and shrinks into a point of light
    if t >= T_PLUS[0]:
        g = eoutx(seg(t, *T_PLUS))
        rot = math.radians(45) * (1 - eback(seg(t, T_PLUS[0], T_PLUS[1] + 0.15), 1.6))
        ttr = eiox(seg(t, *T_OUT_MARK))
        cx = pcx + (W / 2 - pcx) * ttr; cy = pcy + (H / 2 - pcy) * ttr
        s_out = 1 + 0.5 * ttr
        e = eio3(seg(t, *T_PLUS_END))
        rot += math.radians(45) * e
        s = g * s_out * (1 - e)
        arm = PARM * SV * km * s
        wid = 6 * SV * km * 0.6 * SS * max(0.35, s_out * (1 - 0.6 * e))
        if arm > 0.2:
            lines = []
            for base_ang in (0, math.pi / 2):
                aa = base_ang + rot
                dx, dy = math.cos(aa) * arm, math.sin(aa) * arm
                lines.append([((cx - dx) * SS, (cy - dy) * SS), ((cx + dx) * SS, (cy + dy) * SS)])
            draw_lines(arr, lines, AMBER, wid, 1.0)
        if t >= T_PLUS_END[0] + 0.25:                    # point of light
            dot = math.sin(math.pi * seg(t, T_PLUS_END[0] + 0.25, T_DOT_END[1]))
            if dot > 0:
                r = (5 + 22 * dot) * SS * k / K
                x0, y0 = int(cx * SS), int(cy * SS); R = int(r * 3)
                ya, yb, xa, xb = max(0, y0 - R), min(Hs, y0 + R), max(0, x0 - R), min(Ws, x0 + R)
                ys, xs = np.mgrid[ya:yb, xa:xb]
                gl = np.clip(np.exp(-((xs - x0) ** 2 + (ys - y0) ** 2) / (2 * (r * 0.5) ** 2)) * dot, 0, 1)
                sub = arr[ya:yb, xa:xb]
                sub += (np.array(AMBER, np.float32) * 1.1 - sub) * gl[..., None]
    return arr

def frame_at(n):
    t = n / FPS
    subs = max([c for a, b, c in MOTION if a <= t < b] or [1])
    acc = None
    for i in range(subs):
        ts = t + (i / subs - 0.5 + 0.5 / subs) * SHUTTER / FPS if subs > 1 else t
        a = render(ts)
        acc = a if acc is None else acc + a
    acc /= subs
    return Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)

# ------------------------------------------------------------------ film finish: smooth weave, steady grain
yy, xx = np.mgrid[0:H, 0:W]
_r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
VIG = (1 - 0.28 * np.clip(_r - 0.30, 0, None) ** 1.5).astype(np.float32)
del yy, xx, _r
def smooth_noise(n, sigma):
    from scipy.ndimage import gaussian_filter1d
    x = gaussian_filter1d(rng.normal(0, 1, n + 200), sigma)[100:100 + n]
    return x / (np.std(x) + 1e-9)
WEAVE_X = smooth_noise(N, 6) * 0.35; WEAVE_Y = smooth_noise(N, 6) * 0.35

def finish(img, n):
    t = n / FPS
    if 0.3 <= t < 9.4:
        img = img.transform((W, H), Image.AFFINE, (1, 0, WEAVE_X[n], 0, 1, WEAVE_Y[n]), Image.BICUBIC,
                            fillcolor=tuple(int(v) for v in BG))
    a = np.asarray(img).astype(np.float32) * VIG[..., None]
    g = np.random.default_rng(1000 + n // 2).normal(0, 1, (H // 2, W // 2)).astype(np.float32)   # grain at 25 fps
    g = np.asarray(Image.fromarray((g * 38 + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) - 128
    lum = a.mean(2, keepdims=True)
    a += g[..., None] * (0.055 + 0.05 * np.clip(1 - lum / 60, 0, 1))
    return np.clip(a, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ sound design (follows the picture)
def audio():
    from scipy.signal import butter, sosfilt, fftconvolve
    n = int(SR * DUR); t = np.arange(n) / SR; out = np.zeros(n)
    noise = rng.normal(0, 1, n)
    bp = lambda lo, hi: sosfilt(butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), noise)
    hp = lambda f: sosfilt(butter(2, f, 'highpass', fs=SR, output='sos'), noise)
    def env(a, b, c, d): return np.clip(np.minimum((t - a) / max(b - a, 1e-3), (d - t) / max(d - c, 1e-3)), 0, 1)
    def at(a0): m = t >= a0; return m, t[m] - a0
    out += bp(200, 3000) * env(0.25, 0.9, 9.0, 9.4) * 0.010                          # room tone
    mod = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 6.1 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.7 * t))
    out += bp(2500, 7500) * mod * env(T_SK0, T_SK0 + 0.15, T_SK1 - 0.15, T_SK1) * 0.085   # pen
    drone = np.sin(2 * np.pi * 41.2 * t) + 0.55 * np.sin(2 * np.pi * 61.7 * t + 0.3) + 0.3 * np.sin(2 * np.pi * 82.4 * t + 1.1)
    out += drone * env(0.4, 2.9, 3.0, 3.25) ** 1.8 * 0.18
    out += bp(350, 1600) * env(T_DEP[0], T_DEP[1] - 0.1, T_DEP[1], T_DEP[1] + 0.2) ** 2 * 0.08   # extrusion air
    out += bp(1500, 6000) * env(T_FILL[0], T_FILL[1] - 0.15, T_FILL[1] - 0.1, T_FILL[1] + 0.1) ** 2 * 0.05   # fill swish
    m, tt = at(T_FILL[1] - 0.12)                                                      # weight lands
    out[m] += np.sin(2 * np.pi * (60 * tt - 13 * tt ** 2)) * np.exp(-tt * 3.4) * 0.55
    m, tt = at(T_PLUS[0] + 0.05)                                                      # amber + : tick + bell
    out[m] += hp(3000)[m] * np.exp(-tt * 120) * 0.22
    for f0, g, dk in ((1046.5, 1.0, 1.6), (1567.98, 0.25, 2.0), (2093, 0.35, 2.6), (3136, 0.1, 4.0)):
        out[m] += g * 0.08 * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * dk)
    out += bp(250, 2500) * env(T_MOVE[0] - 0.1, T_MOVE[0] + 0.5, T_MOVE[0] + 0.55, T_MOVE[1]) ** 2.2 * 0.09   # move whoosh
    for i in range(6):                                                                # letters slide out
        m, tt = at(T_MOVE[0] + 0.40 + i * 0.055)
        out[m] += bp(1500, 5000)[m] * np.exp(-tt * 110) * 0.07
    m, tt = at(T_MOVE[0] + 0.35)                                                      # chord bed
    bed = env(T_MOVE[0] + 0.35, 5.6, 7.6, 8.3)[m]
    for f0, g in ((110, 1.0), (164.81, 0.55), (220, 0.5), (246.94, 0.28), (329.63, 0.22)):
        out[m] += g * 0.05 * np.sin(2 * np.pi * f0 * tt + g) * bed * (1 + 0.05 * np.sin(2 * np.pi * 0.5 * tt))
    out += bp(300, 2200) * env(T_OUT_TXT[0], T_OUT_TXT[1], T_OUT_TXT[1], T_OUT_MARK[1]) ** 2 * 0.06   # outro whoosh
    m, tt = at(T_PLUS_END[0])                                                         # + rings once more
    for f0, g, dk in ((1046.5, 1.0, 2.0), (2093, 0.3, 3.2)):
        out[m] += g * 0.06 * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * dk)
    m, tt = at(T_DOT_END[1] - 0.05)                                                   # light goes out
    out[m] += hp(4000)[m] * np.exp(-tt * 200) * 0.06
    ir_t = np.arange(int(SR * 2.4)) / SR
    irL = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 2.4); irR = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 2.4)
    irL[:int(0.012 * SR)] = 0; irR[:int(0.017 * SR)] = 0
    L = out + fftconvolve(out, irL)[:n] * 0.030; R = out + fftconvolve(out, irR)[:n] * 0.030
    st = np.stack([L, R], 1) * np.clip((DUR - 0.02 - t) / 0.3, 0, 1)[:, None]
    st /= np.max(np.abs(st)) * 1.1
    with wave.open(D + 'intro_audio.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

def render_frame(n):
    return finish(frame_at(n), n)

if __name__ == '__main__':
    audio()
    out = D + f'A4EFFORT_intro_{W}x{H}.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', D + 'intro_audio.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p',
                          '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest',
                          '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    KEYS = [1.0, 1.8, 2.4, 2.9, 3.4, 4.1, 4.35, 4.6, 5.3, 7.0, 7.7, 8.1, 8.4, 8.85, 9.15]
    keys = {}
    from multiprocessing import Pool
    pool = Pool(int(os.environ.get('INTRO_WORKERS', '10')))
    for n, f in enumerate(pool.imap(render_frame, range(N), chunksize=2)):
        p.stdin.write(f.tobytes())
        for kt in KEYS:
            if n == int(round(kt * FPS)): keys[kt] = f
        if n % 50 == 0: print('frame', n, '/', N, flush=True)
    p.stdin.close(); p.wait()
    tw = 480; th = int(tw * H / W); cols = 5
    sh = Image.new('RGB', (tw * cols, th * ((len(keys) + cols - 1) // cols)), (40, 40, 40))
    for i, kt in enumerate(sorted(keys)):
        sh.paste(Image.fromarray(keys[kt]).resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    sh.save(D + f'A4EFFORT_intro_{W}x{H}_sheet.jpg', quality=90)
    Image.fromarray(keys[7.0]).save(D + f'A4EFFORT_intro_{W}x{H}_final.png')
    print('wrote', out)
