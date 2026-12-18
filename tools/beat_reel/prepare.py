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
        ml = float(main @ np.array([0.2126, 0.7152, 0.0722]))
        lt = px[lum >= np.percentile(lum, 95)].mean(0)
        bg = dark if ml >= 0.35 else lt
        bl = float(bg @ np.array([0.2126, 0.7152, 0.0722]))
        if abs(ml - bl) < 0.25:                   # too close: plain black or white behind the main colour
            bg = np.zeros(3) if ml >= 0.5 else np.ones(3)
        return {"bg": hex_(bg), "fg": hex_(main), "mono": bool(mono), "colors": "main"}
    return {"bg": hex_(dark), "fg": hex_(light), "mono": bool(mono)}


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
    json.dump(meta, open(os.path.join(work, "meta.json"), "w"), ensure_ascii=False)
    print(json.dumps({"name": req["name"], "duration": total, "segments": info, "cover_px": sq,
                      "bg": meta["bg"], "fg": meta["fg"], "mono": meta["mono"], "shape": meta["shape"]}))


if __name__ == "__main__":
    main()
