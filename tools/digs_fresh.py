#!/usr/bin/env python3
"""Today's Digs «Fresh today», design 2 (user, 07.12.26): we stay on the start view, nothing swipes.

  view    «Fresh today» (yellow) + «N RECORDS» (grey) as on the website, 6 covers in a 2-column grid with the
          website's mobile spacing (44 / 22 px at 1080 px), date (grey) below. Fills the 9:16 screen.
          Frame 0 is the poster / profile-grid thumbnail.
  records play in a random order (not predictable which comes next; never Ambient first), a few seconds each:
          the playing cover (no zoom, no outline) turns over
          like a card on the website (rotateY, perspective) and shows the back: artist, title, label + cat no. ·
          format, the tracklist with the playing track in yellow, «Available at <Shop>». Then it turns back,
          the next one starts.
  covers  unchanged, never spinning (user 07.12.26: a turning disc inside a sleeve looks fake).
Yellow #fbed4f is the signature colour. No URL in the picture."""
import math, os, subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw

import digs
import digs_oneview as ov

W, H, FPS, SR = digs.W, digs.H, digs.FPS, digs.SR
BG, INK, MUTED, WHITE = (13, 13, 13), (251, 237, 79), (160, 164, 169), (255, 255, 255)
K = 1080 / 390
PAD, GAP = round(16 * K), round(8 * K)          # 44, 22 (website mobile spacing)
CS = (W - 2 * PAD - GAP) // 2                   # grid cover 485
F = ov.F
ZOOM = 1.0                                      # no zoom (user 07.12.26: «wir machen es wie auf der website»)
# timeline of one record (seconds): outline in, show the cover, turn over, show the back, turn back, outline out
T_IN, T_FRONT, T_TURN, T_OUT = 0.35, 0.85, 0.55, 0.35
LEAD, TAIL = 0.6, 0.8                          # still grid at the start (poster) and at the end (clean loop)
XF = 0.3                                        # audio crossfade


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def ease_card(x):
    """roughly the website's cubic-bezier(.3,.7,.2,1): fast start, soft landing"""
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def layout(n):
    rows = (n + 1) // 2
    grid_h = rows * CS + (rows - 1) * GAP
    block = 74 + grid_h + 70                    # header row + grid + date row
    top = max(120, (H - block) // 2)
    row = top + 50                              # baseline of «Fresh today»
    yc = row + 40
    cells = [(PAD + (i % 2) * (CS + GAP), yc + (i // 2) * (CS + GAP)) for i in range(n)]
    return row, yc, cells, yc + grid_h + 62


def wrap(text, font, maxw, maxl):
    lines, cur = [], ""
    for w_ in text.split():
        t = (cur + " " + w_).strip()
        if font.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    if len(lines) > maxl:
        lines = lines[:maxl]
        while lines[-1] and font.getlength(lines[-1] + "…") > maxw:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip() + "…"
    return lines


def back_face(p, s):
    """the back of the card, as on the website (.backf): ink, 2 px white border (scaled), artist, title, meta,
    tracklist with the playing track in yellow, shop"""
    sc = s / 485
    im = Image.new("RGB", (s, s), BG)
    d = ImageDraw.Draw(im)
    b = max(2, round(3 * sc))
    d.rectangle([0, 0, s - 1, s - 1], outline=WHITE, width=b)
    pad = round(30 * sc); mw = s - 2 * pad
    y = pad
    fa = F(round(40 * sc), True)
    for ln in wrap(p["a"], fa, mw, 2):
        y += round(44 * sc); d.text((pad, y), ln, font=fa, fill=WHITE, anchor="ls")
    ft = F(round(29 * sc), "title")
    for ln in wrap(ov.clean_title(p["t"]), ft, mw, 2):
        y += round(38 * sc); d.text((pad, y), ln, font=ft, fill=WHITE, anchor="ls")
    meta = "  ·  ".join(v for v in [digs.label_cat(p.get("l"), p.get("cat")), p.get("fmt")] if v)
    if meta:
        fm = ov.fit(meta, mw, round(22 * sc), False)
        y += round(36 * sc); d.text((pad, y), meta, font=fm, fill=MUTED, anchor="ls")
    shop_y = s - pad
    fs = ov.fit("Available at " + p["shop_full"], mw, round(25 * sc), "strong")
    d.text((pad, shop_y), "Available at " + p["shop_full"] + (" (pre-order)" if p.get("pre") else ""), font=fs, fill=WHITE, anchor="ls")
    tl = [t for t in (p.get("tl") or []) if t]
    if tl:
        fr, lh = F(round(24 * sc), False), round(36 * sc)
        y += round(22 * sc)
        room = max(0, (shop_y - round(30 * sc) - y) // lh)
        on = p.get("tname")
        if on in tl and tl.index(on) >= room:   # the playing track must be visible
            tl = tl[tl.index(on) - room + 1:]
        for t in tl[:room]:
            y += lh
            col = INK if t == on else WHITE
            if t == on:
                tx = y - round(8 * sc)
                d.polygon([(pad, tx - round(8 * sc)), (pad, tx + round(8 * sc)), (pad + round(13 * sc), tx)], fill=INK)
            d.text((pad + round(26 * sc), y), wrap(t, fr, mw - round(26 * sc), 1)[0], font=fr, fill=col, anchor="ls")
    return im


def front_face(cov, s, outline):
    im = cov.resize((s, s), Image.LANCZOS) if cov.size[0] != s else cov.copy()
    if outline > 0:                             # .card.playing .front{outline:4px solid yellow; outline-offset:-4px}
        ImageDraw.Draw(im).rectangle([0, 0, s - 1, s - 1], outline=INK, width=max(1, round(outline * 5 * s / 485)))
    return im


def turned(face, ang, s):
    """face (s×s) turned by ang degrees about the vertical axis, with perspective (CSS perspective ≈ 3.9 × card).
    Returns (RGBA image s×s, ...) centred on the card."""
    a = math.radians(ang)
    dist = 3.9 * s
    h = s / 2
    pts = []
    for x, y in ((-h, -h), (h, -h), (h, h), (-h, h)):
        X, Z = x * math.cos(a), x * math.sin(a)
        k = dist / (dist + Z)
        pts.append((h + X * k, h + y * k))
    src = np.float32([(0, 0), (s, 0), (s, s), (0, s)])
    M = cv2.getPerspectiveTransform(src, np.float32(pts))
    rgb = cv2.warpPerspective(np.asarray(face), M, (s, s), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    m = cv2.warpPerspective(np.full((s, s), 255, np.uint8), M, (s, s), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return Image.fromarray(np.dstack([rgb, m]), "RGBA")


def shadow(im, x, y, s, a, wf=1.0):
    """soft shadow under the lifted card; wf = visible width of the turning card (|cos|)"""
    if a <= 0:
        return
    from PIL import ImageFilter
    pad = 40
    w = max(2, int(s * wf)); x = x + (s - w) / 2
    sh = Image.new("L", (w + 2 * pad, s + 2 * pad), 0)
    ImageDraw.Draw(sh).rectangle([pad, pad + 10, pad + w, pad + s + 10], fill=int(150 * a))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im.paste(Image.new("RGB", sh.size, (0, 0, 0)), (int(x - pad), int(y - pad)), sh)


def state(t, seg_s):
    """(zoom 0..1, turn angle 0..180, outline 0..1) of the playing card, t = time inside its segment"""
    t_back = seg_s - T_IN - T_FRONT - 2 * T_TURN - T_OUT
    z = ease(t / T_IN) if t < seg_s - T_OUT else 1 - ease((t - (seg_s - T_OUT)) / T_OUT)
    t1 = T_IN + T_FRONT
    t2 = t1 + T_TURN + t_back
    if t < t1:
        ang = 0.0
    elif t < t1 + T_TURN:
        ang = 180 * ease_card((t - t1) / T_TURN)
    elif t < t2:
        ang = 180.0
    elif t < t2 + T_TURN:
        ang = 180 * (1 - ease_card((t - t2) / T_TURN))
    else:
        ang = 0.0
    return z, ang, z


def order(ps, seed):
    """random play order (user 07.12.26), playful (user 07.12.26: «noch zufälliger, spielerischer»): never to the
    next card in reading order (i -> i+1), never to a direct neighbour (left/right/above/below) where the grid
    allows it, no regular pattern (same jump twice in a row, only 1–2 different jumps); a random one of all orders
    that pass. Never Ambient first (16.11.26)."""
    import itertools
    n = len(ps)
    rng = np.random.default_rng(seed)
    pos = [(i % 2, i // 2) for i in range(n)]
    amb_ok = all(p.get("fam") == "Ambient" for p in ps)

    def ok(idx, strict):
        if ps[idx[0]].get("fam") == "Ambient" and not amb_ok:
            return False
        steps = list(zip(idx, idx[1:]))
        if any(b == a + 1 for a, b in steps):
            return False
        if strict and any(abs(pos[a][0] - pos[b][0]) + abs(pos[a][1] - pos[b][1]) <= 1 for a, b in steps):
            return False
        d = [b - a for a, b in steps]
        if n >= 4 and (len(set(d)) <= 2 or any(d[k] == d[k + 1] for k in range(len(d) - 1))):
            return False                                     # 3,0,4,1,5,2 looks like a pattern
        return True

    perms = list(itertools.permutations(range(n))) if n <= 7 else [tuple(rng.permutation(n)) for _ in range(5000)]
    for strict in (n >= 6, False):
        good = [p for p in perms if ok(p, strict)]
        if good:
            return [int(i) for i in good[int(rng.integers(len(good)))]]
    return [int(i) for i in rng.permutation(n)]


def render(ps, audios, seg_s, date_s, path, poster, total_today, play=None):
    """ps: records in grid order; audios: one stereo float32 snippet per record (≥ seg_s + XF s);
    play: indices into ps in play order (random)."""
    n = len(ps)
    play = play if play is not None else list(range(n))
    covs = []
    for p in ps:
        c = p["cover"].convert("RGB"); s = min(c.size)
        covs.append(c.crop(((c.width - s) // 2, (c.height - s) // 2, (c.width + s) // 2, (c.height + s) // 2)))
    big = round(CS * ZOOM)
    fronts_big = [c.resize((big, big), Image.LANCZOS) for c in covs]
    fronts = [c.resize((CS, CS), Image.LANCZOS) for c in covs]
    backs = [back_face(p, big) for p in ps]
    row, yc, cells, date_y = layout(n)
    count = "%d %s" % (total_today, "RECORD" if total_today == 1 else "RECORDS")

    T = LEAD + n * seg_s + TAIL
    nf = int(round(T * FPS))
    L = int(round(T * SR))
    mix = np.zeros((L, 2), np.float32)
    for k, i in enumerate(play):                # snippets one after the other, short crossfades
        a = audios[i]
        st = int(round((LEAD + k * seg_s - (XF if k else LEAD)) * SR))
        ln = min(len(a), int(round((seg_s + (XF if k else LEAD) + (XF if k < n - 1 else TAIL)) * SR)), L - st)
        a = a[:ln].copy()
        fi, fo = int((XF if k else 0.25) * SR), int((XF if k < n - 1 else TAIL) * SR)
        a[:fi] *= np.linspace(0, 1, fi)[:, None]
        a[-fo:] *= np.linspace(1, 0, fo)[:, None]
        mix[st:st + ln] += a
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix *= 0.97 / peak
    wav = path + ".f32"
    mix.astype("<f4").tofile(wav)
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
           "-b:v", "10M", "-maxrate", "14M", "-bufsize", "20M", "-g", "60", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
           "-movflags", "+faststart", "-shortest", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    base = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(base)
    d.text((PAD, row), "Fresh today", font=F(64, True), fill=INK, anchor="ls")
    d.text((W - PAD, row), count, font=F(34, "strong"), fill=MUTED, anchor="rs")
    d.text((PAD, date_y), date_s, font=F(34, "strong"), fill=MUTED, anchor="ls")
    for i in range(n):
        base.paste(fronts[i], cells[i])
    still = np.asarray(base).tobytes()
    base.save(poster, quality=92)               # poster = the start view
    for f in range(nf):
        t = f / FPS - LEAD
        k = int(t // seg_s) if t >= 0 else -1
        if k < 0 or k >= n:
            pr.stdin.write(still); continue
        i = play[k]
        z, ang, ol = state(t - k * seg_s, seg_s)
        if z <= 0.001 and ang <= 0.01:
            pr.stdin.write(still); continue
        im = base.copy()
        cx, cy = cells[i][0] + CS / 2, cells[i][1] + CS / 2
        s = int(round(CS + (big - CS) * z))
        x0, y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
        im.paste(BG, (cells[i][0], cells[i][1], cells[i][0] + CS, cells[i][1] + CS))   # behind the turning card
        if ang <= 90:
            face = fronts_big[i]                      # no yellow outline (user 07.12.26)
            a = ang
        else:
            face = backs[i]
            a = ang - 180
        face = face.resize((s, s), Image.LANCZOS) if s != big else face
        if abs(a) < 0.01:
            im.paste(face, (x0, y0))
        else:
            card = turned(face, a, s)
            im.paste(card.convert("RGB"), (x0, y0), card.split()[3])
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)
