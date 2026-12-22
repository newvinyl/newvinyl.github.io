#!/usr/bin/env python3
"""Genre carousel for Instagram: one title image + short video slides (4:5), each slide with its own preview as sound.
Wish in tools/genre_carousel.json: {"genre": "House", "days": 7, "n": 8}. Runs in GitHub Actions; output JSON on stdout."""
import datetime as dt, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image, ImageDraw
import digs
from single_reel import best_cover

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("REEL_WORK") or tempfile.mkdtemp()
W, H, FPS, SR = 1080, 1350, 30, digs.SR
SEG = 10
BG, FG, MUTED, YEL = (13, 13, 13), (236, 235, 231), (150, 154, 159), (251, 237, 79)

def gmatch(it, genre):
    g = digs.norm(it.get("g") or "")
    return digs.norm(genre) in g

def zoom_crop(sq, size, z):
    """Centered crop of sq scaled by z to size x size, sub-pixel exact. Integer resize + crop moved the cover in
    1-px steps about every 0.9 s, which looked like a hop on the beat (fixed 13.11.26)."""
    a = sq.width / (size * z)
    c = sq.width / 2 - a * size / 2
    return sq.transform((size, size), Image.AFFINE, (a, 0, c, 0, a, c), resample=Image.BICUBIC)

def text_block(d, R):
    """minimal: artist, title, label · shop"""
    x, maxw = 64, W - 128
    digs.txt(d, (x, 1172), R["a"], 44, FG, maxw=maxw)
    digs.txt(d, (x, 1226), R["t"], 34, FG, bold=False, maxw=maxw)
    digs.txt(d, (x, 1286), "  ·  ".join(v for v in [R.get("l"), R["shop_full"]] if v), 26, MUTED, bold=False, maxw=maxw)

def render_slide(R, cov, aud, start, out):
    seg = digs.fade(digs.seg(aud, start, SEG), 0.3, 0.9)
    wav = out + ".f32"
    seg.astype("<f4").tofile(wav)
    side = min(cov.size)
    sq = cov.crop(((cov.width - side) // 2, (cov.height - side) // 2, (cov.width + side) // 2, (cov.height + side) // 2))
    sq = sq.resize((1080, 1080), Image.LANCZOS)
    import coverlife
    disc = coverlife.record_disc(sq)
    base = Image.new("RGB", (W, H), BG)
    text_block(ImageDraw.Draw(base), R)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-b:v", "6M", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = SEG * FPS
    for f in range(n):
        im = base.copy()                                       # kein Zoom mehr (Nutzer, 02.12.26)
        im.paste(coverlife.spin(sq, disc, f / FPS), (0, 0))
        if f == 15:
            im.save(out.replace(".mp4", ".jpg"), quality=90)
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def title_image(genre, n, d0, d1, out):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    digs.txt(d, (64, 640), genre + ".", 150, YEL, maxw=W - 128)
    digs.txt(d, (64, 720), "%d new records this week" % n, 38, YEL, bold=False)
    digs.txt(d, (64, 776), "%s – %s" % (d0.strftime("%-d %b"), d1.strftime("%-d %b %Y")), 30, YEL, bold=False)
    digs.txt(d, (64, 1286), "swipe. sound on.", 28, YEL, bold=False)
    im.save(out, quality=92)

# ---------------------------------------------------------------- fresh mode (since 31.10.26)
# {"mode": "fresh", "date": "YYYY-MM-DD", "n": 4, "seg": 30}: n slides of records that are «Fresh today»
# (not the three in Today's Digs), each one record, 4:5, yellow type like the digs video.
INK = (251, 237, 79)
INK_Y = INK
FAINT = tuple(int(b + (c - b) * .25) for b, c in zip(BG, INK))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

MINT = (158, 240, 204)                                       # «Snacks» (since 11.11.26): mint type, only artist, title, label

# Background = dominant colour of the cover (user, 17.11.26), so the carousel stands out in the feed.
# Type yellow or black, whichever has the better contrast on that background.
def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def _lab(a):
    """sRGB (..., 3) 0-255 -> CIELAB"""
    import numpy as np
    a = np.asarray(a, dtype=float) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = a @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz = xyz / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def yellow_ground(bg, need=6.0):
    """Karussell-Regel (Nutzer, 01.12.26): Schrift immer gelb, Hintergrund nie weiss. Die Coverfarbe bleibt im Ton,
    wird aber so weit abgedunkelt, bis das Gelb gut lesbar ist (Kontrast >= 6)."""
    bg = tuple(int(v) for v in bg)
    k = 1.0
    while _contrast(tuple(int(v * k) for v in bg), INK) < need and k > 0.05:
        k -= 0.03
    return tuple(int(v * k) for v in bg)

def cover_palette(cov, debug=False):
    """(bg, ink, faint) for a cover. Rule (user, 17.11.26): background = one of the two main colours of the cover,
    the one against which the cover stands out more.
    1. Candidates: the two largest colour areas of the cover (>= 10 % each; similar shades merged; black/white/grey allowed).
    2. For each: mean colour distance (CIELAB ΔE) between the candidate and all pixels of the cover.
       Higher = the cover separates better from the background instead of melting into it.
    3. Colourful candidates get a 30 % bonus (they pop in the feed more than black/white/grey).
    4. The candidate with the clearly higher score wins (> 15 % more); if both are about equal: the dominant one."""
    import numpy as np
    im = cov.convert("RGB").resize((120, 120), Image.BILINEAR)
    q = im.quantize(colors=10, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    groups = []                                                # merge shades closer than ΔE 18
    for c, i in sorted(q.getcolors(), reverse=True):
        col = tuple(pal[i * 3: i * 3 + 3]); lab = _lab(col)
        for g in groups:
            if np.linalg.norm(g["lab"] - lab) < 18:
                g["n"] += c; break
        else:
            groups.append({"rgb": col, "lab": lab, "n": c})
    total = sum(g["n"] for g in groups)
    groups.sort(key=lambda g: -g["n"])
    main = [g for g in groups if g["n"] / total >= 0.10][:2] or groups[:1]
    px = _lab(np.asarray(im).reshape(-1, 3))
    def colourful(c):
        mx, mn = max(c), min(c)
        return mx >= 30 and (mx - mn) / mx >= 0.2 and mx <= 250
    # colourful candidates get a 30 % bonus: they make the post stand out in the feed (green beats black)
    dist = [float(np.linalg.norm(px - g["lab"], axis=1).mean()) * (1.3 if colourful(g["rgb"]) else 1.0) for g in main]
    pick = 1 if len(main) == 2 and dist[1] > dist[0] * 1.15 else 0
    bg = yellow_ground(main[pick]["rgb"])
    # Rule (user, 06.12.26): colour is always wanted where possible, and cover and background must always separate.
    # A colour of the cover's type / accents (>= 2 %, e.g. the violet of the MAD logo, the soft salmon of the RISAR
    # outline) beats a black / grey / dark main colour. It is only darkened lightly (yellow contrast >= 3, keeps the tone).
    # The background must clearly differ from the cover's edge (mean ΔE >= 25), otherwise the cover melts into it.
    a120 = np.asarray(im).astype(float)
    ring = np.concatenate([a120[:5].reshape(-1, 3), a120[-5:].reshape(-1, 3), a120[:, :5].reshape(-1, 3), a120[:, -5:].reshape(-1, 3)])
    ring_lab = _lab(ring)
    def sep(rgb):
        return float(np.linalg.norm(ring_lab - _lab(rgb), axis=1).mean())
    def chroma(rgb):
        l = _lab(rgb)
        return float(np.hypot(l[1], l[2]))
    best = None
    for g in groups:
        if g["n"] / total < 0.02 or chroma(g["rgb"]) < 20 or not colourful(g["rgb"]):
            continue
        cand = yellow_ground(g["rgb"], 3.0)
        sc = sep(cand)
        if sc >= 25 and (best is None or sc > best[0]):
            best = (sc, cand, g)
    if best and (chroma(bg) < 20 or sep(bg) < 25):
        bg = best[1]
    elif sep(bg) < 25 and len(main) == 2:                        # no colour on the cover: at least the main colour that separates
        other = yellow_ground(main[1 - pick]["rgb"])
        if sep(other) > sep(bg):
            bg = other
    ink = INK                                                  # type always yellow (user, 01.12.26), never black
    faint = tuple(int(b_ + (c - b_) * .25) for b_, c in zip(bg, ink))
    if debug:
        return bg, ink, faint, [(g["rgb"], round(g["n"] / total, 2), round(d, 1)) for g, d in zip(main, dist)], pick
    return bg, ink, faint

def fresh_slide(R, cov, aud, start, seg_s, date_s, out, style=None):
    import math
    if style == "snacks":
        return snack_slide(R, cov, aud, start, seg_s, out)
    if style == "fullzoom":
        return fullzoom_slide(R, cov, aud, start, seg_s, date_s, out)
    if style == "flow":
        return flow_slide(R, cov, aud, start, seg_s, date_s, out)
    import digs_oneview as ov
    seg = digs.fade(digs.seg(aud, start, seg_s), 0.3, 1.2)
    m = seg.mean(1); hop = SR // FPS; n = int(seg_s * FPS)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(n)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = out + ".f32"
    seg.astype("<f4").tofile(wav)
    side = min(cov.size)
    sq = cov.convert("RGB").crop(((cov.width - side) // 2, (cov.height - side) // 2, (cov.width + side) // 2, (cov.height + side) // 2))
    sq = sq.resize((960, 960), Image.LANCZOS)
    import coverlife
    sq880, disc = sq.resize((880, 880), Image.LANCZOS), coverlife.record_disc(sq)
    # Record photo without a sleeve (user 22.12.26: «Lass die weisse Fläche oder manchmal auch die schwarze Fläche
    # jeweils weg»): only the round record is shown, on the slide colour, without the white/black square around it.
    # The disc is cut out of the full-size picture and fills the 880 px cover area; the square shadow becomes round.
    disc_mask = None
    if disc is not None:
        cx_, cy_, r_ = disc[0] * 960, disc[1] * 960, disc[2] * 960
        half = r_ * 1.02
        if half <= min(cx_, cy_, 960 - cx_, 960 - cy_) + 4:
            box = (cx_ - half, cy_ - half, cx_ + half, cy_ + half)
            sc_ = 880 / (2 * half)
            big = cov.convert("RGB").resize((round(cov.width * sc_ * 960 / side), round(cov.height * sc_ * 960 / side)), Image.LANCZOS)
            ox, oy = (cov.width - side) / 2 * sc_ * 960 / side, (cov.height - side) / 2 * sc_ * 960 / side
            x0, y0 = round(ox + box[0] * sc_), round(oy + box[1] * sc_)
            sq880 = big.crop((x0, y0, x0 + 880, y0 + 880))
            disc = (0.5, 0.5, r_ / (2 * half))
            yy, xx = np.mgrid[0:880, 0:880]
            rr_ = r_ * sc_ - 0.5
            disc_mask = Image.fromarray((np.clip(rr_ - np.hypot(xx - 439.5, yy - 439.5), 0, 1.5) / 1.5 * 255).astype(np.uint8), "L")
    title = ov.clean_title(R["t"])
    lab = R.get("l") if R.get("l") and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
    gen = (R.get("gfull") or "").split(" · ")[0].split(" / ")[0].strip()
    meta = " · ".join(v for v in [digs.label_cat(lab, R.get("cat")), date_s, R.get("fmt"), gen] if v)   # Katalognr. nach dem Label (Nutzer 02.12.26)
    BG, INK, FAINT = cover_palette(cov)
    try:   # hand-picked background per record (user's choice, e.g. the colour of the cover's type): {"artist|title": [r, g, b]}
        fix = json.load(open(os.path.join(ROOT, "tools", "carousel_bg.json"), encoding="utf-8")).get(R.get("key", ""))
        if isinstance(fix, dict):   # exact colour, e.g. a yellow from the label print (user 13.12.26): ink black, as given
            BG = tuple(int(v) for v in fix["bg"])
            INK = tuple(int(v) for v in fix.get("ink", (17, 17, 17)))
            FAINT = tuple(int(b_ + (c - b_) * .25) for b_, c in zip(BG, INK))
        elif fix:
            BG = yellow_ground(fix)
            INK = INK_Y
            FAINT = tuple(int(b_ + (c - b_) * .25) for b_, c in zip(BG, INK))
    except FileNotFoundError:
        pass
    base = Image.new("RGB", (W, H), BG)
    # very light, soft shadow under the cover (user, 17.11.26), cast at an angle: only visible right and bottom
    from PIL import ImageFilter
    sh = Image.new("L", (W, H), 0)
    if disc_mask is not None:
        rd = disc[2] * 880
        ImageDraw.Draw(sh).ellipse([540 - rd + 12, 500 - rd + 12, 540 + rd + 12, 500 + rd + 12], fill=255)
    else:
        ImageDraw.Draw(sh).rectangle([100 + 12, 60 + 12, 980 + 12, 940 + 12], fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.18))
    base = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), base, sh)
    d = ImageDraw.Draw(base)
    digs.txt(d, (100, 1048), R["a"], 60, INK, maxw=880)      # Artist Archivo Black, Schreibweise wie im Shop (Nutzer 02.12.26)
    # Zeilen dürfen sich nie berühren (Nutzer 02.12.26): Abstand aus den Schriftmetriken
    fa_, ft_ = digs.fit(d, R["a"], 60, True, 880), digs.fit(d, title, 44, "title", 880)
    yt = 1048 + fa_.getbbox("gjpqy", anchor="ls")[3] + 9 - ft_.getbbox("ÉÀHdlfk", anchor="ls")[1]
    digs.txt(d, (102, yt), title, 44, INK, bold="title", maxw=880)  # Titel Libre Baskerville kursiv
    digs.txt(d, (102, max(1148, yt + 46)), meta, 28, INK, bold=False, maxw=880)
    digs.txt(d, (100, 1302), "Available at " + R["shop_full"], 34, INK, bold="strong", maxw=880)   # keine URL mehr (Nutzer, 01.12.26)
    d.polygon([(100, 1212), (100, 1236), (121, 1224)], fill=INK)
    ftr = digs.fit(d, R["tname"], 32, False, 700)
    d.text((137, 1240), R["tname"], font=ftr, fill=INK, anchor="ls")
    bx = 137 + int(d.textlength(R["tname"], font=ftr)) + 22
    d.rectangle([100, 1171, 980, 1173], fill=FAINT)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-b:v", "6M", "-maxrate", "8M", "-bufsize", "12M",
           "-g", "60", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", "-shortest", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        im = base.copy()                                       # kein Zoom mehr, Cover immer ganz (Nutzer, 02.12.26)
        im.paste(coverlife.spin(sq880, disc, f / FPS), (100, 60), disc_mask)   # Platten-Fotos drehen mit 33 1/3 rpm; ohne Fläche (22.12.26)
        dd = ImageDraw.Draw(im)
        dd.rectangle([100, 1169, 100 + 880 * (f + 1) / n, 1175], fill=INK)
        for k in range(5):
            ph = math.sin(f * 0.45 + k * 1.7) * 0.5 + 0.5
            h = 6 + 22 * levs[f] * (0.4 + 0.6 * ph)
            dd.rectangle([bx + k * 13, 1238 - h, bx + 8 + k * 13, 1238], fill=INK)
        if f == 15:
            im.save(out.replace(".mp4", ".jpg"), quality=90)
        g = (n - f) / FPS
        if g < 0.6:
            im = Image.blend(Image.new("RGB", (W, H), BG), im, max(0.0, g / 0.6))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def flow_slide(R, cov, aud, start, seg_s, date_s, out):
    """Record of the day, style "flow" (user 22.12.26): layout of 16.12.26, the cover flat on the ground (no shadow,
    no effect, nothing turns), only the ground moves slowly and barely visibly (tools/flow_bg.py), no fade in/out.
    Meta line: label + catalogue no. · date · format, no genre."""
    import math
    import digs_oneview as ov
    import flow_bg
    seg = digs.fade(digs.seg(aud, start, seg_s), 0.3, 1.2)
    m = seg.mean(1); hop = SR // FPS; n = int(seg_s * FPS)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(n)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = out + ".f32"
    seg.astype("<f4").tofile(wav)
    side = min(cov.size)
    sq = cov.convert("RGB").crop(((cov.width - side) // 2, (cov.height - side) // 2, (cov.width + side) // 2, (cov.height + side) // 2))
    sq880 = sq.resize((880, 880), Image.LANCZOS)
    title = ov.clean_title(R["t"])
    lab = R.get("l") if R.get("l") and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
    meta = " · ".join(v for v in [digs.label_cat(lab, R.get("cat")), date_s, R.get("fmt")] if v)
    BG, INK, FAINT = cover_palette(cov)
    if not flow_bg.is_light(sq):
        BG = flow_bg.darkest(sq)
        FAINT = tuple(int(b_ + (c - b_) * .25) for b_, c in zip(BG, INK))
    ground = flow_bg.Ground(sq, BG, W, H, seg_s)
    digs.log("flow ground", BG, ground.effect)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fg.paste(sq880, (100, 60))
    d = ImageDraw.Draw(fg)
    digs.txt(d, (100, 1048), R["a"], 60, INK, maxw=880)
    fa_, ft_ = digs.fit(d, R["a"], 60, True, 880), digs.fit(d, title, 44, "title", 880)
    yt = 1048 + fa_.getbbox("gjpqy", anchor="ls")[3] + 9 - ft_.getbbox("ÉÀHdlfk", anchor="ls")[1]
    digs.txt(d, (102, yt), title, 44, INK, bold="title", maxw=880)
    digs.txt(d, (102, max(1148, yt + 46)), meta, 28, INK, bold=False, maxw=880)
    digs.txt(d, (100, 1302), "Available at " + R["shop_full"], 34, INK, bold="strong", maxw=880)
    d.polygon([(100, 1212), (100, 1236), (121, 1224)], fill=INK)
    ftr = digs.fit(d, R["tname"], 32, False, 700)
    d.text((137, 1240), R["tname"], font=ftr, fill=INK, anchor="ls")
    bx = 137 + int(d.textlength(R["tname"], font=ftr)) + 22
    d.rectangle([100, 1171, 980, 1173], fill=FAINT)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-b:v", "8M", "-maxrate", "10M", "-bufsize", "16M",
           "-g", "60", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", "-shortest", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        im = ground.frame(f / FPS)
        im.paste(fg, (0, 0), fg)
        dd = ImageDraw.Draw(im)
        dd.rectangle([100, 1169, 100 + 880 * (f + 1) / n, 1175], fill=INK)
        for k in range(5):
            ph = math.sin(f * 0.45 + k * 1.7) * 0.5 + 0.5
            h = 6 + 22 * levs[f] * (0.4 + 0.6 * ph)
            dd.rectangle([bx + k * 13, 1238 - h, bx + 8 + k * 13, 1238], fill=INK)
        if f == 15:
            im.save(out.replace(".mp4", ".jpg"), quality=90)
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)


def fullzoom_slide(R, cov, aud, start, seg_s, date_s, out):
    """Test design (user, 11.12.26): the record fills the full slide height, left/right may be cut off, nothing spins,
    yellow type on a dark gradient at the bottom (artist, title, label/cat/date/format/genre, track, shop)."""
    W, H = 1080, 1920                                          # full phone screen 9:16 (user, 11.12.26: «fullscreen»)
    O = H - 1350 - 220                                         # text block above Instagram's bottom bar
    import math
    import digs_oneview as ov
    Y = INK_Y
    seg = digs.fade(digs.seg(aud, start, seg_s), 0.3, 1.2)
    m = seg.mean(1); hop = SR // FPS; n = int(seg_s * FPS)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(n)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = out + ".f32"
    seg.astype("<f4").tofile(wav)
    side = min(cov.size)
    sq = cov.convert("RGB").crop(((cov.width - side) // 2, (cov.height - side) // 2, (cov.width + side) // 2, (cov.height + side) // 2))
    # record photo on a light background (round disc, white corners): zoom in until the record fills the screen
    c = np.asarray(sq.resize((100, 100)).convert("L")).astype(float)
    corners = np.mean([c[:8, :8].mean(), c[:8, -8:].mean(), c[-8:, :8].mean(), c[-8:, -8:].mean()])
    z = 1.3 if corners > 215 else 1.0
    S = int(H * z)
    sq = sq.resize((S, S), Image.LANCZOS)
    x0, y0 = (S - W) // 2, (S - H) // 2
    base = sq.crop((x0, y0, x0 + W, y0 + H))
    g = np.linspace(0, 1, H)[:, None]
    a = np.clip((g - 0.55) / 0.45, 0, 1) ** 1.2 * 0.82
    base = Image.fromarray((np.asarray(base).astype(float) * (1 - a[..., None])).astype("uint8"))
    title = ov.clean_title(R["t"])
    lab = R.get("l") if R.get("l") and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
    gen = (R.get("gfull") or "").split(" · ")[0].split(" / ")[0].strip()
    meta = " · ".join(v for v in [digs.label_cat(lab, R.get("cat")), date_s, R.get("fmt"), gen] if v)
    d = ImageDraw.Draw(base)
    digs.txt(d, (60, O + 1050), R["a"], 76, Y, maxw=960)
    fa_, ft_ = digs.fit(d, R["a"], 76, True, 960), digs.fit(d, title, 50, "title", 960)
    yt = max(O + 1116, O + 1050 + fa_.getbbox("gjpqy", anchor="ls")[3] + 10 - ft_.getbbox("ÉÀHdlfk", anchor="ls")[1])
    digs.txt(d, (62, yt), title, 50, Y, bold="title", maxw=960)
    digs.txt(d, (62, yt + 52), meta, 30, Y, bold=False, maxw=960)
    d.polygon([(60, O + 1214), (60, O + 1238), (81, O + 1226)], fill=Y)
    ftr = digs.fit(d, R["tname"], 34, False, 700)
    d.text((97, O + 1240), R["tname"], font=ftr, fill=Y, anchor="ls")
    bx = 97 + int(d.textlength(R["tname"], font=ftr)) + 22
    digs.txt(d, (60, O + 1308), "Available at " + R["shop_full"], 36, Y, bold="strong", maxw=960)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-b:v", "6M", "-maxrate", "8M", "-bufsize", "12M",
           "-g", "60", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", "-shortest", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        im = base.copy()                                       # nichts dreht, kein Zoom (Nutzer, 11.12.26)
        dd = ImageDraw.Draw(im)
        dd.rectangle([60, O + 1330, 60 + 960 * (f + 1) / n, O + 1334], fill=Y)
        for k in range(5):
            ph = math.sin(f * 0.45 + k * 1.7) * 0.5 + 0.5
            h = 6 + 22 * levs[f] * (0.4 + 0.6 * ph)
            dd.rectangle([bx + k * 13, O + 1238 - h, bx + 8 + k * 13, O + 1238], fill=Y)
        if f == 15:
            im.save(out.replace(".mp4", ".jpg"), quality=90)
        gg = (n - f) / FPS
        if gg < 0.6:
            im = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, max(0.0, gg / 0.6))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def snack_slide(R, cov, aud, start, seg_s, out):
    """«Snacks»: spontaneous extra post on quiet days. Same frame as the fresh slides (cover 880 px, push-in, progress bar),
    mint type, artist big / title / label, bottom line «MV SNACK!» and monthlyvinyl.net in yellow (no level bars)."""
    import math
    import digs_oneview as ov
    ink = INK                                                  # Karussell-Schrift immer gelb (Nutzer, 01.12.26), früher mint
    faint = tuple(int(b + (c - b) * .25) for b, c in zip(BG, ink))
    seg = digs.fade(digs.seg(aud, start, seg_s), 0.3, 1.2)
    m = seg.mean(1); hop = SR // FPS; n = int(seg_s * FPS)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(n)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = out + ".f32"
    seg.astype("<f4").tofile(wav)
    side = min(cov.size)
    sq = cov.convert("RGB").crop(((cov.width - side) // 2, (cov.height - side) // 2, (cov.width + side) // 2, (cov.height + side) // 2))
    sq = sq.resize((960, 960), Image.LANCZOS)
    import coverlife
    sq880, disc = sq.resize((880, 880), Image.LANCZOS), coverlife.record_disc(sq)
    lab = R.get("l") if R.get("l") and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
    base = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(base)
    digs.txt(d, (100, 1062), R["a"], 74, ink, maxw=880)
    digs.txt(d, (102, 1122), ov.clean_title(R["t"]), 48, ink, bold="title", maxw=880)
    if lab:
        digs.txt(d, (102, 1166), lab, 30, ink, bold=False, maxw=880)
    d.rectangle([100, 1195, 980, 1197], fill=faint)
    fs = digs.fit(d, "MV SNACK!", 44, True, 500)
    d.text((100, 1302), "MV SNACK!", font=fs, fill=INK, anchor="ls")       # badge in the digs/fresh yellow
    digs.txt(d, (980, 1302), "monthlyvinyl.net", 34, INK, anchor="rs", maxw=400)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-b:v", "6M", "-maxrate", "8M", "-bufsize", "12M",
           "-g", "60", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", "-shortest", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        im = base.copy()                                       # kein Zoom mehr, Cover immer ganz (Nutzer, 02.12.26)
        im.paste(coverlife.spin(sq880, disc, f / FPS), (100, 60))   # Platten-Fotos drehen mit 33 1/3 rpm
        ImageDraw.Draw(im).rectangle([100, 1193, 100 + 880 * (f + 1) / n, 1199], fill=ink)
        if f == 15:
            im.save(out.replace(".mp4", ".jpg"), quality=90)
        g = (n - f) / FPS
        if g < 0.6:
            im = Image.blend(Image.new("RGB", (W, H), BG), im, max(0.0, g / 0.6))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def main_fresh(want):
    data = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))
    fx = data.get("fx", {})
    day = want.get("date") or data["updated"]
    N, seg_s = int((want.get("n_by_date") or {}).get(day, want.get("n", 4))), int(want.get("seg", 30))   # e.g. 10 slides on request
    d_ = dt.date.fromisoformat(day)
    date_s = "%d %s %d" % (d_.day, MONTHS[d_.month - 1], d_.year)
    hist = json.load(open(os.path.join(ROOT, "92h6fy", "history.json"), encoding="utf-8"))
    if not any(e.get("date") == day for e in hist):            # Today's Digs first, so the carousel never repeats its records
        digs.log("no Today's Digs for", day, "yet: skip")
        print(json.dumps({"skip": True, "genre": "fresh-" + day}))
        return
    digs_keys = set(next((e.get("keys", []) for e in hist if e.get("date") == day), []))
    seen = set()
    for e in hist:
        if e.get("date") != day:
            seen.update(e.get("keys", []))
    cands = [c for c in digs.candidates(data, day, seen) if c["key"] not in digs_keys]
    cands.sort(key=lambda c: (-c["score"], -len({x["shop"] for x in c["arr"]})))
    digs.log(len(cands), "fresh candidates for", day)
    slides, used_a, used_shop, used_fam = [], set(), {}, {}
    used_a |= {digs.norm(t.split(" – ")[0]) for e in hist if e.get("date") == day for t in e.get("titles", [])}   # never an artist from the digs
    # Rule (user, 11.11.26): of 10 records at least 8 with a taggable artist and 8 with a taggable label
    # (tools/artist_instagram.json). So records with known handles come first: tier 0 = artist and label,
    # 1 = one of them, 2 = still unchecked, 3 = nothing to tag. Within a tier: spread shops/genres, then fill up.
    import ig_handles
    for c in cands:
        c["tier"] = ig_handles.tier(c["feat"]["a"], c["feat"].get("l"))
    digs.log("ig tiers", {t: sum(c["tier"] == t for c in cands) for t in range(4)})
    # Rule (user, 16.11.26): ONLY records whose artist AND label are taggable (tier 0). The number of slides follows
    # from that: 3 such records -> a carousel of 3. Never fill up with tier 1-3.
    for top, rnd in [(0, 0), (0, 1)]:
        for c in cands:
            if len(slides) == N:
                break
            if c["tier"] > top:
                continue
            x = c["feat"]
            if digs.norm(x["a"]) in used_a or c["key"] in {s["key"] for s in slides}:
                continue
            if rnd == 0 and (used_shop.get(c["shop"], 0) >= 1 or used_fam.get(c["fam"], 0) >= 2):
                continue
            try:
                cov = best_cover(c["arr"])
                if cov is None or min(cov.size) < 300:   # user 08.12.26: 300 px is enough (was 450)
                    continue
                aud = tr = None
                for j, t in enumerate(c["tracks"][:3]):
                    try:
                        aud, tr = digs.get_audio(t, False, WORK, 900 + len(slides) * 10 + j), t
                        break
                    except Exception as e:
                        digs.log("audio fail", t.get("u"), e)
                if aud is None:
                    continue
                c = dict(c, track=tr, cover=cov, audio=aud)
                R = digs.prepare(c, fx)
                R["key"] = c["key"]
                start, _ = digs.pick_start(aud)
                start = max(0.0, min(start, len(aud) / SR - seg_s - 0.5))
                out = os.path.join(WORK, "slide-%02d.mp4" % (len(slides) + 1))
                fresh_slide(R, cov, aud, start, seg_s, date_s, out)
                lab = R["l"] if R["l"] and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
                ig = ig_handles.status(x["a"], x.get("l"))
                slides.append({"key": c["key"], "video": out, "a": R["a"], "t": R["t"], "l": lab, "shop": R["shop_full"],
                               "track": R["tname"], "pre": R["pre"], "genre": R["genre"],
                               "ig_a": ig["a"], "ig_l": ig["l"], "ig_todo": ig["a_unknown"] + ([x.get("l")] if ig["l_unknown"] and x.get("l") else [])})
                used_a.add(digs.norm(x["a"])); used_shop[c["shop"]] = used_shop.get(c["shop"], 0) + 1
                used_fam[c["fam"]] = used_fam.get(c["fam"], 0) + 1
                digs.log("slide", len(slides), R["a"], "–", R["t"], "|", R["shop_full"], "| cover", cov.width)
            except Exception as e:
                digs.log("fail", c["key"], e)
    if not slides:   # quiet day (e.g. Monday after the weekend): no usable fresh records beyond the digs, no carousel today
        digs.log("no usable fresh records for", day, "beyond Today's Digs: skip")
        print(json.dumps({"skip": True, "genre": "fresh-" + day, "reason": "no usable fresh records"}))
        return
    from shutil import copyfile
    copyfile(slides[0]["video"].replace(".mp4", ".jpg"), os.path.join(WORK, "slide-00.jpg"))
    lines = []
    for i, s in enumerate(slides, 1):
        lab = " (%s)" % s["l"] if s["l"] else ""
        lines.append("%d. %s – %s%s · %s" % (i, s["a"], s["t"], lab, s["shop"]))
    cap = os.path.join(WORK, "caption.txt")
    open(cap, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    ig_cnt = {"artist_ok": sum(bool(s["ig_a"]) for s in slides), "label_ok": sum(bool(s["ig_l"]) for s in slides), "n": len(slides),
              "need": -(-8 * len(slides) // 10)}                  # 8 of 10 (rounded up for fewer slides)
    digs.log("ig coverage", ig_cnt)
    res = {"date": day, "digs_keys": sorted(digs_keys), "ig": ig_cnt, "title": os.path.join(WORK, "slide-00.jpg"), "slides": slides, "caption": cap, "genre": "fresh-" + day}
    json.dump(dict(res, slides=[dict(s, video=os.path.basename(s["video"])) for s in slides]),
              open(os.path.join(WORK, "carousel.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res))

# ---------------------------------------------------------------- pick mode (since 2.11.26)
# Hand-picked records (e.g. a tribute), same look as fresh mode. Config tools/carousel_pick.json:
# {"name": "...", "seg": 30, "items": [{"a": "artist part", "t": "title part", "shop": "preferred shop", "artist"/"title": shown names,
#   "track_has": "part of mp3 url", "track_name": "shown track name", "note": "extra meta"}]}
# Run with CAROUSEL_PICK=1 (workflow input pick=true); output goes to release «carousel-pick».
# "style": "snacks" → «Snacks» look (mint, only artist / title / label), see tools/instagram_post.md section 5c.
def main_pick():
    want = json.load(open(os.path.join(ROOT, "tools", "carousel_pick.json"), encoding="utf-8"))
    data = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))
    fx, seg_s = data.get("fx", {}), int(want.get("seg", 30))
    slides = []
    for it in want["items"]:
        arr = []
        for s in data["shops"]:
            for x in s.get("items") or []:
                if digs.norm(it["a"]) in digs.norm(x["a"]) and digs.norm(it["t"]) in digs.norm(x["t"]):
                    arr.append(dict(x, shop=s["shop"], cur=s.get("cur", "€"), country=s.get("country", "")))
        if not arr:
            digs.log("not found", it); continue
        feat = next((x for x in arr if x["shop"] == it.get("shop")), arr[0])
        feat = dict(feat, a=it.get("artist") or feat["a"], t=it.get("title") or feat["t"])   # optional clean names
        if it.get("g"):                                                       # optional: correct a wrong shop genre by hand
            feat["g"] = it["g"]
        arr = [feat] + [x for x in arr if x["shop"] != feat["shop"]]
        tracks = digs.playable(arr)
        if it.get("skip_tracks"):                                             # optional: leave out e.g. interludes
            tracks = [t for t in tracks if it["skip_tracks"].lower() not in (t.get("n") or "").lower()]
        if it.get("track_has"):
            tracks.sort(key=lambda t: it["track_has"].lower() not in t["u"].lower())
        try:
            cov = best_cover(arr)
        except Exception as e:
            digs.log("cover fail", it, e); cov = None
        if cov is None or not tracks:
            digs.log("no cover/audio", it); continue
        # one slide per track of the same record («Platte des Tages», user 25.11.26): {"tracks": 10} = all named previews, max. 10 (05.12.26)
        if it.get("tracks"):
            seen_n, per = set(), []
            # one shop's track list, in its order: the selling shop, unless another shop has more named previews
            # (completeness first, user 05.12.26)
            lists = {}
            for t in tracks:
                if t.get("named"):
                    lists.setdefault(t.get("shop"), []).append(t)
            best = max(lists, key=lambda sh: (len({digs.norm(t.get("n") or "") for t in lists[sh]}), sh == feat["shop"]), default=None)
            own = [t for t in tracks if t.get("shop") == feat["shop"]] or tracks
            if best is not None and len(lists[best]) > len([t for t in own if t.get("named")]):
                own = lists[best]
            for t in own:
                k = digs.norm(t.get("n") or "")
                if not t.get("named") or k in seen_n:
                    continue
                seen_n.add(k); per.append([t])
            per = per[:int(it["tracks"])] or [tracks[:3]]
        else:
            per = [tracks[:3]]
        for tlist in per:
            aud = tr = None
            for j, t in enumerate(tlist):
                try:
                    aud, tr = digs.get_audio(t, False, WORK, 700 + len(slides) * 10 + j), t
                    break
                except Exception as e:
                    digs.log("audio fail", t.get("u"), e)
            if aud is None:
                continue
            if "track_name" in it and not it.get("tracks"):
                tr = dict(tr, n=it["track_name"] or feat["t"], named=True)
            c = {"key": digs.gkey(feat), "arr": arr, "feat": feat, "shop": feat["shop"], "fam": digs.family(feat.get("g")),
                 "strict": True, "tracks": tracks, "score": 0, "track": tr, "cover": cov, "audio": aud}
            R = digs.prepare(c, fx)
            start, _ = digs.pick_start(aud)
            start = max(0.0, min(start, len(aud) / SR - seg_s - 0.5))
            out = os.path.join(WORK, "slide-%02d.mp4" % (len(slides) + 1))
            fresh_slide(R, cov, aud, start, seg_s, it.get("note", ""), out, style=want.get("style"))
            lab = R["l"] if R["l"] and not re.search(r"\.(com|co\.uk|net|fr|de|nl)$", R["l"], re.I) else ""
            slides.append({"key": c["key"], "video": os.path.basename(out), "a": R["a"], "t": R["t"], "l": lab, "shop": R["shop_full"],
                           "track": R["tname"], "pre": R["pre"], "genre": R["genre"], "cover_w": cov.width})
            digs.log("slide", len(slides), R["a"], "–", R["t"], "|", R["tname"], "|", R["shop_full"], "| cover", cov.width)
    if not slides:
        raise SystemExit("no slides")
    open(os.path.join(WORK, "caption.txt"), "w", encoding="utf-8").write(
        "\n".join("%d. %s – %s · %s" % (i, s["a"], s["t"], s["shop"]) for i, s in enumerate(slides, 1)) + "\n")
    res = {"name": want.get("name", "pick"), "date": data["updated"], "slides": slides}
    json.dump(res, open(os.path.join(WORK, "carousel.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(res, genre="pick-" + res["name"])))

def main():
    if os.environ.get("CAROUSEL_PICK") == "1":
        return main_pick()
    want = json.load(open(os.path.join(ROOT, "tools", "genre_carousel.json"), encoding="utf-8"))
    if want.get("mode") == "fresh":
        return main_fresh(want)
    genre, days, N = want.get("genre", "House"), int(want.get("days", 7)), int(want.get("n", 8))
    data = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))
    fx = data.get("fx", {})
    d1 = dt.date.fromisoformat(data["updated"])
    d0 = d1 - dt.timedelta(days=days - 1)
    G = {}
    for s in data["shops"]:
        for it in s.get("items") or []:
            G.setdefault(digs.gkey(it), []).append(dict(it, shop=s["shop"], cur=s.get("cur", "€"), country=s.get("country", "")))
    cands = []
    for k, arr in G.items():
        first = min(x.get("first_seen") or "9999" for x in arr)
        if not (d0.isoformat() <= first <= d1.isoformat()):
            continue
        if not any(gmatch(x, genre) for x in arr):
            continue
        tracks = digs.playable(arr)
        if not tracks:
            continue
        cands.append((len({x["shop"] for x in arr}), first, k, arr, tracks))
    cands.sort(key=lambda c: (-c[0], c[1]), reverse=False)
    digs.log(len(cands), "candidates", genre, d0, d1)
    slides, used = [], []
    for nshop, first, k, arr, tracks in cands:
        if len(slides) == N:
            break
        feat = next(x for x in arr if (x.get("first_seen") or "9999") == first)
        if any(digs.norm(feat["a"]) == digs.norm(u) for u in used):      # one record per artist
            continue
        try:
            cov = best_cover(arr)
            if cov is None or min(cov.size) < 300:   # user 08.12.26: 300 px is enough (was 450)
                digs.log("skip small cover", k)
                continue
            aud = tr = None
            for j, t in enumerate(tracks[:3]):
                try:
                    aud, tr = digs.get_audio(t, False, WORK, 900 + len(slides) * 10 + j), t
                    break
                except Exception as e:
                    digs.log("audio fail", t.get("u"), e)
            if aud is None:
                continue
            c = {"key": k, "arr": arr, "feat": feat, "shop": feat["shop"], "fam": digs.family(feat.get("g")),
                 "strict": True, "tracks": tracks, "score": 0, "track": tr, "cover": cov, "audio": aud}
            R = digs.prepare(c, fx)
            start, _ = digs.pick_start(aud)
            out = os.path.join(WORK, "slide-%02d.mp4" % (len(slides) + 1))
            render_slide(R, cov, aud, max(0.0, start), out)
            slides.append({"video": out, "a": R["a"], "t": R["t"], "l": R["l"], "shop": R["shop_full"], "track": R["tname"]})
            used.append(feat["a"])
            digs.log("slide", len(slides), R["a"], "–", R["t"], "|", R["shop_full"], "| cover", cov.width)
        except Exception as e:
            digs.log("fail", k, e)
    if not slides:
        raise SystemExit("no slides")
    title = os.path.join(WORK, "slide-00.jpg")
    title_image(genre, len(slides), d0, d1, title)
    tag = "#" + re.sub(r"[^a-z0-9]", "", genre.lower())
    lines = ["%s – new this week 👇" % genre, "🔊 Sound on, swipe through.", ""]
    for i, s in enumerate(slides, 1):
        lines.append("%d. %s – %s (%s) · %s" % (i, s["a"], s["t"], s["l"], s["shop"]) if s["l"] else "%d. %s – %s · %s" % (i, s["a"], s["t"], s["shop"]))
    lines += ["", "Previews + price comparison for all of them: monthlyvinyl.net (link in bio)", "",
              "%s %svinyl #newvinyl #vinylrelease #recordshop #vinyldj #nowspinning" % (tag, tag)]
    cap = os.path.join(WORK, "caption.txt")
    open(cap, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(json.dumps({"title": title, "slides": slides, "caption": cap, "genre": genre}))

if __name__ == "__main__":
    main()
