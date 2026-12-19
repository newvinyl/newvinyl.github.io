"""Beat reel design 5 (user 19.12.26): every reel is built from what is on the cover and from how the track moves.

1. look at the cover: which colours, which elements (letters, words, shapes, planes), is it typographic, graphic or a
   photo, is it symmetric, round, diagonal, striped -> analysis + one sprite per element (unchanged cover pixels)
2. listen to the track: tempo, how strong and clear the kick is -> feel (step, bounce, sway, float) and a kick envelope
   (the stronger the kick, the more movement)
3. plan: a sequence of scenes, each a way of playing with the cover's elements, chosen for this cover and this track,
   never the same order twice (history.json), and better over time (performance.json: Instagram insights per reel)

Used by prepare.py; render.js plays the plan.
"""
import hashlib
import json
import os
import random

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, "history.json")
PERF = os.path.join(HERE, "performance.json")

A = 512        # analysis size
S = 1024       # sprite size (cover side)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


# --------------------------------------------------------------------------------------------------- cover
def _shape_class(w, h, fill):
    asp = w / max(h, 1)
    if asp > 5 or asp < 0.2:
        return "line"
    if fill > 0.9:
        return "rect"
    if 0.72 < fill < 0.86 and 0.8 < asp < 1.25:
        return "circle"
    if 0.4 < fill < 0.62:
        return "tri"
    return "free"


def _rows(cands):
    """Letters: components of similar height on one baseline, close together, same colour (>= 3, or 2 big ones
    with holes / open forms). Returns list of lists of components (words)."""
    rows = []
    for c in sorted(cands, key=lambda c: (c["y0"] + c["y1"]) / 2):
        for r in rows:
            hm = float(np.median([m["h"] for m in r]))
            y0, y1 = min(m["y0"] for m in r), max(m["y1"] for m in r)
            ov = min(c["y1"], y1) - max(c["y0"], y0)
            if c["ci"] == r[0]["ci"] and ov >= 0.5 * min(c["h"], hm) and 0.4 < c["h"] / hm < 2.5:
                r.append(c)
                break
        else:
            rows.append([c])
    words = []
    for r in rows:
        r.sort(key=lambda c: c["x0"])
        hm = float(np.median([m["h"] for m in r]))
        cur = [r[0]]
        for c in r[1:]:
            if c["x0"] - max(m["x1"] for m in cur) > 1.2 * hm:
                words.append(cur)
                cur = [c]
            else:
                cur.append(c)
        words.append(cur)
    out = []
    for w in words:
        if len(w) >= 3 or (len(w) == 2 and all(m["fill"] < 0.7 for m in w) and min(m["h"] for m in w) > 0.06 * A):
            out.append(w)
    return out


def analyze_cover(im, pal_hex, work):
    """Elements and character of the cover. Writes sprites/<id>.png (RGBA, the cover's own pixels)."""
    a = np.asarray(im.convert("RGB").resize((A, A), Image.LANCZOS), float) / 255
    big = np.asarray(im.convert("RGB").resize((S, S), Image.LANCZOS), np.uint8)
    pal = np.array([rgb(h) for h in pal_hex])
    d = ((a[:, :, None, :] - pal[None, None]) ** 2).sum(-1)
    lab, err = d.argmin(-1), np.sqrt(d.min(-1))
    b = A // 32
    border = np.concatenate([lab[:b].ravel(), lab[-b:].ravel(), lab[:, :b].ravel(), lab[:, -b:].ravel()])
    bgi = int(np.bincount(border, minlength=len(pal)).argmax())

    comps, labels = [], {}
    for i in range(len(pal)):
        if i == bgi:
            continue
        m = lab == i
        L, n = ndi.label(m)
        labels[i] = L
        if not n:
            continue
        areas = ndi.sum(m, L, range(1, n + 1))
        for j, sl in enumerate(ndi.find_objects(L)):
            ar = float(areas[j])
            y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
            w, h = x1 - x0, y1 - y0
            # thin letters (I, l, 1) are small but tall: keep them; specks of noise are dropped
            if ar < 0.0004 * A * A and not (ar >= 0.0001 * A * A and max(w, h) >= 0.025 * A):
                continue
            comps.append({"ci": i, "lab": j + 1, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "w": w, "h": h,
                          "area": ar, "fill": ar / (w * h)})
    for c in comps:
        c["cls"] = _shape_class(c["w"], c["h"], c["fill"])

    cands = [c for c in comps if c["h"] < 0.2 * A and c["area"] < 0.03 * A * A and not (c["cls"] in ("rect", "line") and c["fill"] > 0.9)]
    words = _rows(cands)
    in_text = {id(c) for w in words for c in w}
    fg = sum(c["area"] for c in comps) or 1.0
    text_area = sum(c["area"] for c in comps if id(c) in in_text)

    # character of the cover
    err_m = float(err.mean())
    photo = float(np.clip((err_m - 0.07) / 0.08, 0, 1))
    typo = float(np.clip(text_area / fg * 1.6 + 0.08 * min(len(words), 4), 0, 1)) * (1 - 0.6 * photo)
    graphic = float(np.clip(1 - typo, 0, 1)) * (1 - photo)
    tot = typo + graphic + photo or 1
    style = {"typo": round(typo / tot, 3), "graphic": round(graphic / tot, 3), "photo": round(photo / tot, 3)}
    g = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).convert("L"), float)
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) % 180)[mag > 20]
    diag = float(((np.abs(ang - 45) < 12) | (np.abs(ang - 135) < 12)).mean()) if len(ang) else 0.0
    sym = float(1 - np.abs(a - a[:, ::-1]).mean() / 0.25)
    prof = (lab != bgi).mean(1) - (lab != bgi).mean()
    sp = np.abs(np.fft.rfft(prof))[3:60]
    stripes = float(sp.max() / (sp.mean() + 1e-6) / 10) if len(sp) else 0.0
    circles = sum(1 for c in comps if c["cls"] == "circle")
    feats = {"diag": round(diag, 3), "sym": round(float(np.clip(sym, 0, 1)), 3), "stripes": round(min(stripes, 1.5), 3),
             "circles": circles, "words": len(words), "shapes": 0, "letters": len(in_text), "err": round(err_m, 4)}

    # sprites: the cover's own pixels, cut along the element's mask
    sd = os.path.join(work, "sprites")
    os.makedirs(sd, exist_ok=True)
    els = []

    def save(kind, mask512, extra=None, rect=None):
        k = len(els)
        if rect is not None:
            x0, y0, x1, y1 = rect
            alpha = np.full((y1 - y0, x1 - x0), 255, np.uint8)
        else:
            mk = Image.fromarray((mask512 * 255).astype(np.uint8)).resize((S, S), Image.NEAREST)
            mk = ndi.binary_dilation(np.asarray(mk) > 0, iterations=2)
            ys, xs = np.where(mk)
            if not len(ys):
                return None
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            alpha = np.asarray(Image.fromarray((mk[y0:y1, x0:x1] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)))
        rgba = np.dstack([big[y0:y1, x0:x1], alpha])
        Image.fromarray(rgba, "RGBA").save(os.path.join(sd, "%d.png" % k))
        e = {"id": k, "kind": kind, "f": "%d.png" % k, "cx": (x0 + x1) / 2 / S, "cy": (y0 + y1) / 2 / S,
             "w": (x1 - x0) / S, "h": (y1 - y0) / S}
        e.update(extra or {})
        els.append(e)
        return k

    for wi, w in enumerate(sorted(words, key=lambda w: (min(c["y0"] for c in w), min(c["x0"] for c in w)))[:24]):
        mask = np.zeros((A, A), bool)
        for c in w:
            mask |= labels[c["ci"]] == c["lab"]
        rid = save("row", mask, {"ci": w[0]["ci"], "n": len(w), "row": wi})
        for li, c in enumerate(w):
            if sum(1 for e in els if e["kind"] == "letter") >= 120:
                break
            save("letter", labels[c["ci"]] == c["lab"], {"ci": c["ci"], "row": wi, "pos": li, "parent": rid})
    shapes = [c for c in comps if id(c) not in in_text]
    shapes.sort(key=lambda c: -c["area"])
    for c in shapes[:30]:
        save("shape", labels[c["ci"]] == c["lab"], {"ci": c["ci"], "cls": c["cls"], "area": round(c["area"] / A / A, 4)})
    feats["shapes"] = len(shapes[:30])
    n = 4
    for r in range(n):
        for q in range(n):
            save("tile", None, {"r": r, "q": q}, rect=(q * S // n, r * S // n, (q + 1) * S // n, (r + 1) * S // n))
    for r in range(8):
        save("slice", None, {"r": r}, rect=(0, r * S // 8, S, (r + 1) * S // 8))
    # salient spots (edge energy), for zooms into details
    e = ndi.uniform_filter(mag, A // 8)
    spots = []
    for _ in range(6):
        y, x = np.unravel_index(np.argmax(e), e.shape)
        spots.append([round(x / A, 3), round(y / A, 3)])
        e[max(0, y - A // 6):y + A // 6, max(0, x - A // 6):x + A // 6] = 0
    return {"style": style, "feats": feats, "bg": pal_hex[bgi], "bgi": bgi, "elements": els, "spots": spots}


# --------------------------------------------------------------------------------------------------- music
def analyze_music(wav, sr, dur, beats, fps=30):
    """Feel of the track (user 19.12.26): hasty steps on the beat do not suit every track - some want rocking (bounce),
    swaying or just floating. The stronger the kick, the more movement.
    kick = how hard the low end hits (onset peaks of the 35-130 Hz band in dB, and its swing between hits);
    periodic = the hits fall on the beat grid (four to the floor) or are broken (electro, breaks).
    Returns feel, kick strength (0..1) and a per-frame kick envelope (0..1) for the render."""
    n2, hop = 1024, max(1, sr // 100)
    fr = np.fft.rfftfreq(n2, 1 / sr)
    lo = (fr >= 35) & (fr < 130)
    e = []
    for c in range(0, max(1, len(wav) - n2), hop):
        sp = np.abs(np.fft.rfft(wav[c:c + n2] * np.hanning(n2))) ** 2
        e.append(sp[lo].sum())
    le = 10 * np.log10(np.array(e) + 1e-9)
    on = np.maximum(0, np.diff(le, prepend=le[0]))
    top = float(np.sort(on)[-max(1, int(len(on) * 0.05)):].mean())
    swing = float(np.percentile(le, 90) - np.percentile(le, 30))
    f = on - on.mean()
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    ac = ac / (ac[0] + 1e-9)
    bpm = 60 / (np.diff(beats).mean() if len(beats) > 2 else 0.5)
    L = 100 * 60 / bpm
    pk = lambda x: float(ac[max(0, int(x) - 2):int(x) + 3].max()) if int(x) + 3 < len(ac) else 0.0
    periodic = max(pk(L), pk(2 * L), pk(4 * L))
    kick = float(np.clip(0.6 * np.clip((top - 3) / 8, 0, 1) + 0.4 * np.clip((swing - 8) / 10, 0, 1), 0, 1))
    if kick < 0.2:
        feel = "float"
    elif kick < 0.35 or bpm < 95:
        feel = "sway"
    elif kick >= 0.55 and periodic >= 0.45:
        feel = "step"
    else:
        feel = "bounce"
    # envelope per video frame: fast attack, decay over ~0.3 s
    ref = np.percentile(on, 97) + 1e-9
    env, v = [], 0.0
    for k in range(int(round(dur * fps))):
        i = int(k / fps * 100)
        x = float(np.clip(on[max(0, i - 1):i + 3].max() / ref, 0, 1)) if i < len(on) else 0.0
        v = max(x, v * 0.86)
        env.append(round(v, 3))
    return {"feel": feel, "kick": round(kick, 3), "top_db": round(top, 1), "swing_db": round(swing, 1),
            "periodic": round(periodic, 2), "bpm": round(float(bpm), 1), "kenv": env}


# --------------------------------------------------------------------------------------------------- plan
# move: (families, params). Families: which covers it reads well; any = every cover.
MOVES = {
    "zoom_detail": ("any", {"z": (1.6, 3.0), "every": [2, 4]}),
    "rotate_field": ("any", {"step": [45, 90], "every": [1, 2, 4], "z": (1.0, 1.5), "dir": [1, -1]}),
    "rows_slide": ("typo", {"mode": ["swing", "conveyor"], "amp": (0.15, 0.45), "per": [2, 4, 8], "speed": (0.06, 0.18), "flip": [1, -1]}),
    "letters_grid": ("typo", {"cols": [3, 4, 5, 6], "shift": [1, 2, 3], "colorize": [0, 1]}),
    "word_stack": ("typo", {"pick": [0, 1, 2], "gap": (1.0, 1.35), "mirror": [0, 1], "speed": [0.5, 1.0]}),
    "letter_pop": ("typo", {"m": [2, 3, 4], "pop": (0.4, 1.0), "z": (1.0, 1.5)}),
    "color_cycle": ("typo graphic", {"z": (1.0, 1.8), "fx": (0.3, 0.7), "fy": (0.3, 0.7)}),
    "explode": ("graphic typo", {"amp": (0.15, 0.5), "spin": (0, 90), "cyc": [4, 8]}),
    "tile": ("graphic", {"cols": [2, 3, 4, 5], "rot": [45, 90], "pick": [0, 1, 2, 3]}),
    "orbit": ("graphic", {"step": [11.25, 22.5, 45], "dir": [1, -1], "spread": (0.0, 0.4)}),
    "scale_seq": ("graphic", {"grow": (1.4, 2.6), "n": [3, 5, 8]}),
    "echo": ("graphic typo", {"n": [2, 3, 4], "ang": (0, 360), "step": (0.03, 0.08)}),
    "mirror": ("graphic photo", {"s": (0.45, 0.6), "step": [45, 90]}),
    "tile_shuffle": ("photo", {}),
    "slices": ("photo graphic", {"amp": (0.05, 0.25), "per": [2, 4], "ph": (0.3, 1.5)}),
    "mosaic": ("photo", {"gap": (0.05, 0.2), "rot": [90, 180]}),
}


def _available(m, cv):
    E = cv["elements"]
    n = lambda k: sum(1 for e in E if e["kind"] == k)
    sh = [e for e in E if e["kind"] == "shape" and 0.002 < e.get("area", 0) < 0.5]
    need = {"rows_slide": n("row") >= 1, "word_stack": n("row") >= 1, "letters_grid": n("letter") >= 4,
            "letter_pop": n("letter") >= 3, "tile": len(sh) >= 1, "orbit": n("shape") + n("letter") >= 2,
            "explode": n("shape") + n("letter") >= 2, "scale_seq": n("shape") >= 2, "echo": n("shape") + n("letter") >= 1,
            "color_cycle": n("shape") + n("letter") >= 1}
    return need.get(m, True)


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def learned_weights(hist, perf):
    """Moves of reels that were watched longer and more often get a little more weight (Instagram insights in
    performance.json, filled by the daily run). Needs at least 3 measured reels; shrunk towards 1 with few data."""
    rows = [(h, perf[h["name"]]) for h in hist if h["name"] in perf and h.get("scenes")]
    if len(rows) < 3:
        return {}
    v = np.log1p([p.get("views", 0) for _, p in rows])
    w = np.array([p.get("avg_watch_ms", 0) for _, p in rows], float)
    z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
    sc = (z(v) + z(w)) / 2
    acc = {}
    for (h, _), s in zip(rows, sc):
        for m in {x["move"] for x in h["scenes"]}:
            acc.setdefault(m, []).append(s)
    out = {}
    for m, xs in acc.items():
        shrink = len(xs) / (len(xs) + 2)
        out[m] = float(np.clip(np.exp(0.4 * np.mean(xs) * shrink), 0.6, 1.8))
    return out


def _params(rnd, spec):
    P = {}
    for k, v in spec.items():
        P[k] = rnd.choice(v) if isinstance(v, list) else round(rnd.uniform(*v), 3)
    return P


def plan(cv, mu, name, key, nbeats):
    hist = [h for h in _load(HIST, []) if h.get("name") != name]
    perf = _load(PERF, {})
    lw = learned_weights(hist, perf)
    seed = int(hashlib.sha1(name.encode()).hexdigest()[:8], 16)
    rnd = random.Random(seed)
    recent = hist[-4:]
    used_recent = {}
    for h in recent:
        for s in h.get("scenes", []):
            used_recent[s["move"]] = used_recent.get(s["move"], 0) + 1
    st, f = cv["style"], cv["feats"]

    def weight(m, used):
        fam, _ = MOVES[m]
        if not _available(m, cv):
            return 0.0
        w = 0.35 if fam == "any" else max(st.get(x, 0) for x in fam.split())
        w *= lw.get(m, 1.0) * 0.55 ** used_recent.get(m, 0) * (0.12 if m in used else 1.0)
        if m == "mirror":
            w *= 1 + f["sym"]
        if m in ("orbit", "rotate_field") and f["circles"]:
            w *= 1.4
        if m == "rotate_field":
            w *= 1 + f["diag"] * 2
        if m == "slices":
            w *= 1 + f["stripes"]
        # calm tracks: big jumps (tile shuffles, pops) less, gliding moves more
        if mu["feel"] in ("float", "sway") and m in ("tile_shuffle", "letter_pop", "scale_seq", "letters_grid"):
            w *= 0.5
        if mu["feel"] in ("float", "sway") and m in ("rows_slide", "orbit", "zoom_detail", "echo", "slices"):
            w *= 1.4
        return w

    feels = {"float": ["float"], "sway": ["sway", "float", "sway"], "bounce": ["bounce", "sway", "bounce"],
             "step": ["step", "bounce", "step"]}[mu["feel"]]
    seen_seqs = {tuple(s["move"] for s in h.get("scenes", [])[1:5]) for h in hist}
    for attempt in range(20):                      # never the same order as an earlier reel
      scenes, used, b, last = [{"move": "hold", "beats": 4, "P": {}, "feel": mu["feel"]}], set(), 4, "hold"
      while b < nbeats:
        ms = [m for m in MOVES if m != last and weight(m, used) > 0]
        ws = [weight(m, used) for m in ms]
        m = rnd.choices(ms, ws)[0]
        last = m
        used.add(m)
        L = 16 if (mu["feel"] in ("float", "sway") and rnd.random() < 0.5) or rnd.random() < 0.2 else 8
        P = _params(rnd, MOVES[m][1])
        P["seed"] = rnd.randrange(1 << 30)
        P["bg"] = rnd.randrange(4)
        scenes.append({"move": m, "beats": L, "P": P, "feel": rnd.choice(feels)})
        b += L
      if tuple(s["move"] for s in scenes[1:5]) not in seen_seqs:
        break
    entry = {"name": name, "key": key, "style": st, "feel": mu["feel"], "kick": mu["kick"],
             "scenes": [{"move": s["move"], "beats": s["beats"], "feel": s["feel"]} for s in scenes]}
    all_h = _load(HIST, [])
    all_h = [h for h in all_h if h.get("name") != name] + [entry]
    json.dump(all_h[-200:], open(HIST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return scenes
