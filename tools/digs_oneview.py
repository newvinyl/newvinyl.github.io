#!/usr/bin/env python3
"""Today's Digs in ONE view (since 26.10.26): all three covers always visible, the playing one large,
the two others small in a grid column that swaps sides with every track. Black background, yellow type
(Helvetica, as on the site). Reads top to bottom like a card on the site:
TODAY'S DIGS / date · artist · title · covers · label · format · ▶ track + equalizer · progress · shop / site."""
import math, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw

import digs
W, H, FPS, SR = digs.W, digs.H, digs.FPS, digs.SR
BG, INK = (13, 13, 13), (251, 237, 79)

# Grid: margin 96, gutter 24, width 888 = big + gutter + small, big = 2 small + gutter
G, X0, Y0 = 24, 96, 700
SS = (888 - 2 * G) // 3          # 280
BS = 2 * SS + G                  # 584

def F(size, bold):
    return digs.F(size, bold)

def fit(text, maxw, start, bold):
    s = start
    while s > 24 and F(s, bold).getlength(text) > maxw:
        s -= 2
    return F(s, bold)

def wrap(text, f, maxw):
    lines, cur = [], ""
    for w_ in text.split():
        t = (cur + " " + w_).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    lines.append(cur)
    while len(lines) > 1 and f.getlength(lines[-1]) < maxw / 3 and len(lines[-2].split()) > 1:   # no orphans
        a, b = lines[-2].rsplit(" ", 1)
        if f.getlength(b + " " + lines[-1]) > maxw:
            break
        lines[-2], lines[-1] = a, b + " " + lines[-1]
    return lines

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# Bottom offsets under the big cover: meta, track, shop, progress bar
OFF = dict(meta=78, track=143, shop=218, bar=266)
SG = G

def layout(n):
    """3 records: big 584 + column of two 280. More (e.g. 6): one column of n-1 small covers next to a bigger cover,
    tighter text block below so everything stays inside the 3:4 grid crop."""
    global SS, BS, SG, OFF
    if n <= 3:
        SS, BS, SG = (888 - 2 * G) // 3, 2 * ((888 - 2 * G) // 3) + G, G
        OFF = dict(meta=78, track=143, shop=218, bar=266)
    else:
        SG = 14
        SS = (888 - SG - (n - 2) * SG) // n          # n-1 small + gaps == big height, big + gap + small == 888
        BS = (n - 1) * SS + (n - 2) * SG
        OFF = dict(meta=66, track=122, shop=184, bar=222)

def slots(active, n):
    if n > 3:
        others = [(active + k) % n for k in range(1, n)]
        left = active % 2 == 0
        bx = X0 if left else X0 + SS + SG
        sx = X0 + BS + SG if left else X0
        r = {active: (bx, Y0, BS)}
        for k, i in enumerate(others):
            r[i] = (sx, Y0 + k * (SS + SG), SS)
        return r
    others = [(active + k) % n for k in range(1, n)]
    left = active % 2 == 0
    bx = X0 if left else X0 + SS + G
    sx = X0 + BS + G if left else X0
    r = {active: (bx, Y0, BS)}
    for k, i in enumerate(others):
        r[i] = (sx, Y0 + k * (SS + G), SS)
    return r

def lerp(a, b, m):
    return tuple(x + (y - x) * m for x, y in zip(a, b))

FMT = re.compile(r"""\s*[\(\[]?\b(\d\s*[x×]\s*)?(lp|ep|2lp|3lp|12|10|7)\b["″”']?\s*(\d\s*[x×]\s*\d+["″”']?)?[\)\]]?\s*$""", re.I)

def clean_title(t):
    """shop titles carry format junk ('… LP 2×12″', '(2LP + 10" LTD EDITION)')"""
    t = digs.cap_title(t) if hasattr(digs, "cap_title") else t
    t = re.sub(r"\s*\((\d\s*)?(lp|ep|x?\s*12|vinyl|ltd|limited|gatefold|sticker)[^)]*\)\s*$", "", t, flags=re.I)
    for _ in range(3):
        t2 = FMT.sub("", t).strip(" -–")
        if t2 == t or not t2:
            break
        t = t2
    return t

def info(p):
    """text for one release from digs.prepare() output"""
    title = clean_title(p["t"])
    meta = "  ·  ".join(v for v in [digs.label_cat(p.get("l"), p.get("cat")), p.get("fmt"), digs.genre_short(p)] if v)   # Label + Katalognr., Format, Genre (Nutzer 02.12.26)
    shop = ("Pre-order at %s" if p.get("pre") else "Available at %s") % p["shop_full"]
    return dict(a=p["a"], t=title, meta=meta, tr=p["tname"], shop=shop)

def page(img, r, a, dy, frame, lev):
    if a <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = INK + (int(255 * a),)
    A = r["a"]                                             # Artist Archivo Black, Schreibweise wie im Shop (Nutzer 02.12.26)
    fa = F(100, True)
    if fa.getlength(A) > 888:
        fa = fit(A, 888, 100, True)
    d.text((90, 470 + dy), A, font=fa, fill=c, anchor="ls")
    ft = F(66, "title")                                    # Titel Libre Baskerville kursiv
    lines = wrap(r["t"], ft, 888)
    if len(lines) > 2:                                     # very long titles: smaller, max 2 lines
        ft = F(54, "title"); lines = wrap(r["t"], ft, 888)
        if len(lines) > 2:
            lines = [lines[0], " ".join(lines[1:])]
            while ft.getlength(lines[1] + "…") > 888 and " " in lines[1]:
                lines[1] = lines[1].rsplit(" ", 1)[0]
            lines[1] += "…"
    # Zeilenabstand aus den Schriftmetriken (Nutzer 02.12.26): Unterlängen des Artists und Ober-/Akzenthöhe des Titels
    # dürfen sich nie berühren, dazwischen ein klarer Abstand
    # Zeilenabstand (Nutzer 06.12.26: enger, gleichmässig): fester Abstand Grundlinie-Grundlinie 0.86 × Artist-Grösse;
    # nur wenn sich Unterlängen DIESES Artists und Ober-/Akzenthöhe DIESES Titels näher als 12 px kämen, wird er grösser
    lo = max(0, fa.getbbox(A, anchor="ls")[3]); hi = -ft.getbbox(lines[0], anchor="ls")[1]
    y = 470 + max(int(fa.size * .86), lo + 12 + hi) + dy
    step = ft.getbbox("gjpqy", anchor="ls")[3] - ft.getbbox("ÉÀHdlfk", anchor="ls")[1] + int(ft.size * .14)
    for ln in lines[:2]:
        d.text((92, y), ln, font=ft, fill=c, anchor="ls"); y += step
    yb = Y0 + BS
    d.text((94, yb + OFF["meta"] + dy), r["meta"], font=fit(r["meta"], 888, 48, False), fill=c, anchor="ls")
    by = yb + OFF["track"] + dy
    d.polygon([(96, by - 30), (96, by - 2), (120, by - 16)], fill=c)
    ftr = fit(r["tr"], 760, 44, False)
    d.text((140, by), r["tr"], font=ftr, fill=c, anchor="ls")
    bx = 140 + int(ftr.getlength(r["tr"])) + 26
    for k in range(5):
        ph = math.sin(frame * 0.45 + k * 1.7) * 0.5 + 0.5
        h = 6 + 30 * lev * (0.4 + 0.6 * ph)
        d.rectangle([bx + k * 14, by - h, bx + 8 + k * 14, by], fill=c)
    d.text((96, yb + OFF["shop"] + dy), r["shop"], font=fit(r["shop"], 888, 34, "strong"), fill=c, anchor="ls")   # where to buy: inside the grid crop
    img.paste(lay, (0, 0), lay)

def chrome(img, date_s, t, seg_s, n):
    d = ImageDraw.Draw(img)
    # everything sits inside the 3:4 crop of the profile grid (y 240..1680)
    # keine URL mehr im Bild (Nutzer, 01.12.26: Instagram mag keine Werbung), das Datum steht an ihrer Stelle
    d.text((96, 330), "TODAY'S DIGS", font=F(34, "strong"), fill=INK, anchor="ls")
    d.text((984, 330), date_s, font=F(34, "strong"), fill=INK, anchor="rs")
    pw = (888 - (n - 1) * 14) / n
    faint = tuple(int(b + (c - b) * .25) for b, c in zip(BG, INK))
    for k in range(n):
        x0 = 96 + k * (pw + 14)
        d.rectangle([x0, Y0 + BS + OFF["bar"], x0 + pw, Y0 + BS + OFF["bar"] + 4], fill=faint)
        p_ = 1.0 if k < t // seg_s else (min(1.0, (t - k * seg_s) / seg_s) if k == t // seg_s else 0.0)
        if p_ > 0:
            d.rectangle([x0, Y0 + BS + OFF["bar"] - 2, x0 + pw * p_, Y0 + BS + OFF["bar"] + 6], fill=INK)

def render(ps, mixes, seg_s, date_s, path, poster):
    """ps: digs.prepare() dicts with 'cover'; mixes: one audio segment per release (seg_s seconds each)"""
    n = len(ps)
    layout(n)
    covs = []
    for p in ps:
        c = p["cover"].convert("RGB"); s = min(c.size)
        covs.append(c.crop(((c.width - s) // 2, (c.height - s) // 2, (c.width + s) // 2, (c.height + s) // 2)).resize((BS, BS), Image.LANCZOS))
    import coverlife
    discs = [coverlife.record_disc(c) for c in covs]               # Platten-Fotos drehen mit 33 1/3 rpm (Nutzer, 02.12.26), nur die laufende (06.12.26)
    R = [info(p) for p in ps]
    mix = np.concatenate(mixes)
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix = mix * (0.97 / peak)
    total = int(seg_s * FPS) * n
    hop = SR // FPS
    m = mix.mean(1)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(total)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = path + ".f32"
    mix.astype("<f4").tofile(wav)
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
           "-b:v", "8M", "-maxrate", "10M", "-bufsize", "16M", "-g", "60", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
           "-movflags", "+faststart", "-shortest", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache = {}
    def cov(i, s):
        k = (i, int(s))
        if k not in cache:
            if len(cache) > 40: cache.clear()
            cache[k] = covs[i].resize((int(s), int(s)), Image.LANCZOS)
        return cache[k]
    for f in range(total):
        t = f / FPS
        sg = min(n - 1, int(t // seg_s))
        mv = ease((t - sg * seg_s) / 0.8) if sg > 0 else 1.0          # covers glide to the new places
        prev = sg - 1 if sg > 0 else 0
        im = Image.new("RGB", (W, H), BG)
        chrome(im, date_s, t, seg_s, n)
        sa, sb = slots(prev, n), slots(sg, n)
        for i in sorted(range(n), key=lambda i: (i == sg, i == prev)):
            x, y, s = lerp(sa[i], sb[i], mv)
            if sg == 0:                                                 # opening: covers glide into place one after another,
                k = ease((t - 0.12 * i) / 0.6)                          # fully visible from the very first frame
                z = 0.9 + 0.1 * k                                       # (first frame = profile thumbnail, never black):
                x, y, s = x + s * (1 - z) / 2, y + s * (1 - z) / 2, s * z   # grow from 90 % around their centre
            # only the record that is playing turns; the others stand still at their last angle (user, 06.12.26)
            c = coverlife.spin(cov(i, s), discs[i], min(max(t - i * seg_s, 0.0), seg_s))
            im.paste(c, (int(x), int(y)))
        if mv < 1:
            page(im, R[prev], 1 - ease(mv / 0.5), -30 * ease(mv / 0.5), f, levs[f])
        a = ease((mv - 0.4) / 0.6) if sg > 0 else 1.0                 # type fully there from the first frame
        page(im, R[sg], a, 30 * (1 - ease((mv - 0.4) / 0.6)) if sg > 0 else 0, f, levs[f])
        if f == int(1.5 * FPS):
            im.save(poster, quality=88)
        g = (total - f) / FPS
        if g < 1.0:
            im = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, max(0.0, g))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)
