# A+4Effort Movie Production - studio intro (ident).
# usage: intro.py [W H]  ->  D:/agro-work/studio-intro/A4EFFORT_intro_WxH.mp4 (+ _sheet.jpg)
# Brand from the "A+4Effort Movie Production - Logo & YouTube Banner" artifact:
#   bg #0F0F0E, bone #EDEAE2, depth grey #77736B, hatch #55524C, accent amber #E8A33D, type Jost.
import sys, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import os
D = os.path.dirname(os.path.abspath(__file__)).replace(chr(92), '/') + '/'
FONT = D + 'fonts/'
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1920, 1080)
SS = 2                                   # supersampling for anti-aliased vector shapes
FPS, DUR, SR = 25, 9.0, 48000
N = int(FPS * DUR)
BG = (15, 15, 14); BONE = (237, 234, 226); GREY = (119, 115, 107); HATCH = (85, 82, 76); AMBER = (232, 163, 61)
rng = np.random.default_rng(24)

# ---------------------------------------------------------------- mark geometry (svg units)
FACE = [(78.4, 48), (132.4, 48), (104.5, 150), (195.5, 150), (160, 20), (214, 20), (249.5, 150), (275.5, 150),
        (275.5, 185), (259.1, 185), (285, 280), (231, 280), (205.1, 185), (94.9, 185), (40.9, 185)]
DEPTH = (-13.0, 15.0)                    # face -> back offset
GHOST_BACK = [(27.9, 200), (81.9, 200), (56, 295), (2, 295)]
GHOST_FRONT = [(40.9, 185), (94.9, 185), (69, 280), (15, 280)]
GHOST_LINES = [((40.9, 185), (27.9, 200)), ((94.9, 185), (81.9, 200)), ((69, 280), (56, 295)), ((15, 280), (2, 295))]
PLUS = [((129, 247), (171, 247)), ((150, 226), (150, 268))]
VB = (0, 18, 287, 279)                   # svg viewBox

# ---------------------------------------------------------------- layout (artifact's 1600x800 board, px)
MARK_W, MARK_H = 411, 400
SCALE_SVG = MARK_W / VB[2]
EFF_SIZE, EFF_TRACK = 195, 0.14
SUB_SIZE, SUB_TRACK = 30, 0.5

def jost(size, wght):
    f = ImageFont.truetype(FONT + 'Jost.ttf', max(1, int(round(size))))
    f.set_variation_by_axes([wght]); return f

def track_width(text, f, track):
    return sum(f.getlength(c) for c in text) + track * f.size * (len(text) - 1)

f_probe = jost(EFF_SIZE, 400)
EFF_W = track_width('EFFORT', f_probe, EFF_TRACK)
ROW_W = MARK_W + 26 + EFF_W
BLOCK_H = MARK_H + 23 + 2 + 16 + SUB_SIZE + 16 + 1
# fit the lockup to the frame (the board is 1600 wide; keep the same margins, 16:9 or vertical)
K = min(W * 0.80 / ROW_W, H * 0.62 / BLOCK_H)

def frame_layout(push):
    """returns a mapping function board-px -> output-px for a given push-in factor"""
    k = K * push
    ox = W / 2 - ROW_W * k / 2
    oy = H / 2 - BLOCK_H * k / 2
    return k, ox, oy

# ---------------------------------------------------------------- helpers
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def mix(c, a, bg=BG): return tuple(int(round(bg[i] + (c[i] - bg[i]) * a)) for i in range(3))

def perimeter_partial(pts, frac):
    """polyline following a closed polygon up to `frac` of its perimeter"""
    P = pts + [pts[0]]
    seg = [math.dist(P[i], P[i + 1]) for i in range(len(P) - 1)]
    L = sum(seg) * frac; out = [P[0]]
    for i, s in enumerate(seg):
        if L >= s: out.append(P[i + 1]); L -= s
        else:
            a, b = P[i], P[i + 1]; out.append((a[0] + (b[0] - a[0]) * L / s, a[1] + (b[1] - a[1]) * L / s)); break
    return out

# hatch texture (supersampled, full frame) - lines at -35deg like the artifact's pattern
def make_hatch(Ws, Hs, spacing):
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    ang = math.radians(-35)
    u = xx * math.cos(ang) + yy * math.sin(ang)
    d = np.abs((u % spacing) - spacing / 2)
    return (d < spacing * 0.13).astype(np.float32)
HATCH_TEX = None

# ---------------------------------------------------------------- one frame
def draw_frame(t):
    global HATCH_TEX
    Ws, Hs = W * SS, H * SS
    push = 1.0 + 0.035 * ease((t - 0.5) / 8.0)
    k, ox, oy = frame_layout(push)
    ks = k * SS
    # mark origin: svg units -> px.  Before the wordmark lands the mark is built alone, centred and larger;
    # when EFFORT arrives there is a hard cut to the lockup position.
    if 0 <= t < 4.10:
        kb = k * 1.30
        mx0 = (W / 2 - MARK_W * kb / 2) * SS; my0 = (H / 2 - MARK_H * kb / 2) * SS; ks = kb * SS
    else:
        mx0, my0 = ox * SS, oy * SS
    def P(p, off=(0, 0), d=1.0):
        return ((mx0 + (p[0] + off[0] * d - VB[0]) * SCALE_SVG * ks), (my0 + (p[1] + off[1] * d - VB[1]) * SCALE_SVG * ks))
    img = Image.new('RGB', (Ws, Hs), BG); dr = ImageDraw.Draw(img)
    line_w = max(1, int(round(2.2 * SCALE_SVG * ks * 0.55)))

    # timings
    T_SKETCH0, T_SKETCH1 = 0.55, 2.25     # pen outline of the face
    T_DEPTH0, T_DEPTH1 = 2.05, 2.75       # extrusion grows
    T_SOLID = 2.85                        # face snaps solid
    T_PLUS = 3.30                         # amber plus
    T_EFF = 4.10                          # EFFORT letters, one per 60 ms
    T_RULE = 4.65                         # rules draw
    T_SUB = 5.05                          # MOVIE PRODUCTION
    T_CUT = 7.85                          # hard cut: only the plus remains
    T_END = 8.45

    if t < T_SKETCH0 or t >= T_END:
        return img.resize((W, H), Image.LANCZOS)
    if t >= T_CUT:
        # the amber "+" alone in the dark, then gone
        for a, b in PLUS:
            dr.line([P(a), P(b)], fill=AMBER, width=max(2, int(round(6 * SCALE_SVG * ks * 0.6))))
        return img.resize((W, H), Image.LANCZOS)

    # ---- extrusion (depth) with hatch
    dd = eout((t - T_DEPTH0) / (T_DEPTH1 - T_DEPTH0))
    if dd > 0:
        mask = Image.new('L', (Ws, Hs), 0); dm = ImageDraw.Draw(mask)
        n = len(FACE)
        dm.polygon([P(p, DEPTH, dd) for p in FACE], fill=255)
        for i in range(n):
            a, b = FACE[i], FACE[(i + 1) % n]
            dm.polygon([P(a), P(b), P(b, DEPTH, dd), P(a, DEPTH, dd)], fill=255)
        m = np.asarray(mask).astype(np.float32) / 255 * min(1.0, dd * 1.4)
        key = round(ks, 2)
        if HATCH_TEX is None or HATCH_TEX[0] != key: HATCH_TEX = (key, make_hatch(Ws, Hs, 5 * SCALE_SVG * ks))
        hx = HATCH_TEX[1]
        arr = np.asarray(img).astype(np.float32)
        base = np.array(GREY, np.float32); hat = np.array(HATCH, np.float32)
        col = base[None, None] * (1 - hx[..., None]) + hat[None, None] * hx[..., None]
        arr = arr * (1 - m[..., None]) + col * m[..., None]
        img = Image.fromarray(arr.astype(np.uint8)); dr = ImageDraw.Draw(img)

    # ---- ghost leg (wireframe), appears with the depth
    ga = ease((t - T_DEPTH0 - 0.2) / 0.5)
    if ga > 0:
        dr.line([P(p) for p in GHOST_BACK + GHOST_BACK[:1]], fill=mix(BONE, 0.45 * ga), width=line_w, joint='curve')
        for a, b in GHOST_LINES: dr.line([P(a), P(b)], fill=mix(BONE, 0.45 * ga), width=line_w)
        dr.line([P(p) for p in GHOST_FRONT + GHOST_FRONT[:1]], fill=mix(BONE, ga), width=line_w, joint='curve')

    # ---- face: pen sketch -> solid
    if t < T_SOLID:
        fr = ease((t - T_SKETCH0) / (T_SKETCH1 - T_SKETCH0))
        pts = perimeter_partial(FACE, fr)
        if len(pts) > 1: dr.line([P(p) for p in pts], fill=BONE, width=line_w, joint='curve')
        # the pen tip: a small bright dot
        if 0 < fr < 1:
            x, y = P(pts[-1]); r = line_w * 1.6
            dr.ellipse([x - r, y - r, x + r, y + r], fill=BONE)
    else:
        dr.polygon([P(p) for p in FACE], fill=BONE)

    # ---- amber plus (snaps in, tiny overshoot)
    if t >= T_PLUS:
        s = 1 + 0.25 * math.exp(-(t - T_PLUS) * 14) * math.cos((t - T_PLUS) * 40)
        c = (150, 247)
        for a, b in PLUS:
            a2 = (c[0] + (a[0] - c[0]) * s, c[1] + (a[1] - c[1]) * s); b2 = (c[0] + (b[0] - c[0]) * s, c[1] + (b[1] - c[1]) * s)
            dr.line([P(a2), P(b2)], fill=AMBER, width=max(2, int(round(6 * SCALE_SVG * ks * 0.6))))

    # ---- wordmark
    ks = k * SS
    def bx(x): return (ox + x * k) * SS
    def by(y): return (oy + y * k) * SS
    if t >= T_EFF:
        f = jost(EFF_SIZE * ks, 400)
        n_on = min(6, int((t - T_EFF) / 0.06) + 1)
        x = bx(MARK_W + 26); base_y = by(MARK_H - 22 - 6)
        for i, ch in enumerate('EFFORT'):
            if i < n_on: dr.text((x, base_y), ch, font=f, fill=BONE, anchor='ls')
            x += f.getlength(ch) + EFF_TRACK * f.size
    if t >= T_RULE:
        p = eout((t - T_RULE) / 0.55)
        x0 = bx(331); x1 = bx(ROW_W); y = by(MARK_H + 23)
        dr.rectangle([x0, y, x0 + (x1 - x0) * p, y + max(1, 2 * ks)], fill=BONE)
        p2 = eout((t - T_RULE - 0.25) / 0.55)
        x0b = bx(331 + 106); y2 = by(MARK_H + 23 + 2 + 16 + SUB_SIZE + 16)
        dr.rectangle([x0b, y2, x0b + (x1 - x0b) * p2, y2 + max(1, 1 * ks)], fill=mix(BONE, 0.4))
    if t >= T_SUB:
        a = ease((t - T_SUB) / 0.6)
        tr = SUB_TRACK + 0.25 * (1 - eout((t - T_SUB) / 1.2))          # tracking settles to 0.5em
        f = jost(SUB_SIZE * ks, 500)
        y = by(MARK_H + 23 + 2 + 16 + SUB_SIZE * 0.86)
        x = bx(331 + 106)
        for ch in 'MOVIE':
            dr.text((x, y), ch, font=f, fill=mix(BONE, a), anchor='ls'); x += f.getlength(ch) + tr * f.size
        wP = track_width('PRODUCTION', f, tr)
        x = bx(ROW_W) - wP
        for ch in 'PRODUCTION':
            dr.text((x, y), ch, font=f, fill=mix(BONE, a), anchor='ls'); x += f.getlength(ch) + tr * f.size
    return img.resize((W, H), Image.LANCZOS)

# ---------------------------------------------------------------- film treatment
yy, xx = np.mgrid[0:H, 0:W]
_r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
VIG = (1 - 0.30 * np.clip(_r - 0.30, 0, None) ** 1.5).astype(np.float32)
del yy, xx, _r

def treat(img, t):
    if 0.55 <= t < 8.45:      # gate weave
        dx, dy = rng.normal(0, 0.45), rng.normal(0, 0.45)
        img = img.transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), Image.BILINEAR, fillcolor=BG)
    a = np.asarray(img).astype(np.float32)
    a *= 1 + rng.normal(0, 0.010)                          # exposure flicker
    a *= VIG[..., None]
    g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = np.asarray(Image.fromarray((g * 38 + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32) - 128
    lum = a.mean(2, keepdims=True)
    a += g[..., None] * (0.07 + 0.06 * (lum < 50))
    return np.clip(a, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- sound design
def audio():
    from scipy.signal import butter, sosfilt, fftconvolve
    n = int(SR * DUR); t = np.arange(n) / SR; out = np.zeros(n)
    noise = rng.normal(0, 1, n)
    def env(a, b, c, d):
        return np.clip(np.minimum((t - a) / max(b - a, 1e-3), (d - t) / max(d - c, 1e-3)), 0, 1)
    def at(a0):
        m = t >= a0; return m, t[m] - a0
    # room tone / projector air
    air = sosfilt(butter(2, [200, 3000], 'bandpass', fs=SR, output='sos'), noise)
    out += air * env(0.3, 0.9, 7.8, 7.86) * 0.012
    # pen scratch while the outline is drawn (gritty, modulated band noise)
    scr = sosfilt(butter(2, [2500, 7000], 'bandpass', fs=SR, output='sos'), noise)
    mod = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7.3 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 2.1 * t))
    out += scr * mod * env(0.55, 0.65, 2.15, 2.3) * 0.11
    # low drone that swells under the build
    drone = np.sin(2 * np.pi * 41.2 * t) + 0.55 * np.sin(2 * np.pi * 61.7 * t + 0.3) + 0.3 * np.sin(2 * np.pi * 82.4 * t + 1.1)
    out += drone * env(0.5, 2.8, 2.84, 2.9) ** 1.8 * 0.20
    # extrusion: a rising filtered whoosh into the solid snap
    wh = sosfilt(butter(2, [400, 1800], 'bandpass', fs=SR, output='sos'), noise)
    out += wh * env(2.0, 2.8, 2.82, 2.86) ** 2 * 0.10
    # solid snap at 2.85: sub thump + body
    m, tt = at(2.85)
    out[m] += np.sin(2 * np.pi * (62 * tt - 14 * tt ** 2)) * np.exp(-tt * 3.2) * 0.65
    out[m] += sosfilt(butter(2, 1500, 'highpass', fs=SR, output='sos'), noise)[m] * np.exp(-tt * 70) * 0.18
    # amber plus at 3.30: metallic tick + bell
    m, tt = at(3.30)
    out[m] += sosfilt(butter(2, 3000, 'highpass', fs=SR, output='sos'), noise)[m] * np.exp(-tt * 120) * 0.25
    for f0, g, dk in ((1046.5, 1.0, 1.6), (2093, 0.35, 2.6), (3136, 0.12, 4.0), (1567.98, 0.25, 2.0)):
        out[m] += g * 0.085 * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * dk)
    # EFFORT letters: six soft typewriter ticks
    for i in range(6):
        m, tt = at(4.10 + i * 0.06)
        out[m] += sosfilt(butter(2, [1200, 4500], 'bandpass', fs=SR, output='sos'), noise)[m] * np.exp(-tt * 140) * 0.12
    # chord bed (A minor add9, warm) under the lockup
    m, tt = at(4.1)
    bed_env = env(4.1, 5.2, 7.6, 7.86)[m]
    for f0, g in ((110, 1.0), (164.81, 0.55), (220, 0.5), (246.94, 0.28), (329.63, 0.22)):
        out[m] += g * 0.05 * np.sin(2 * np.pi * f0 * tt + g) * bed_env * (1 + 0.05 * np.sin(2 * np.pi * 0.5 * tt))
    # hard cut at 7.85, the plus rings alone once more, then silence
    m, tt = at(7.85)
    for f0, g, dk in ((1046.5, 1.0, 2.2), (2093, 0.3, 3.5)):
        out[m] += g * 0.06 * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * dk) * np.clip((8.45 - t[m]) / 0.03, 0, 1)
    # space: simple stereo reverb
    ir_t = np.arange(int(SR * 2.4)) / SR
    irL = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 2.4); irR = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 2.4)
    irL[:int(0.012 * SR)] = 0; irR[:int(0.017 * SR)] = 0
    L = out + fftconvolve(out, irL)[:n] * 0.030
    R = out + fftconvolve(out, irR)[:n] * 0.030
    st = np.stack([L, R], 1)
    st *= np.clip((DUR - 0.02 - t) / 0.35, 0, 1)[:, None]
    st /= np.max(np.abs(st)) * 1.1
    with wave.open(D + 'intro_audio.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == '__main__':
    audio()
    out = D + f'A4EFFORT_intro_{W}x{H}.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', D + 'intro_audio.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p',
                          '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest',
                          '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    KEYS = [1.2, 2.0, 2.5, 3.0, 3.45, 4.2, 4.9, 5.6, 7.4, 8.1]
    keys = {}
    for n in range(N):
        t = n / FPS
        f = treat(draw_frame(t), t)
        p.stdin.write(f.tobytes())
        for kt in KEYS:
            if n == int(round(kt * FPS)): keys[kt] = f
    p.stdin.close(); p.wait()
    tw = 480; th = int(tw * H / W); cols = 5
    sh = Image.new('RGB', (tw * cols, th * ((len(keys) + cols - 1) // cols)), (40, 40, 40))
    for i, kt in enumerate(sorted(keys)):
        sh.paste(Image.fromarray(keys[kt]).resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    sh.save(D + f'A4EFFORT_intro_{W}x{H}_sheet.jpg', quality=90)
    Image.fromarray(keys[7.4]).save(D + f'A4EFFORT_intro_{W}x{H}_final.png')
    print('wrote', out)
