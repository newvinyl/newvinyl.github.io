"""Beat reel (user 17.12.26): fetch cover and preview, find the beat, write the work dir for render.js.

Usage: python3 tools/beat_reel/prepare.py <workdir> <index>
Reads reel <index> of tools/beat_reel/request.json {"reels": [...]}, each:
  {"name": release asset name, "key": "artist|title" (as in releases.json, lower case), "shop": "Yoyaku",
   "cover": optional hi-res URL of the same picture, "colors": "main" = graphics in the cover's main colour (18.12.26),
   "segments": [{"audio": preview URL, "start": seconds into the preview, "dur": seconds}, ...]}
One segment = one track; each is measured for its own beat, cuts build up per track.
Artist, title, label line and shop come from releases.json (shop spelling, nothing invented).
"""
import io
import json
import os
import subprocess
import sys
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def find_release(key, shop):
    data = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))
    for s in data["shops"]:
        if s["shop"] != shop:
            continue
        for it in s.get("items") or []:
            if (it["a"] + "|" + it["t"]).lower().strip() == key:
                return it
    raise SystemExit("release not found: %s at %s" % (key, shop))


def beats_and_bands(wav, sr, dur):
    hop, n = 256, 1024
    win = np.hanning(n)
    frames = np.array([wav[i:i + n] * win for i in range(0, len(wav) - n, hop)])
    S = np.abs(np.fft.rfft(frames, axis=1))
    flux = np.maximum(0, np.diff(np.log1p(S), axis=0)).sum(1)
    f = flux - flux.mean()
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    lags = np.arange(len(ac)) * hop / sr
    m = (lags > 60 / 180) & (lags < 60 / 80)
    per = float(lags[m][np.argmax(ac[m])])
    # Dance music sits at 100-140 bpm; the autocorrelation often peaks at 3/2 or 1/2 of the beat (18.12.26: Jovonn
    # read as 82 bpm instead of 123). Prefer a clear peak inside 100-140 bpm.
    m2 = (lags > 60 / 140) & (lags < 60 / 100)
    if m2.any() and ac[m2].max() >= 0.6 * ac[m].max():
        per = float(lags[m2][np.argmax(ac[m2])])
    best = None
    for off in np.arange(0, per, 0.005):
        idx = (np.arange(off, dur, per) * sr / hop).astype(int)
        idx = idx[idx < len(flux)]
        sc = flux[idx].sum()
        if best is None or sc > best[0]:
            best = (sc, float(off))
    beats = [round(float(b), 3) for b in np.arange(best[1], dur, per)]
    return 60 / per, beats


def bands_for(wav, sr, dur):
    """16 log bands per video frame (30 fps), normalised per band."""
    fps, n2 = 30, 2048
    edges = np.geomspace(40, 12000, 17)
    fr = np.fft.rfftfreq(n2, 1 / sr)
    out = []
    for k in range(int(round(dur * fps))):
        c = int(k / fps * sr)
        seg = wav[max(0, c - n2 // 2):c + n2 // 2]
        if len(seg) < n2:
            seg = np.pad(seg, (0, n2 - len(seg)))
        sp = np.abs(np.fft.rfft(seg * np.hanning(n2)))
        out.append([float(np.log1p(sp[(fr >= edges[i]) & (fr < edges[i + 1])].mean() * 20)) for i in range(16)])
    a = np.array(out)
    a = (a - a.min(0)) / (a.max(0) - a.min(0) + 1e-9)
    return np.round(a, 3).tolist()


def palette(im, mode=None):
    """Colours from the cover (user 17.12.26): background = its dark tone, graphics = its light tone, or its strongest
    colour when the cover is colourful. mono = the cover is (nearly) black and white."""
    a = np.asarray(im.convert("RGB").resize((120, 120)), float) / 255
    px = a.reshape(-1, 3)
    mx, mn = px.max(1), px.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    lum = px @ np.array([0.2126, 0.7152, 0.0722])
    hex_ = lambda c: "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in np.clip(c, 0, 1))
    dark = px[lum <= np.percentile(lum, 15)].mean(0)
    mono = float(np.percentile(sat, 80)) < 0.18
    if mono:
        light = px[lum >= np.percentile(lum, 95)].mean(0)
    else:
        strong = px[(sat >= np.percentile(sat, 85)) & (lum > 0.25)]
        light = strong.mean(0) if len(strong) else px[lum >= np.percentile(lum, 95)].mean(0)
    if mode == "main":
        # User 18.12.26: the animation has the cover's main colour = the most frequent colour (coarse 4-bit-per-channel
        # bins, averaged inside the winning bin). Background = the cover's dark tone, or its light tone when the main
        # colour is itself dark, so the graphics always stand off.
        c = a[12:108, 12:108].reshape(-1, 3)      # inner 80 %: a white shop border or shadow is no cover colour
        q = np.floor(c * 7.999).astype(int)
        code = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
        win = np.bincount(code, minlength=512).argmax()
        main = c[code == win].mean(0)
        L = np.array([0.2126, 0.7152, 0.0722])
        ml = float(main @ L)
        # Background (user 18.12.26: never white): the next cover colour by area that is not near-white and clearly
        # differs from the main colour (Nu Groove: black sleeve, mint label -> black graphics on mint).
        counts = np.bincount(code, minlength=512)
        bg = None
        for need in (0.25, 0.0):                  # a real colour first, anti-aliased greys only when there is none
          if bg is not None:
            break
          for b_ in np.argsort(-counts):
              if counts[b_] < 0.004 * len(code):
                  break
              if b_ == win:
                  continue
              col = c[code == b_].mean(0)
              mx_, mn_ = col.max(), col.min()
              sat_ = (mx_ - mn_) / max(mx_, 1e-6)
              if sat_ < need or (float(col @ L) > 0.85 and sat_ < 0.15):
                  continue
              if abs(float(col @ L) - ml) >= 0.25 and np.linalg.norm(col - main) > 0.35:
                  bg = col
                  break
        if bg is None:                            # no usable second colour: a deep tone of the main colour, or near-black
            bg = main * 0.35 if ml >= 0.45 else np.array([0.08, 0.08, 0.08])
            if abs(float(bg @ L) - ml) < 0.25:
                bg = np.array([0.08, 0.08, 0.08]) if ml >= 0.4 else np.array([0.45, 0.45, 0.45])
        return {"bg": hex_(bg), "fg": hex_(main), "mono": bool(mono), "colors": "main"}
    return {"bg": hex_(dark), "fg": hex_(light), "mono": bool(mono)}


def cut_out(im):
    """User 18.12.26: cut the cover out of the shop picture - no white border, no drop shadow, the artwork itself stays
    unchanged. The border is the colour of the four corners; covers are square, a shadow only lengthens one side, so the
    square is anchored at the top left of the content box. Nothing is cut when no clear border exists."""
    a = np.asarray(im.convert("RGB"), float)
    h, w = a.shape[:2]
    k = max(4, min(h, w) // 50)
    corners = np.concatenate([a[:k, :k].reshape(-1, 3), a[:k, -k:].reshape(-1, 3), a[-k:, :k].reshape(-1, 3), a[-k:, -k:].reshape(-1, 3)])
    if corners.std(0).max() > 12:
        return im
    diff = np.linalg.norm(a - np.median(corners, 0), axis=2) > 60
    rows, cols = diff.mean(1), diff.mean(0)
    ry = np.where(rows > 0.5 * rows.max())[0]
    cx = np.where(cols > 0.5 * cols.max())[0]
    if not len(ry) or not len(cx):
        return im
    y0, y1, x0, x1 = ry[0], ry[-1] + 1, cx[0], cx[-1] + 1
    # the real edge of the sleeve: the sharpest step in mean colour within the outer 8 % (drops shadow and seams)
    def edge(lines, from_end):
        n = len(lines)
        band = max(3, int(n * 0.08))
        mean = lines.mean(1)
        idx = range(n - band, n - 1) if from_end else range(0, band)
        best, at = 0, None
        for i in idx:
            j = np.linalg.norm(mean[i + 1] - mean[i])
            if j > best:
                best, at = j, i
        if best < 25 or at is None:
            return n if from_end else 0
        return at + 1 if not from_end else at + 1
    box = a[y0:y1, x0:x1]
    t, b_ = edge(box, False), edge(box, True)
    l_, r_ = edge(box.transpose(1, 0, 2), False), edge(box.transpose(1, 0, 2), True)
    y0, y1, x0, x1 = y0 + t, y0 + b_, x0 + l_, x0 + r_
    side = min(y1 - y0, x1 - x0)
    if side < 0.5 * min(h, w) or side > 0.985 * min(h, w):
        return im
    m = max(1, side // 200)                    # a hair inside, no light seam
    return im.crop((x0 + m, y0 + m, x0 + side - m, y0 + side - m))


def cover_palette(im, k=None):
    """The cover's own colours (user 19.12.26: the animation is built from the cover's elements): the most frequent
    clearly different colours of the cut-out cover (coarse bins, anti-aliased in-between tones merged away).
    3 colours, a 4th when it holds a clear share. Sorted by area, largest first."""
    a = np.asarray(im.convert("RGB").resize((300, 300), Image.NEAREST), float).reshape(-1, 3) / 255
    q = np.floor(a * 7.999).astype(int)
    code = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
    cnt = np.bincount(code, minlength=512)
    cols, shares = [], []
    for b in np.argsort(-cnt):
        if cnt[b] < 0.01 * len(a):
            break
        col = a[code == b].mean(0)
        if all(np.linalg.norm(col - c) > 0.3 for c in cols):
            cols.append(col); shares.append(cnt[b] / len(a))
        if len(cols) == (k or 4):
            break
    if len(cols) == 4 and shares[3] < 0.04:
        cols = cols[:3]
    while len(cols) < 2:
        cols.append(1 - cols[0])
    hex_ = lambda v: "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in np.clip(v, 0, 1))
    return [hex_(v) for v in cols]

def shape_of(im):
    """'round' when the picture is a disc (record/label photo): the four corners share one colour that is almost absent
    inside the inscribed circle. Otherwise 'square' (user 18.12.26: angular cover = only angular graphics)."""
    a = np.asarray(im.convert("RGB").resize((100, 100)), float)
    yy, xx = np.mgrid[0:100, 0:100]
    r = np.hypot(xx - 49.5, yy - 49.5) / 100
    corners = np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3), a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)])
    if corners.std(0).max() > 18:
        return "square"
    cc = corners.mean(0)
    near = np.linalg.norm(a - cc, axis=2) < 30
    inside, outside = near[r < 0.43].mean(), near[r > 0.53].mean()
    th = np.arctan2(yy - 49.5, xx - 49.5)
    ring = (r > 0.36) & (r < 0.5)
    fa = near[ring & (np.abs(np.sin(2 * th)) < 0.38)].mean()     # towards the edge midpoints
    fd = near[ring & (np.abs(np.cos(2 * th)) < 0.38)].mean()     # towards the corners
    if abs(fa - fd) > 0.3:                                       # a framed square, not a disc
        return "square"
    return "round" if inside < 0.12 and outside > 0.85 else "square"


L = ["none+tile", "bars+row", "rings+hero", "grid+column", "none+tile5", "stripes+strips", "frame+hero", "disc+cross",
     "none+diag", "bars+strips", "rings+row", "grid+cross", "stripes+diag", "none+tile5", "bars+column", "disc+strips"]


def slots(beats, off, dur, last, li):
    """One segment (one track). User 17.12.26: a cut on every beat from start to end, the same pace throughout.
    No build-up, no climax, no landing: the reel is no story, it simply stops when the time is up, like the preview
    (otherwise we would falsify the track). li = layout counter across segments."""
    out = [[round(off, 4), "disc+hero", 0]]
    for b in beats[1:]:
        if b >= dur:
            break
        out.append([round(off + b, 4), L[li % len(L)], 0])
        li += 1
    return out, li


def main():
    work, idx = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
    os.makedirs(work, exist_ok=True)
    req = json.load(open(os.path.join(ROOT, "tools", "beat_reel", "request.json"), encoding="utf-8"))["reels"][idx]
    it = find_release(req["key"], req["shop"])
    cover_url = req.get("cover") or it["cover"]
    im = Image.open(io.BytesIO(fetch(cover_url))).convert("RGB")
    sq = min(im.size)
    im = im.crop(((im.width - sq) // 2, (im.height - sq) // 2, (im.width + sq) // 2, (im.height + sq) // 2))
    if req.get("cut", True):
        im = cut_out(im)
        sq = min(im.size)
    if sq < 300:
        raise SystemExit("cover too small: %d px" % sq)
    im.save(os.path.join(work, "cover.png"))
    import wave
    segs = req.get("segments") or [{"audio": next(t["u"] for t in it["tr"] if t.get("u")), "start": 0, "dur": 10}]
    total = sum(float(g["dur"]) for g in segs)
    all_slots, li, off, wavs, parts, info = [], 0, 0.0, [], [], []
    for n, g in enumerate(segs):
        mp3 = os.path.join(work, "p%d.mp3" % n)
        open(mp3, "wb").write(fetch(g["audio"]))
        d, st = float(g["dur"]), float(g.get("start") or 0)
        wv, m4 = os.path.join(work, "a%d.wav" % n), os.path.join(work, "a%d.wav" % n).replace(".wav", "_s.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(st), "-t", str(d), "-i", mp3, "-ac", "1", "-ar", "22050", wv], check=True)
        fade_out = 0.04   # no fade-out: the track simply stops (user 17.12.26)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(st), "-t", str(d), "-i", mp3, "-ac", "2", "-ar", "44100",
                        "-af", "afade=t=in:d=0.03,afade=t=out:st=%.2f:d=%.2f" % (d - fade_out, fade_out), m4], check=True)
        parts.append(m4)
        w = wave.open(wv)
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        x = np.pad(x, (0, max(0, int(d * sr) - len(x))))[:int(d * sr)]
        bpm, beats = beats_and_bands(x, sr, d)
        sl, li = slots(beats, off, d, n == len(segs) - 1, li)
        all_slots += sl
        wavs.append(x)
        info.append({"audio": g["audio"], "bpm": round(bpm, 1), "beats": len(beats)})
        off += d
    lst = os.path.join(work, "parts.txt")
    open(lst, "w").write("".join("file '%s'\n" % p for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "aac", "-b:a", "192k",
                    os.path.join(work, "audio.m4a")], check=True)
    bands = bands_for(np.concatenate(wavs), sr, total)
    json.dump({"bpm": info[0]["bpm"], "beats": [0, 0.5]}, open(os.path.join(work, "beats.json"), "w"))
    json.dump(bands, open(os.path.join(work, "bands.json"), "w"))
    meta = {"duration": total, "artistFull": it["a"], "title": it["t"], "label": it.get("l") or "", "shop": req["shop"],
            "slots": all_slots}
    meta.update(palette(im, req.get("colors")))
    meta["shape"] = req.get("shape") or shape_of(im)
    meta["pal"] = req.get("pal") or cover_palette(im)
    # design 5 (user 19.12.26): read the cover and the track, then plan this reel's own sequence
    import analyze
    meta["cover_info"] = analyze.analyze_cover(im, meta["pal"], work)
    beat_times = [s_[0] for s_ in all_slots]
    meta["music"] = analyze.analyze_music(np.concatenate(wavs), sr, total, beat_times)
    if req.get("feel"):
        meta["music"]["feel"] = req["feel"]
    meta["plan"] = analyze.plan(meta["cover_info"], meta["music"], req["name"], req["key"], len(beat_times))
    json.dump(meta, open(os.path.join(work, "meta.json"), "w"), ensure_ascii=False)
    print(json.dumps({"name": req["name"], "duration": total, "segments": info, "cover_px": sq,
                      "bg": meta["bg"], "fg": meta["fg"], "mono": meta["mono"], "shape": meta["shape"],
                      "style": meta["cover_info"]["style"], "feats": meta["cover_info"]["feats"],
                      "feel": meta["music"]["feel"], "kick": meta["music"]["kick"],
                      "plan": [(p["move"], p["beats"], p["feel"]) for p in meta["plan"]]}))


if __name__ == "__main__":
    main()
