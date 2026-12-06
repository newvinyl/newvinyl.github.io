#!/usr/bin/env python3
"""Today's Digs «Fresh today» (since 06.12.26, user): design close to the mobile website, no record highlighted.

Timeline (n records, seg_s seconds each, e.g. 4 × 11 s):
  start   title page: «Fresh today» (yellow) + «N RECORDS» (grey) as on the website, the n covers in a 2-column grid
          with the website's mobile spacing (16 px margin, 8 px gap at 390 px -> 44 / 22 px), date (grey) below.
          This is also the poster / profile-grid thumbnail.
  then    every record alone, same size and time for all: cover over the full width (992 px), below artist (Archivo
          Black), title (Libre Baskerville italic), one grey line label + cat no. · format · shop, progress in n parts.
          Only the playing record turns (record photos, 33 1/3 rpm).
  end     back to the grid (clean loop).
Yellow #fbed4f is the signature colour (user, 06.12.26). No URL in the picture (user, 01.12.26)."""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw

import digs
import digs_oneview as ov

W, H, FPS, SR = digs.W, digs.H, digs.FPS, digs.SR
BG, INK, MUTED = (13, 13, 13), (251, 237, 79), (160, 164, 169)
K = 1080 / 390
PAD, GAP = round(16 * K), round(8 * K)          # 44, 22
CS = (W - 2 * PAD - GAP) // 2                   # grid cover 485
BIG = W - 2 * PAD                               # single cover 992
ROW = 330                                       # baseline of the «Fresh today» row (inside the 3:4 grid crop)
YC = ROW + 40                                   # top of the covers
F = ov.F
T_GRID, T_MORPH, T_SLIDE = 1.6, 0.7, 0.55      # title page hold, grid <-> single (crossfade), slide between records
BAR_Y = YC + BIG + 230                          # progress bar, fixed (does not jump with the text)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def cells(n):
    rows = (n + 1) // 2
    return [(PAD + (i % 2) * (CS + GAP), YC + (i // 2) * (CS + GAP), CS) for i in range(n)], rows


def meta_line(p):
    shop = p["shop_full"] + (" (pre-order)" if p.get("pre") else "")
    return "  ·  ".join(v for v in [digs.label_cat(p.get("l"), p.get("cat")), p.get("fmt"), shop] if v)


def text_block(img, p, a):
    """artist, title, grey info line, below the big cover; a = opacity"""
    if a <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c, m = INK + (int(255 * a),), MUTED + (int(255 * a),)
    A = p["a"]; T = ov.clean_title(p["t"])
    fa = ov.fit(A, BIG, 64, True)
    ya = YC + BIG + 84
    d.text((PAD - 2, ya), A, font=fa, fill=c, anchor="ls")
    ft = ov.fit(T, BIG, 44, "title")
    # line spacing (user 06.12.26): baseline to baseline 0.86 × artist size, more only if THIS artist's descenders and
    # THIS title's ascenders / accents would come closer than 10 px
    lo = max(0, fa.getbbox(A, anchor="ls")[3]); hi = -ft.getbbox(T, anchor="ls")[1]
    yt = ya + max(int(fa.size * .86), lo + 10 + hi)
    d.text((PAD, yt), T, font=ft, fill=c, anchor="ls")
    info = meta_line(p)
    d.text((PAD, yt + 52), info, font=ov.fit(info, BIG, 32, "strong"), fill=m, anchor="ls")
    img.paste(lay, (0, 0), lay)


def bars(d, y, n, t, seg_s, a=1.0):
    if a <= 0:
        return
    pw = (BIG - (n - 1) * 14) / n
    faint = tuple(int(b + (c - b) * .25 * a) for b, c in zip(BG, INK))
    full = tuple(int(b + (c - b) * a) for b, c in zip(BG, INK))
    for k in range(n):
        x0 = PAD + k * (pw + 14)
        d.rectangle([x0, y, x0 + pw, y + 4], fill=faint)
        p_ = 1.0 if t >= (k + 1) * seg_s else max(0.0, (t - k * seg_s) / seg_s)
        if p_ > 0:
            d.rectangle([x0, y - 2, x0 + pw * p_, y + 6], fill=full)


def render(ps, mixes, seg_s, date_s, path, poster, total_today):
    n = len(ps)
    import coverlife
    covs = []
    for p in ps:
        c = p["cover"].convert("RGB"); s = min(c.size)
        covs.append(c.crop(((c.width - s) // 2, (c.height - s) // 2, (c.width + s) // 2, (c.height + s) // 2)).resize((BIG, BIG), Image.LANCZOS))
    discs = [coverlife.record_disc(c) for c in covs]
    grid, rows = cells(n)
    big = (PAD, YC, BIG)
    count = "%d %s" % (total_today, "RECORD" if total_today == 1 else "RECORDS")
    date_y = YC + rows * CS + (rows - 1) * GAP + 62
    mix = np.concatenate(mixes)
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix = mix * (0.97 / peak)
    nf = int(seg_s * FPS) * n
    T = nf / FPS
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

    def cov(i, s, t):
        s = int(round(s))
        k = (i, s)
        if k not in cache:
            if len(cache) > 24:
                cache.clear()
            cache[k] = covs[i] if s == BIG else covs[i].resize((s, s), Image.LANCZOS)
        return coverlife.spin(cache[k], discs[i], min(max(t - i * seg_s, 0.0), seg_s))   # only the playing one turns

    def put(im, c, x, y, a=1.0):
        if a >= 0.999:
            im.paste(c, (int(x), int(y)))
        elif a > 0.001:
            im.paste(c, (int(x), int(y)), Image.new("L", c.size, int(255 * a)))

    T_END = T - T_GRID * 0.75 - T_MORPH          # start of the way back to the grid
    for f in range(nf):
        t = f / FPS
        im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
        d.text((PAD, ROW), "Fresh today", font=F(64, True), fill=INK, anchor="ls")
        d.text((W - PAD, ROW), count, font=F(34, "strong"), fill=MUTED, anchor="rs")
        k = min(n - 1, int(t // seg_s))
        if t < T_GRID or t >= T_END + T_MORPH:                      # title page (start and end)
            for i in range(n):
                x, y, s = grid[i]; put(im, cov(i, s, t), x, y)
            d.text((PAD, date_y), date_s, font=F(34, "strong"), fill=MUTED, anchor="ls")
        elif t < T_GRID + T_MORPH or t >= T_END:                    # grid <-> single (first record / last record)
            m = ease((t - T_GRID) / T_MORPH) if t < T_GRID + T_MORPH else 1 - ease((t - T_END) / T_MORPH)
            i0 = 0 if t < T_GRID + T_MORPH else n - 1
            # no zoom (user 06.12.26): the grid fades out, then the single cover fades in at its final size
            # (one after the other, no double exposure)
            for i in range(n):
                x, y, s = grid[i]; put(im, cov(i, s, t), x, y, 1 - ease(m / .5))
            put(im, cov(i0, BIG, t), PAD, YC, ease((m - .5) / .5))
            if m < 1:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(lay).text((PAD, date_y), date_s, font=F(34, "strong"), fill=MUTED + (int(255 * (1 - m)),), anchor="ls")
                im.paste(lay, (0, 0), lay)
            text_block(im, ps[i0], ease((m - .5) / .5))
            bars(d, BAR_Y, n, t, seg_s, ease((m - .5) / .5))
        else:                                                       # single record, slide between records
            ts = t - k * seg_s
            if k > 0 and ts < T_SLIDE:
                e = ease(ts / T_SLIDE)
                put(im, cov(k - 1, BIG, t), PAD - e * W, YC)
                put(im, cov(k, BIG, t), PAD + (1 - e) * W, YC)
                text_block(im, ps[k - 1], 1 - ease(e / .5))
                text_block(im, ps[k], ease((e - .5) / .5))
            else:
                put(im, cov(k, BIG, t), PAD, YC)
                text_block(im, ps[k], 1.0)
            bars(d, BAR_Y, n, t, seg_s)
        if f == 0:
            im.save(poster, quality=90)                             # poster = title page
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)
