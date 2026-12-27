#!/usr/bin/env python3
"""Today's Digs + Reel – picks 3 new releases from releases.json for the feed video
("Sorte 2": 3 x 15 s previews with crossfades, 41 s) and one other release for a 45 s Reel
("Sorte 1"), renders both (1080x1920, H.264/AAC) with tools/reelfx.py (full-width cover,
background built from the cover itself – its structure, colours, geometry and style – details of the
cover slowly coming to life, then the cover melting into the background; see tools/coverlife.py)
and writes the hidden page /92h6fy/ with both videos and captions.

Rules (from the user):
- 3 releases, each must have a real mp3 preview (music in the video).
- Priority 1: three different shops (the shop where the release is new today).
- Priority 2: different genres. Price is not decisive.
- Never repeat releases that were already featured (history.json / posted.json).
- Layout and caption follow the "Today's Digs 02.10.26" post.

Usage: python3 tools/digs.py [--date YYYY-MM-DD] [--force] [--offline]
Outputs: <WORK>/digs_<yymmdd>.mp4 + poster jpg, 92h6fy/index.html, caption.txt,
history.json. Uploading the video is done by the workflow.
"""
import argparse, datetime as dt, html, io, itertools, json, math, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reelfx
import coverlife
from group_keys import group_key as site_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = "92h6fy"
OUT = os.path.join(ROOT, SLUG)
REPO = "newvinyl/newvinyl.github.io"
RELEASE_TAG = "digs"

W, H, FPS, DUR, SR, SY = 1080, 1920, 30, 21, 44100, 285
BG, ACC, WH, GR, RULE = (15, 15, 15), (255, 214, 10), (255, 255, 255), (154, 154, 154), (46, 46, 46)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36"
SHORT = {"Redeye Records": "Redeye", "Juno Records": "Juno", "OYE Records": "OYE"}
CUR = {"€": "EUR", "£": "GBP", "$": "USD", "CHF": "CHF", "zł": "PLN"}
# preferred cover sources (bigger first), preferred named-track sources
COVER_RANK = ["Vinyl Underground", "Phonica", "Yoyaku", "Kompakt", "Rush Hour", "Juno Records", "Decks.de", "Redeye Records", "Hardwax", "Clone"]

# ---------------------------------------------------------------- helpers
def log(*a):
    print(*a, file=sys.stderr, flush=True)

def norm(s):
    return (s or "").lower().strip()

def gkey(it):
    return norm(it.get("a")) + "|" + norm(it.get("t"))

def labkey(it):
    """label for the 'three different labels' rule (user, 04.12.26: twice Nu Groove in one digs makes no sense)"""
    l = re.sub(r"[^a-z0-9]+", " ", norm(it.get("l")))
    l = re.sub(r"\b(records?|recordings?|music|label|ltd|us|uk|france)\b", " ", l)
    return " ".join(l.split())

LOOSE_LABELS = False     # set by main() when the filters had to be relaxed (user 25.12.26)

def labels_distinct(combo):
    if LOOSE_LABELS:
        return True
    ls = [labkey(c["feat"]) for c in combo]
    ls = [l for l in ls if l]
    return len(ls) == len(set(ls))

def short(shop):
    return SHORT.get(shop, shop)

def family(g):
    g = norm(g)
    if any(x in g for x in ("ambient", "downtempo", "balearic")):
        return "Ambient"
    if any(x in g for x in ("disco", "italo", "edit", "cosmic")):
        return "Disco"
    if any(x in g for x in ("electro", "breakbeat")):
        return "Electro"
    if "techno" in g:
        return "Techno"
    if any(x in g for x in ("house", "minimal")):
        return "House"
    return g.title() or "Electronic"

def genre_label(g):
    g = (g or "").split("·")[0]
    first = g.split("/")[0].strip()
    return (first or "Electronic").upper()

def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Referer": urllib.parse.urljoin(url, "/")})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def font_path(bold):
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")     # bundled: no apt needed for the type
    cands = ([os.path.join(here, "texgyreheros-bold.otf"), "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-bold.otf",
              "/usr/share/fonts/opentype/tex-gyre/texgyreheros-bold.otf",
              "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else
             [os.path.join(here, "texgyreheros-regular.otf"), "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreheros-regular.otf",
              "/usr/share/fonts/opentype/tex-gyre/texgyreheros-regular.otf",
              "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
              "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for p in cands:
        if os.path.exists(p):
            return p
    raise SystemExit("no font found")

FB, FR = font_path(True), font_path(False)
FSYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# Typo wie die Website seit 01.12.26: bold=True Archivo Black (Artist, Logo, Überschriften), bold=False Hanken Grotesk
# (Label, Meta, Track), "title" Libre Baskerville Italic (Titel), "body" Libre Baskerville, "strong" Hanken Grotesk Bold (Shop, Kicker).
_FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
ROLE = {True: "ArchivoBlack-Regular.ttf", False: "HankenGrotesk-Medium.ttf", "title": "LibreBaskerville-Italic.ttf",
        "body": "LibreBaskerville-Regular.ttf", "strong": "HankenGrotesk-Bold.ttf"}
def role_path(bold):
    p = os.path.join(_FD, ROLE.get(bold, ROLE[True]))
    return p if os.path.exists(p) else (FR if bold is False else FB)
_fc = {}
def F(size, bold=True, sym=False):
    k = (size, bold, sym)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FSYM if sym and os.path.exists(FSYM) else role_path(bold), size)
    return _fc[k]

# ---------------------------------------------------------------- selection
def load_seen(skip_day=None):
    seen = set()
    for name in ("history.json", "posted.json"):
        p = os.path.join(OUT, name)
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            for e in d if isinstance(d, list) else d.get("days", []):
                if skip_day and e.get("date") == skip_day:
                    continue
                for k in e.get("keys", []):
                    seen.add(k)
                for r in (e.get("reels") or []) + ([e["reel"]] if e.get("reel") else []):
                    seen.add(r.get("key"))
    return seen

def playable(arr):
    """Tracks with a direct mp3, named ones first, one list per release."""
    out, names = [], set()
    for x in arr:
        for t in x.get("tr") or []:
            u = t.get("u")
            if not u:
                continue
            n = (t.get("n") or "").strip()
            out.append({"n": n, "u": u, "shop": x["shop"], "named": bool(n) and n.lower() != "preview"})
    out.sort(key=lambda t: (not t["named"],))
    return out

_RB = None
def rights_blocked(x):
    """True if Sony Music holds the rights (tools/rights_block.json): Instagram blocks such Reels in 9 regions."""
    global _RB
    if _RB is None:
        try:
            d = json.load(open(os.path.join(ROOT, "tools", "rights_block.json"), encoding="utf-8"))
        except Exception as e:
            log("rights_block.json unreadable", e); d = {}
        pat = lambda xs: re.compile(r"(?<![\w])(" + "|".join(re.escape(v) for v in xs) + r")(?![\w])", re.I) if xs else None
        _RB = (pat(d.get("labels")), {v.lower() for v in d.get("artists", [])}, [t.lower() for t in d.get("titles", [])])
    lab, arts, titles = _RB
    a, l, t = (x.get("a") or "").strip(), x.get("l") or "", (x.get("t") or "")
    if lab and lab.search(l):
        return True
    names = {n.strip().lower() for n in re.split(r"\s*(?:/|,|&| feat\.? | ft\.? | vs\.? | and | x )\s*", a, flags=re.I) if n.strip()}
    if a.lower() in arts or names & arts:
        return True
    k = (a + "|" + t).lower()
    return any(k.startswith(v) for v in titles)

# Major-label catalogue albums (Portishead – Dummy on Go! Beat, Tricky – Maxinquaye on 4th & Broadway/UMC, 06.12.26):
# well-known reissues of big records are no DJ records; user rule 06.12.26, see tools/daily_update.md step 5.
MAJOR_CATALOGUE = {"umc", "universal", "universal music", "ume", "go! beat", "4th & broadway", "polydor", "island",
                   "island records", "virgin", "parlophone", "parlophone records ltd.", "emi", "rhino", "rhino us",
                   "warner", "warner us", "warner music", "atlantic", "mercury", "decca", "london records", "capitol",
                   "capitol us", "demon", "demon music group", "music on vinyl", "a&m", "chrysalis", "wea", "elektra"}

def big_reissue(x):
    """True for an LP on a major-label catalogue: never for Today's Digs (needs a human look)."""
    labs = {p.strip().lower() for p in re_split_lab(x.get("l") or "")}
    return bool(labs & MAJOR_CATALOGUE) and "lp" in (x.get("f") or "").lower()

def re_split_lab(l):
    return re.split(r"\s*[,/]\s*", l)

# Stufen der Lockerung (Nutzer 25.12.26: «Falls alle durch die Filter fallen, lockern wir die Filter entsprechend»).
# Nie gelockert: Sony, Second-hand, Hörprobe, schon gepostet.
LOOSEN = [
    (0, False, False, "strict"),
    (0, True, False, "same label allowed twice"),
    (3, True, False, "first seen in another shop up to 3 days ago"),
    (14, True, False, "first seen in another shop up to 14 days ago"),
    (14, True, True, "reissues of major catalogue LPs allowed"),
]

def candidates(data, day, seen, window=0, allow_reissue=False):
    lo = (dt.date.fromisoformat(day) - dt.timedelta(days=window)).isoformat()
    yday = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    G = {}
    for s in data["shops"]:
        for it in s.get("items") or []:
            x = dict(it, shop=s["shop"], cur=s.get("cur", "€"), country=s.get("country", ""))
            G.setdefault(site_key(it), []).append(x)                   # same grouping as the website
    cands = []
    for _sk, arr in G.items():
        k = gkey(arr[0])
        if any(gkey(x) in seen for x in arr):
            continue
        if any(re.search(r"\b(used|second[ -]hand|2nd hand)\b", (x.get("t") or "") + " " + (x.get("g") or ""), re.I) for x in arr):
            continue                                                          # second-hand copies are no new release
        if any(rights_blocked(x) for x in arr):
            log("rights block (Sony)", k)
            continue                                                          # Sony rights: Reel blocked in 9 regions
        if not allow_reissue and any(big_reissue(x) for x in arr):
            log("big reissue (major catalogue LP)", k)
            continue                                                          # user rule 06.12.26
        # Gleiche Regel wie «Fresh today» auf der Website: zählt nur, wenn die Platte
        # heute zum ersten Mal in IRGENDEINEM Shop auftaucht (frühestes first_seen)
        first = min((x.get("first_seen") or (x.get("m", "0000-00") + "-01")) for x in arr)
        if first > day or first < lo:
            continue
        new_here = [x for x in arr if x.get("first_seen") == day]
        if not new_here:
            continue
        tr = playable(arr)
        if not tr:
            continue
        strict = not any(x.get("first_seen") and x["first_seen"] < yday for x in arr)
        shops_with_price = len({x["shop"] for x in arr if x.get("p") is not None})
        for x in new_here:
            score = (2.0 if strict else 0.0) + 0.35 * min(shops_with_price, 4) + (0.4 if tr[0]["named"] else 0)
            score += 0.3 if any(y["shop"] in COVER_RANK[:3] for y in arr) else 0
            cands.append({"key": k, "arr": arr, "feat": x, "shop": x["shop"], "fam": family(x.get("g")),
                          "strict": strict, "tracks": tr, "score": score})
    cands.sort(key=lambda c: -c["score"])
    return cands

# ---------------------------------------------------------------- faces
# Instagram belohnt Gesichter: Covers mit Gesicht zuerst, dann Covers mit Menschen.
_cv = None
def _cvlib():
    global _cv
    if _cv is None:
        try:
            import cv2
            d = cv2.data.haarcascades
            _cv = (cv2, cv2.CascadeClassifier(d + "haarcascade_frontalface_default.xml"),
                   cv2.CascadeClassifier(d + "haarcascade_profileface.xml"),
                   cv2.CascadeClassifier(d + "haarcascade_upperbody.xml"))
            hog = cv2.HOGDescriptor(); hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
            _cv = _cv + (hog,)
        except Exception as e:
            log("opencv unavailable, no face check", e)
            _cv = False
    return _cv

def vis_level(im):
    """2 = face, 1 = person, 0 = neither."""
    lib = _cvlib()
    if not lib:
        return 0
    cv2, front, prof, upper, hog = lib
    g = np.array(im.convert("L").resize((400, 400)))
    g = cv2.equalizeHist(g)
    ms = (34, 34)
    if len(front.detectMultiScale(g, 1.1, 7, minSize=ms)) or len(prof.detectMultiScale(g, 1.1, 8, minSize=ms)) \
            or len(prof.detectMultiScale(cv2.flip(g, 1), 1.1, 8, minSize=ms)):
        return 2
    rects, w = hog.detectMultiScale(np.array(im.convert("RGB").resize((400, 400))), winStride=(8, 8), scale=1.05)
    if any(float(x) > 0.8 for x in np.ravel(w)) or len(upper.detectMultiScale(g, 1.1, 6, minSize=(80, 80))):
        return 1
    return 0

def rate_covers(cands, offline, limit=50):
    """Load covers of the best candidates once and mark faces/people (c['vis'])."""
    for n, c in enumerate(cands[:limit]):
        if "vis" in c:
            continue
        try:
            if "cover" not in c:
                c["cover"] = get_cover_strict(c, offline, 500 + n)
            c["vis"] = 0 if offline else vis_level(c["cover"])
            c["art"] = c["cover"].info.get("art", 0.0)
        except Exception as e:
            log("cover check fail", c["key"], e)
            c["vis"] = 0
        if c["vis"]:
            log("cover", "face" if c["vis"] == 2 else "person", c["key"])
    for c in cands:
        c.setdefault("vis", 0)
        c.setdefault("art", -9.0)

def no_ambient_first(combo):
    """Rule (user, 16.11.26): the first digs record is never Ambient – too quiet, viewers swipe away.
    House/Techno (then any other non-ambient family) goes first."""
    if not combo or combo[0]["fam"] != "Ambient":
        return combo
    rank = {"House": 0, "Techno": 0}
    alt = sorted([c for c in combo if c["fam"] != "Ambient"], key=lambda c: rank.get(c["fam"], 1))
    if not alt:
        return combo
    first = alt[0]
    return [first] + [c for c in combo if c is not first]

def known_first(combo):
    """Test (user, 25.11.26): the record with the best-known artist opens the video – Instagram followers of the artist
    from tools/artist_instagram.json. Never an Ambient record (rule above); unknown artists count as 0."""
    if not combo:
        return combo
    try:
        import ig_handles as ih
        def fol(c):
            best = 0
            for nme in ih.artists(c["feat"]["a"]):
                d, k = ih.db(), ih._n(nme)
                v = d.get(k) or d.get(ih.SUFFIX.sub("", k))
                if isinstance(v, dict) and v.get("handle"):
                    best = max(best, int(v.get("followers") or 0))
            return best
        ok = [c for c in combo if c["fam"] != "Ambient"]
        if not ok:
            return combo
        top = max(ok, key=fol)
        if fol(top) > (fol(combo[0]) if combo[0]["fam"] != "Ambient" else -1) and top is not combo[0]:
            log("known first:", top["feat"]["a"], fol(top))
            return [top] + [c for c in combo if c is not top]
    except Exception as e:
        log("known_first failed", e)
    return combo

def choose(cands, banned, n=3):
    # back to the one-view design of 04.12.26 (user 08.12.26): best-known taggable artist first, never Ambient first
    return known_first(no_ambient_first(_choose(cands, banned, n)))

def _choose(cands, banned, n=3):
    pool = [c for c in cands if c["key"] not in banned][:45]
    if n > 3:                                   # bigger digs (user wish): greedy, combinations would explode
        out = []
        while len(out) < n:
            taken = {c["key"] for c in out} | {norm(c["feat"]["a"]) for c in out} | {gkey(c["feat"]) for c in out}
            rest = [c for c in pool if c["key"] not in taken and norm(c["feat"]["a"]) not in taken and gkey(c["feat"]) not in taken
                    and labels_distinct(out + [c])]
            if not rest:
                return None
            fams, shops = {c["fam"] for c in out}, {c["shop"] for c in out}
            out.append(max(rest, key=lambda c: (c["fam"] not in fams, c["shop"] not in shops, c.get("vis", 0), c["score"])))
        return out
    best, bk = None, None
    for combo in itertools.combinations(pool, 3):
        if len({c["key"] for c in combo}) < 3 or not labels_distinct(combo):
            continue
        k = (len({c["fam"] for c in combo}), sum(c.get("vis", 0) for c in combo),
             len({c["shop"] for c in combo}), sum(c["score"] for c in combo))
        if bk is None or k > bk:
            best, bk = combo, k
    return list(best) if best else None

# ---------------------------------------------------------------- media
def cover_urls(arr):
    urls = []
    for shop in COVER_RANK:
        for x in arr:
            u = x.get("cover")
            if x["shop"] != shop or not u:
                continue
            if shop == "Yoyaku":
                urls.append(re.sub(r"-\d+x\d+(\.\w+)$", r"\1", u))
            if shop == "Redeye Records":
                urls.append(re.sub(r"-2\.jpg$", "-1.jpg", u))
            if shop == "Clone":
                urls.append(u.replace("/artwork/small/", "/artwork/large/"))
            urls.append(u)
    return list(dict.fromkeys(urls))

COVER_MIN = 300          # px (user 08.12.26: rules relaxed again, 300 px is enough; was 500 / 300)

def _ov_urls(key):
    try:
        return json.load(open(os.path.join(ROOT, "tools", "cover_override.json"), encoding="utf-8")).get(key) or []
    except Exception:
        return []

def get_cover_strict(c, offline, seed):
    """Cover for the digs. Since 08.12.26 (user: relax the rules) the sharpest picture of the same record is fine:
    the named shop's own picture if big enough, else a hand-found hi-res copy from tools/cover_override.json, else the
    best picture of any other shop that has the record. Never a photo of the record itself (it would spin)."""
    if offline:
        return get_cover(c["arr"], offline, seed)
    own = [x for x in c["arr"] if x["shop"] == c["shop"]] or c["arr"][:1]
    cands = []
    try:
        cands.append(get_cover(own, offline, seed))
    except Exception as e:
        log("own cover fail", c["key"], e)
    if not cands or min(cands[0].size) < COVER_MIN:
        for u in _ov_urls(c["key"]):
            try:
                hi = Image.open(io.BytesIO(fetch(u))).convert("RGB")
            except Exception as e:
                log("override fail", u, e); continue
            sq = min(hi.size); l, t = (hi.width - sq) // 2, (hi.height - sq) // 2
            hi = hi.crop((l, t, l + sq, t + sq)); hi.info["src"] = u
            cands.append(hi)
        others = [x for x in c["arr"] if x["shop"] != c["shop"]]
        if others:
            try:
                cands.append(get_cover(others, offline, seed + 1))
            except Exception as e:
                log("other shops cover fail", c["key"], e)
    # user 11.12.26: records without a printed cover (shop photo shows the record/label) are allowed again;
    # a real cover still wins when there is one; records never spin in the digs (user 11.12.26)
    if not cands:
        raise RuntimeError("no cover")
    real = [im for im in cands if coverlife.record_disc(im) is None]
    im = max(real or cands, key=lambda im: min(im.size))
    if min(im.size) < COVER_MIN:
        raise RuntimeError("cover too small (%d px, %s)" % (min(im.size), im.info.get("src")))
    return im

def get_cover(arr, offline, seed):
    if offline:
        rng = np.random.default_rng(seed)
        a = (rng.random((8, 8, 3)) * 255).astype("uint8")
        return Image.fromarray(a).resize((600, 600), Image.NEAREST)
    # look at the cover of every shop that has the release and take the best version:
    # real artwork beats a photo of the vinyl label, a blank sleeve or a small image;
    # mockups on a plain background are cropped to the artwork
    best, bk = None, None
    for shop in COVER_RANK + sorted({x["shop"] for x in arr} - set(COVER_RANK)):
        for x in arr:
            if x["shop"] != shop or not x.get("cover"):
                continue
            for u in cover_urls([x]) or [x["cover"]]:   # bigger variant first, then the original
                try:
                    im = Image.open(io.BytesIO(fetch(u))).convert("RGB")
                except Exception as e:
                    log("cover fail", u, e)
                    continue
                im = coverlife.autocrop(im)
                s = min(im.size)  # centre-crop square
                l, t = (im.width - s) // 2, (im.height - s) // 2
                im = im.crop((l, t, l + s, t + s))
                art, why = coverlife.artwork_score(im)
                k = (art, min(im.width, 900))
                if bk is None or k > bk:
                    best, bk = im, k
                    best.info.update(art=art, why=why, src=u)
                break
    if best is None:
        raise RuntimeError("no cover")
    return best

def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).copy()

def get_audio(track, offline, work, seed):
    if offline:
        t = np.arange(SR * 60) / SR
        env = np.where(t > 20, 1.0, 0.35)
        x = (np.sin(2 * np.pi * (110 + seed * 40) * t) * 0.3 + np.sin(2 * np.pi * 2 * t) ** 8 * 0.4) * env
        return np.stack([x, x], 1).astype("float32")
    p = os.path.join(work, "a_%d.mp3" % seed)
    u = track["u"]
    if "dropbox.com/" in u:                     # share links (www.dropbox.com …&dl=0) serve an HTML page, not the mp3
        u = re.sub(r"//(www\.)?dropbox\.com/", "//dl.dropbox.com/", u)
        u = re.sub(r"([?&])dl=0\b", r"\1dl=1", u)
    open(p, "wb").write(fetch(u, timeout=90))
    a = decode(p)
    if len(a) < SR * 10:
        raise RuntimeError("audio too short")
    return a

def pick_start(a):
    """Start a little before the biggest energy rise (RMS per 0.5 s)."""
    hop = SR // 2
    m = a.mean(1)
    rms = np.array([np.sqrt(np.mean(m[i:i + hop] ** 2)) for i in range(0, len(m) - hop, hop)])
    dur = len(m) / SR
    best, bt = -1, min(30.0, max(0.0, dur - 12))
    for i in range(12, len(rms) - 8):          # t from 6 s
        t = i / 2
        if t > dur - 10:
            break
        rise = rms[i:i + 4].mean() - rms[i - 4:i].mean()
        if rise > best:
            best, bt = rise, t
    return max(0.0, bt - 1.5), rms

def seg(a, start, length):
    i, n = int(start * SR), int(length * SR)
    s = a[i:i + n]
    if len(s) < n:
        s = np.concatenate([s, np.zeros((n - len(s), 2), "float32")])
    r = np.sqrt(np.mean(s ** 2)) + 1e-6
    return s * min(4.0, 0.14 / r)              # loudness match

def fade(s, fin, fout):
    n = len(s)
    g = np.ones(n, "float32")
    a, b = int(fin * SR), int(fout * SR)
    if a: g[:a] = np.linspace(0, 1, a)
    if b: g[n - b:] = np.linspace(1, 0, b)
    return s * g[:, None]

def build_mix(picks):
    mix = np.zeros((SR * DUR, 2), "float32")
    plan = [(0, 9.1, 1.2, 0.15, -3.0), (9, 6.1, 0.1, 0.15, 0.0), (15, 6.0, 0.1, 1.5, 0.0)]
    for p, (at, ln, fi, fo, pre) in zip(picks, plan):
        st = max(0.0, p["start"] + pre)
        s = fade(seg(p["audio"], st, ln), fi, fo)
        i = int(at * SR)
        mix[i:i + len(s)] += s[:len(mix) - i]
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix *= 0.97 / peak
    return mix

# ---------------------------------------------------------------- drawing
def fit(d, text, size, bold, maxw):
    while size > 18 and d.textlength(text, font=F(size, bold)) > maxw:
        size -= 2
    return F(size, bold)

def txt(d, xy, text, size, col, bold=True, anchor="ls", maxw=888):
    f = fit(d, text, size, bold, maxw)
    d.text(xy, text, font=f, fill=col, anchor=anchor)
    return d.textlength(text, font=f)

def paste_cover(img, cov, x, y, s, z=1.0):
    d = int(round(s * z))
    c = cov.resize((d, d), Image.LANCZOS) if z != 1.0 else cov.resize((s, s), Image.LANCZOS)
    off = (d - s) // 2
    img.paste(c.crop((off, off, off + s, off + s)) if d != s else c, (x, y))

def draw_title(img, picks, date_s, t):
    d = ImageDraw.Draw(img)
    y0 = SY
    txt(d, (96, y0 + 230), "Today's Digs", 112, WH)
    txt(d, (96, y0 + 390), date_s, 150, ACC)
    for i, p in enumerate(picks):
        a = min(1, max(0, (t - 0.35 - i * 0.45) / 0.55))
        a = 1 - (1 - a) ** 3
        if a <= 0:
            continue
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        x, y = 96 + i * 299, y0 + 470 + int((1 - a) * 30)
        layer.paste(p["thumb"], (x, y))
        txt(ld, (x, y + 340), p["genre"], 28, ACC, maxw=290)
        txt(ld, (x, y + 382), p["a"], 32, WH, maxw=290)
        txt(ld, (x, y + 420), p["t"], 29, GR, bold=False, maxw=290)
        if a < 1:
            al = layer.getchannel("A").point(lambda v: int(v * a))
            layer.putalpha(al)
        img.paste(layer, (0, 0), layer)
    a = min(1, max(0, (t - 1.6) / 0.5))
    if a > 0:
        col = lambda c: tuple(int(BG[k] + (c[k] - BG[k]) * a) for k in range(3))
        txt(d, (96, y0 + 1200), "Previews & price comparison", 40, col(GR), bold=False)
        txt(d, (96, y0 + 1262), "monthlyvinyl.net", 48, col(ACC))

def draw_slide(img, p, i, date_s, t, lev):
    d = ImageDraw.Draw(img)
    y0 = SY
    txt(d, (96, y0 + 92), p["genre"], 34, ACC, maxw=560)
    txt(d, (984, y0 + 92), "%s  ·  %d / 3" % (date_s, i + 1), 32, GR, anchor="rs")
    paste_cover(img, p["cov700"], 230, y0 + 140, 620, 1 + 0.04 * (t / 6))
    txt(d, (96, y0 + 868), p["a"], 66, WH)
    txt(d, (96, y0 + 936), p["t"], 48, WH, bold=False)
    txt(d, (96, y0 + 990), "  ·  ".join(p["meta"]), 30, GR, bold=False)
    d.rectangle([96, y0 + 1030, 984, y0 + 1031], fill=RULE)
    y = y0 + 1092
    multi = len(p["prices"]) > 1
    for j, (shop, label) in enumerate(p["prices"][:3]):
        ch = multi and j == 0
        col = ACC if ch else WH
        w = txt(d, (96, y), shop, 38, col, bold=ch, maxw=420)
        if ch:
            d.text((96 + w + 18, y), "←", font=F(36, True, sym=True), fill=ACC, anchor="ls")
            txt(d, (96 + w + 62, y), "cheapest", 38, ACC, maxw=300)
        txt(d, (984, y), label, 38, col, bold=ch, anchor="rs")
        y += 54
    d.rectangle([96, y0 + 1252, 984, y0 + 1256], fill=RULE)
    d.rectangle([96, y0 + 1252, 96 + int(888 * min(1, t / 6)), y0 + 1256], fill=ACC)
    by = y0 + 1318
    d.polygon([(98, by - 20), (98, by - 1), (114, by - 10)], fill=WH)
    txt(d, (130, by), p["track"], 30, WH, bold=False, maxw=480)
    for b in range(4):
        ph = math.sin(p["frame"] * 0.45 + b * 1.9) * 0.5 + 0.5
        h = 6 + 30 * lev * (0.4 + 0.6 * ph)
        d.rectangle([632 + b * 13, by + 2 - h, 640 + b * 13, by + 2], fill=ACC)
    txt(d, (984, by), "monthlyvinyl.net", 30, ACC, anchor="rs")

def render_frame(f, picks, date_s, levs):
    t = f / FPS
    base = Image.new("RGB", (W, H), BG)
    layers = []
    xf = 0.25
    if t < 3 + xf:
        im = base.copy(); draw_title(im, picks, date_s, t)
        layers.append((im, 1.0 if t < 3 else 1 - (t - 3) / xf))
    for i in range(3):
        s, e = 3 + i * 6, 9 + i * 6
        if s <= t < e + xf:
            a = (t - s) / xf if t < s + xf else 1.0
            if i < 2 and t > e:
                a = 1 - (t - e) / xf
            if i == 2 and t > DUR - 0.4:
                a = min(a, (DUR - t) / 0.4)
            picks[i]["frame"] = f
            im = base.copy(); draw_slide(im, picks[i], i, date_s, t - s, levs[f])
            layers.append((im, max(0.0, min(1.0, a))))
    out = base
    for im, a in layers:
        out = im if a >= 1 else Image.blend(out, im, a)
    return out

def render_video(picks, date_s, mix, path, poster):
    hop = SR // FPS
    m = mix.mean(1)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) for f in range(DUR * FPS)])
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
    for f in range(DUR * FPS):
        im = render_frame(f, picks, date_s, levs)
        if f == int(2.9 * FPS):
            im.convert("RGB").save(poster, quality=88)
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

# ---------------------------------------------------------------- texts
def price_s(x):
    return "%s%.2f" % (x["cur"], x["p"]) if x.get("p") is not None else None

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

def parse_d(d, ref):
    """Shop release-date text -> date, or None (week numbers, 'out now' etc.)."""
    d = (d or "").strip().lower()
    if not d:
        return None
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", d)
    if m:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{2,4})\b", d)
    if m:
        y = int(m[3]); y = y + 2000 if y < 100 else y
        return dt.date(y, int(m[2]), int(m[1]))
    m = re.search(r"\b([a-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)", d) or \
        re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]{3})[a-z]*\.?(?:\s+(20\d\d))?", d)
    if m:
        g = m.groups()
        if g[0].isdigit():
            day_, mon, yr = int(g[0]), g[1], g[2]
        else:
            mon, day_, yr = g[0], int(g[1]), g[2]
        if mon not in MONTHS:
            return None
        mo = MONTHS.index(mon) + 1
        y = int(yr) if yr else ref.year + (1 if mo < ref.month - 6 else 0)
        try:
            return dt.date(y, mo, day_)
        except ValueError:
            return None
    return None

def release_date(x, arr):
    """Release date for the reel (green line): shop date if readable, else the day it first appeared."""
    ref = dt.date.fromisoformat(x.get("first_seen") or dt.date.today().isoformat())
    for y in [x] + arr:
        r = parse_d(y.get("d"), ref)
        if r:
            break
    else:
        r = ref
    return "%d %s %d" % (r.day, MONTHS[r.month - 1].title(), r.year)

def recent_avoid(history, n=3):
    """background engines and cover transformations of the last reels, so the next one looks different"""
    out = set()
    looks = []
    for e in history:
        r = e.get("reel") or {}
        if r.get("look"):
            looks.append(r["look"])
        looks += e.get("looks") or []
        if len(looks) >= n * 2:
            break
    for lk in looks[: n * 2]:
        m = re.search(r"background ([a-z]+)", lk)
        if m: out.add("bg:" + m.group(1))
        m = re.search(r"melt: ([a-z]+)", lk)
        if m: out.add("fx:" + m.group(1))
    return out

def look_seed(*parts):
    return int(hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()[:8], 16)

def reel_rel(p, cover):
    """data for the reel text layer (website look)"""
    return {"shop": p["shop_full"], "cc": p["cc"], "a": p["a"], "track": p["tname"], "date": p["rdate"],
            "label": " · ".join(v for v in [p["l"], p["cat"]] if v) or p["shop_full"], "cover": cover}

def label_cat(l, cat):
    """label followed by the catalogue number (user, 02.12.26): 'Key Vinyl KEY063', 'Base 003'"""
    return " ".join(v for v in [l, cat] if v)

def genre_short(p):
    """first genre of the shop's genre list, e.g. 'Deep House / House' -> 'Deep House'"""
    return (p.get("gfull") or "").split(" · ")[0].split(" / ")[0].strip()

def prepare(c, fx):
    x, arr = c["feat"], c["arr"]
    meta_src = next((y for y in [x] + arr if y.get("l")), x)
    # Phonica shows internal numbers instead of catalog numbers → prefer other shops
    cats = [y.get("cat") for y in [x] + arr if y.get("cat") and not (y["shop"] == "Phonica" and y["cat"].isdigit())]
    cats.sort(key=lambda v: not re.search(r"[A-Za-z]", v))     # a full number (KEY063) beats Hardwax's bare "063"
    cat = re.sub(r"\s+", " ", re.sub(r"\s+vinyl$", "", cats[0], flags=re.I)).strip() if cats else ""
    meta = [v for v in [meta_src.get("l"), cat, x.get("f") or meta_src.get("f")] if v]
    rows, seen_shop = [], set()
    for y in arr:
        if y.get("p") is None or y["shop"] in seen_shop:
            continue
        seen_shop.add(y["shop"])
        chf = y["p"] * fx.get(CUR.get(y["cur"], "EUR"), 1)
        rows.append((chf, short(y["shop"]), price_s(y)))
    rows.sort()
    tr = c["track"]
    tname = tr["n"] if tr["named"] else x["t"]
    return {"tname": tname, "cat": cat, "shop_full": x["shop"], "cc": x.get("country") or "",
            "rdate": release_date(x, arr), "key": c["key"], "a": x["a"], "t": x["t"], "l": meta_src.get("l") or "", "genre": genre_label(x.get("g")),
            "gfull": x.get("g") or "", "meta": meta, "prices": [(r[1], r[2]) for r in rows],
            "shop": short(x["shop"]), "shop_price": price_s(x), "url": x.get("url"),
            "track": tname + " (preview)", "strict": c["strict"], "fmt": x.get("f") or meta_src.get("f") or "",
            "pre": x.get("st") == "pre"}

def tag(s):
    s = re.sub(r"[^a-z0-9]", "", norm(s))
    return "#" + s if 2 < len(s) <= 24 else None

def cap_title(t):
    """title without pressing details like '(Dark Blue Transparent Marbled Vinyl)'"""
    return re.sub(r"\s*\((?=[^)]*\b(vinyl|colou?red|marbled|splatter|transparent|clear)\b)[^)]*\)", "", t or "", flags=re.I).strip() or t

def cap_tags(ps):
    tags = ["#newvinyl"] + [tag(p["genre"]) for p in ps] + ["#monthlyvinyl"]
    out = []
    for t in tags:
        if t and t not in out:
            out.append(t)
    return " ".join(out)

_IG = None
def shop_ig(shop):
    """'@handle' of a listed shop (tools/shop_instagram.json), else the shop name"""
    global _IG
    if _IG is None:
        try:
            _IG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop_instagram.json"), encoding="utf-8"))
        except Exception:
            _IG = {}
    h = _IG.get(shop)
    return "@" + h if h else shop

def where(p):
    return ("Pre-order at %s" if p.get("pre") else "Available at %s") % shop_ig(p["shop_full"])

def _fold(s):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(ch)).lower()

def _norm(s):
    """same as norm() in index.html: group key for one record across shops"""
    s = re.sub(r"\(.*?\)|\[.*?\]", "", _fold(s))
    s = re.sub(r'\b(ep|lp|12"?|2x12"?)\b', "", s)
    return "".join(ch for ch in s if ch.isalnum())

def fresh_count(data, day):
    """number of records under «Fresh today» on monthlyvinyl.net (same grouping as build() in index.html: first
    seen in any shop today, at least one shop with a preview)"""
    G = {}
    for S in data["shops"]:
        for x in S.get("items") or []:
            G.setdefault(x.get("gk") or _norm(x["a"]) + "|" + _norm(x["t"]), []).append(x)
    n = 0
    for arr in G.values():
        first = min(x.get("first_seen") or (x.get("m") or "0000-00") + "-01" for x in arr)
        if first == day and any(t.get("u") for x in arr for t in x.get("tr") or []):
            n += 1
    return n

def caption(picks, date_s):
    """minimal: findable via search (artist, title, label) + the site. Nobody reads captions."""
    nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
    lines = [" · ".join(p["a"] for p in picks), ""]
    for n, p in zip(nums, picks):
        lines.append("%s %s – %s%s" % (n, p["a"], cap_title(p["t"]), " (%s)" % p["l"] if p["l"] else ""))
        lines.append(where(p))
        lines.append("")
    lines += ["monthlyvinyl.net", "", cap_tags(picks)]
    return "\n".join(lines)

# ---------------------------------------------------------------- reel (one release, 45 s)
RDUR = 45

# Brand colour schemes for the reel (site colours: yellow, mint, coral on black). Never the same scheme twice in a row.
GRN, PNK, BLK, YEL = (143, 211, 176), (239, 122, 109), (13, 13, 13), (251, 237, 79)   # mint #8fd3b0, coral #ef7a6d
REEL_V = 23   # bump to re-render today's reel after a design change
DIGS_V = 14   # bump to re-render today's digs video after a design change
# One text colour per reel (type, play button, bars, progress all in that colour).
# Black bg → yellow, mint or coral type (random) · coral, mint or yellow bg → black type (light brand colours need dark type).
SCHEMES = {
    "BK-Y": dict(bg=BLK, text=YEL, rule=RULE),
    "BK-G": dict(bg=BLK, text=GRN, rule=RULE),
    "BK-P": dict(bg=BLK, text=PNK, rule=RULE),
    "PK":   dict(bg=PNK, text=BLK, rule=BLK),
    "GN":   dict(bg=GRN, text=BLK, rule=BLK),
    "YL":   dict(bg=YEL, text=BLK, rule=BLK),
}

def pick_scheme(last):
    import random
    bgs = ["BK", "PK", "GN", "YL"]
    last_bg = (last or "").split("-")[0] if last in SCHEMES else None
    bg = random.choice([b for b in bgs if b != last_bg])
    return random.choice(["BK-Y", "BK-G", "BK-P"]) if bg == "BK" else bg

def draw_reel(img, p, date_s, t, lev, frame):
    """flat layout: black background, one brand colour for all type (yellow, mint or coral)"""
    c = SCHEMES[p["scheme"]]
    col = c["text"]
    d = ImageDraw.Draw(img)
    txt(d, (96, 318), p["kicker"], 34, col, maxw=600)
    if p.get("idx"):
        txt(d, (984, 318), p["idx"], 32, col, anchor="rs")
    img.paste(p["cov880"], (100, 360))                                  # cover stands still (no zoom: it stepped by whole pixels)
    txt(d, (96, 1340), p["a"], 76, col)
    txt(d, (96, 1412), p["t"], 56, col, bold=False)
    txt(d, (96, 1470), "  ·  ".join(p["meta"]), 32, col, bold=False)
    d.rectangle([96, 1539, 984, 1541], fill=c["rule"])
    d.rectangle([96, 1536, 96 + int(888 * min(1, t / RDUR)), 1544], fill=col)
    by = 1612
    d.polygon([(98, by - 22), (98, by - 1), (116, by - 11)], fill=col)
    tw = txt(d, (134, by), p["track"], 32, col, bold=False, maxw=640)
    bx = 134 + int(tw) + 26
    for b in range(5):
        ph = math.sin(frame * 0.45 + b * 1.7) * 0.5 + 0.5
        h = 6 + 32 * lev * (0.4 + 0.6 * ph)
        d.rectangle([bx + b * 14, by + 2 - h, bx + 8 + b * 14, by + 2], fill=col)
    txt(d, (96, 1680), p["shop"], 34, col, maxw=560)
    txt(d, (984, 1680), "monthlyvinyl.net", 34, col, anchor="rs")

def flat_p(R, cover, scheme, kicker, idx=""):
    """text + square cover for the flat layout: label · release date · format · genre (no catalog number)"""
    side = min(cover.size)
    sq = cover.crop(((cover.width - side) // 2, (cover.height - side) // 2, (cover.width + side) // 2, (cover.height + side) // 2))
    g = (R.get("genre") or "").title().replace("Dj", "DJ")
    meta = [v for v in [R.get("l"), R.get("rdate"), R.get("fmt"), g] if v]
    return dict(scheme=scheme, kicker=kicker, idx=idx, cov880=sq.resize((880, 880), Image.LANCZOS), a=R["a"], t=R["t"],
                meta=meta, track=R["tname"], shop=R["shop_full"])

def render_flat(ps, mixes, seg_s, path, poster):
    """one or more releases one after another, seg_s seconds each, flat layout"""
    mix = np.concatenate(mixes)
    peak = np.abs(mix).max()
    if peak > 0.97:
        mix = mix * (0.97 / peak)
    n = int(seg_s * FPS) * len(ps)
    per = int(seg_s * FPS)
    hop = SR // FPS
    m = mix.mean(1)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) if f * hop < len(m) else 0 for f in range(n)])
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
    black = Image.new("RGB", (W, H), (0, 0, 0))
    total = n / FPS
    for f in range(n):
        i, k = divmod(f, per)
        t = k / FPS
        im = Image.new("RGB", (W, H), SCHEMES[ps[i]["scheme"]]["bg"])
        draw_reel(im, ps[i], "", t * RDUR / seg_s, levs[f], f)
        if f == int(1.5 * FPS):
            im.save(poster, quality=88)
        g = f / FPS
        a = min(1.0, g / 0.6, (total - g) / 1.0)
        if a < 1:
            im = Image.blend(black, im, max(0.0, a))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def render_reel(p, date_s, aud, path, poster):
    n = RDUR * FPS
    hop = SR // FPS
    m = aud.mean(1)
    levs = np.array([np.sqrt(np.mean(m[f * hop:(f + 1) * hop] ** 2)) for f in range(n)])
    levs = np.minimum(1, levs / (levs.max() + 1e-9) * 1.15)
    wav = path + ".f32"
    aud.astype("<f4").tofile(wav)
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
           "-b:v", "8M", "-maxrate", "10M", "-bufsize", "16M", "-g", "60", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
           "-movflags", "+faststart", "-shortest", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H), (0, 0, 0))
    for f in range(n):
        t = f / FPS
        im = Image.new("RGB", (W, H), SCHEMES[p["scheme"]]["bg"])
        draw_reel(im, p, date_s, t, levs[f], f)
        if f == int(1.5 * FPS):
            im.save(poster, quality=88)
        a = min(1.0, t / 0.6, (RDUR - t) / 1.0)
        if a < 1:
            im = Image.blend(black, im, max(0.0, a))
        pr.stdin.write(im.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.remove(wav)

def reel_mix(audio, start, length=RDUR):
    have = len(audio) / SR
    if have >= length:
        start = min(start, have - length)                     # longer reels: move the start back so the clip fits
        s = seg(audio, start, length)
    else:                                                     # preview shorter than the reel: loop it with a 2 s crossfade
        x, xf = seg(audio, 0, have), int(2 * SR)
        s = x
        while len(s) < length * SR:
            g = np.linspace(0, 1, xf, dtype="float32")[:, None]
            s = np.concatenate([s[:-xf], s[-xf:] * (1 - g) + x[:xf] * g, x[xf:]])
        s = s[:int(length * SR)]
    s = fade(s, 0.6, 2.0)
    peak = np.abs(s).max()
    return s * (0.97 / peak) if peak > 0.97 else s

PERFECT = 2.0   # artwork score of a cover that is perfect for a reel

def reel_request(day):
    """Optional wish for today's reel, e.g. 92h6fy/reel_request.json = {"date": "2026-10-09", "family": "Techno"}."""
    p = os.path.join(OUT, "reel_request.json")
    try:
        r = json.load(open(p, encoding="utf-8"))
        return r if r.get("date") == day else {}
    except Exception:
        return {}

def pick_reel(cands, digs_keys, digs_fams, offline, work, want_fam=None, want_key=None):
    """Best remaining release with a real preview and a big cover; a different genre family than the digs if possible."""
    pool = [c for c in cands if c["key"] not in digs_keys]
    if want_key and any(c["key"] == want_key for c in cands):
        pool = [c for c in cands if c["key"] == want_key]                  # a release wished for by hand
    # the reel lives from its cover: the best artwork first (no label photos, blank sleeves or tiny images)
    great = [c for c in pool if c.get("art", -9) >= PERFECT]
    if want_fam and any(c["fam"] == want_fam for c in great):
        pool = [c for c in pool if c["fam"] == want_fam]
    pool.sort(key=lambda c: -(c.get("art", -9) + .6 * c.get("vis", 0) + (.3 if c["fam"] not in digs_fams else 0)
                              + .15 * c["score"] + (.1 if c["tracks"][0]["named"] else 0)))
    for c in pool[:8]:
        cv_ = c.get("cover")
        log("reel cand %.2f" % c.get("art", -9), c["key"], c["fam"], "%dpx" % cv_.width if cv_ is not None else "", cv_.info.get("why") if cv_ is not None else "")
    # daily single reel = shape & colour loop (tools/shapeloop.py): among the best 12, graphic covers come first
    import shapeloop
    ranked = []
    for n, c in enumerate(pool[:12]):
        try:
            cov = c.get("cover") or get_cover(c["arr"], offline, 90 + n)
            sl, why = shapeloop.suits(cov)
        except Exception as e:
            log("reel drop", c["key"], e)
            continue
        log("shapeloop %.2f" % sl, c["key"], why)
        ranked.append((sl >= .6, sl if sl >= .6 else 0, -n, dict(c, cover=cov, sl=sl)))
    ranked.sort(key=lambda r: r[:3], reverse=True)
    fallback = None
    for n, (_, _, _, c) in enumerate(ranked):
        try:
            cov = c["cover"]
            aud = tr = None
            for ti, t in enumerate(c["tracks"][:3]):
                try:
                    aud, tr = get_audio(t, offline, work, 900 + n * 10 + ti), t
                    break
                except Exception as e:
                    log("reel audio fail", c["key"], e)
            if aud is None:
                continue
        except Exception as e:
            log("reel drop", c["key"], e)
            continue
        c = dict(c, cover=cov, audio=aud, track=tr)
        if cov.width >= 500 or (c.get("art", -9) >= PERFECT and cov.width >= 400) or len(pool) == 1:
            return c
        fallback = fallback or c
    return fallback

def tracklist(arr):
    out, seen = [], set()
    for x in arr:
        for t in x.get("tr") or []:
            n = (t.get("n") or "").strip()
            if not n or n.lower() in ("preview", "whole ep on youtube") or n.lower() in seen:
                continue
            seen.add(n.lower())
            out.append(("%s %s" % (t.get("s") or "", n)).strip())
    return out[:10]

def reel_caption(p, arr):
    """minimal: artist – title (label), the site, a few tags"""
    head = "%s – %s%s" % (p["a"], cap_title(p["t"]), " (%s)" % p["l"] if p["l"] else "")
    return "\n".join([head, where(p), "", "monthlyvinyl.net", "", cap_tags([p])])

# ---------------------------------------------------------------- page
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="referrer" content="no-referrer">
<title>Today's Digs + Reel</title>
<link rel="icon" href="/favicon-32.png?v=2">
<style>
:root{--bg:#0f0f0f;--fg:#fff;--mut:#9a9a9a;--acc:#ffd60a;--line:#2e2e2e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 "Helvetica Neue",Helvetica,Arial,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:30px;margin:0}h1 span{color:var(--acc)}.sub{color:var(--mut);margin:4px 0 8px}
nav.jump{display:flex;gap:10px;margin:0 0 8px;flex-wrap:wrap}nav.jump a{color:var(--fg);border:1px solid var(--line);border-radius:999px;padding:6px 14px;text-decoration:none;font-size:14px}
section{border-top:4px solid var(--acc);margin-top:30px;padding-top:16px}
section h2.t{font-size:24px;margin:0 0 4px;color:var(--fg);text-transform:none;letter-spacing:0}
.grid{display:grid;grid-template-columns:minmax(0,360px) 1fr;gap:28px;margin-top:14px}@media(max-width:760px){.grid{grid-template-columns:1fr}}
video{width:100%;border-radius:10px;background:#000;display:block}
.btn{display:inline-block;background:var(--acc);color:#000;font-weight:700;padding:12px 18px;border-radius:9px;text-decoration:none;border:0;font-size:15px;cursor:pointer;margin:12px 8px 0 0}
textarea{width:100%;min-height:380px;background:#161616;color:var(--fg);border:1px solid var(--line);border-radius:9px;padding:12px;font:14px/1.5 ui-monospace,Menlo,monospace}
ol{padding-left:20px}li{margin:6px 0}a{color:var(--acc)}.m{color:var(--mut);font-size:14px}
h2{font-size:15px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:26px 0 8px}
.ok{color:var(--acc);font-size:14px;margin-left:6px}
</style></head><body><main>
<h1>Instagram <span>__DATE__</span></h1>
<p class="sub">Generated __GEN__ · not published · both 1080×1920</p>
<nav class="jump"><a href="#digs">Today's Digs · post video</a><a href="#reel">Reel · one release</a></nav>
__SECTIONS__
<h2>Previous days</h2>
<ul class="m">__ARCHIVE__</ul>
</main>
<script>
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{const t=document.getElementById(b.dataset.copy),ok=b.nextElementSibling;
try{await navigator.clipboard.writeText(t.value)}catch(e){t.select();document.execCommand('copy')}
ok.textContent='copied ✓';setTimeout(()=>ok.textContent='',2000)});
</script></body></html>
"""

SECTION = """<section id="__ID__">
<h2 class="t">__TITLE__</h2><p class="m">__SUB__</p>
<div class="grid">
<div>
<video controls playsinline preload="metadata" poster="__POSTER__" src="__VIDEO__"></video>
<a class="btn" href="__VIDEO__" download="__FILE__">⬇ Download video</a>
</div>
<div>
<textarea id="cap-__ID__" readonly>__CAPTION__</textarea>
<button class="btn" data-copy="cap-__ID__">Copy caption</button><span class="ok"></span>
<h2>Release__S__</h2>
<ol>__LIST__</ol>
__NOTE__
</div></div></section>"""

def rel_li(p):
    pr = " · ".join("%s %s" % (s_, v) for s_, v in p["prices"]) or "no price"
    return '<li><b>%s – %s</b> <span class="m">(%s · new at %s)</span><br><span class="m">%s · ▶ %s</span>%s</li>' % (
        html.escape(p["a"]), html.escape(p["t"]), html.escape(p["genre"].title()), html.escape(p["shop"]),
        html.escape(pr), html.escape(p["track"]),
        ' · <a href="%s" target="_blank" rel="noopener">shop</a>' % html.escape(p["url"]) if p.get("url") else "")

def section(sid, title, sub, video, poster, fname, cap, items, note):
    rep = {"__ID__": sid, "__TITLE__": title, "__SUB__": sub, "__VIDEO__": html.escape(video), "__POSTER__": html.escape(poster),
           "__FILE__": fname, "__CAPTION__": html.escape(cap), "__LIST__": "".join(rel_li(p) for p in items),
           "__S__": "s" if len(items) > 1 else "", "__NOTE__": '<p class="m">%s</p>' % html.escape(note) if note else ""}
    out = SECTION
    for k, v in rep.items():
        out = out.replace(k, v)
    return out

def write_page(date_s, sections, history, caps):
    arch = []
    for e in history[1:8]:
        r = e.get("reel") or {}
        arch.append('<li>%s – digs: %s · <a href="%s">video</a>%s</li>' % (
            html.escape(e["date"]), html.escape(" / ".join(e.get("titles", []))), html.escape(e.get("video", "")),
            ' · reel: %s · <a href="%s">video</a>' % (html.escape(r.get("title", "")), html.escape(r.get("video", ""))) if r else ""))
    gen = dt.datetime.now(dt.timezone(dt.timedelta(hours=2))).strftime("%d.%m.%Y %H:%M")
    page = PAGE.replace("__DATE__", date_s).replace("__GEN__", gen).replace("__SECTIONS__", "\n".join(sections)) \
               .replace("__ARCHIVE__", "".join(arch) or "<li>–</li>")
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
    open(os.path.join(OUT, "caption.txt"), "w", encoding="utf-8").write(caps[0] + "\n")
    for j, c in enumerate(caps[1:], 1):
        open(os.path.join(OUT, "caption_reel_%d.txt" % j), "w", encoding="utf-8").write(c + "\n")
    if len(caps) > 1:
        open(os.path.join(OUT, "caption_reel.txt"), "w", encoding="utf-8").write(caps[1] + "\n")

def make_reels(a, cands, fx, digs_keys, digs_fams, history, date_s, ymd, base, n=3):
    """three reels a day (since 27.10.26), each a different release"""
    out, used = [], set(digs_keys)
    for i in range(1, n + 1):
        r = make_reel(a, cands, fx, used, digs_fams, history, date_s, ymd, base, idx=i, want_key=(getattr(a, "want_key", None) if i == 1 else None))
        if not r:
            break
        out.append(r); used.add(r["entry"]["key"])
    return out

def make_reel(a, cands, fx, digs_keys, digs_fams, history, date_s, ymd, base, idx=1, want_key=None):
    rc = pick_reel(cands, digs_keys, digs_fams, a.offline, a.work, want_fam=a.want_fam, want_key=want_key)
    if not rc:
        log("no reel candidate")
        return None
    import random
    R = prepare(rc, fx)
    start, _ = pick_start(rc["audio"])
    aud = reel_mix(rc["audio"], max(0.0, start - 1.0))
    rname = "reel-%s-%d.mp4" % (ymd, idx)
    rpath = os.path.join(a.work, rname)
    rposter = os.path.join(a.work, "reel-%s-%d.jpg" % (ymd, idx))
    # moving cover effects as before; type in the new site look, colour changes every day (yellow, mint, coral)
    sch = ["BK-Y", "BK-G", "BK-P"][dt.date.fromisoformat("20%s-%s-%s" % (ymd[:2], ymd[2:4], ymd[4:])).toordinal() % 3]
    fp = flat_p(R, rc["cover"], sch, "TODAY'S DIG")
    rel = dict(reel_rel(R, rc["cover"]), col=SCHEMES[sch]["text"], kicker=R["shop_full"].upper(), t=R["t"], meta=fp["meta"],
               track=R["tname"], shop=R["shop_full"])
    rcover = os.path.join(a.work, "reel-cover-%s-%d.jpg" % (ymd, idx))   # the clean cover
    rc["cover"].convert("RGB").resize((1080, 1080), Image.LANCZOS).save(rcover, quality=92)
    det = getattr(a, "want_detail", None)
    look = None
    if getattr(a, "want_fx", None) in (None, "shapeloop", "poster"):
        try:
            import poster916                                               # 9:16: the cover's own ground continued, shape & colour loop, yellow type
            sl = rc.get("sl", 0)                                           # graphic covers: shapes move; photos / illustrations: colours only
            motion = 1.0 if sl >= .6 else (0.5 if sl >= .5 else 0.0)
            look = poster916.render(rc["cover"], {"a": R["a"], "t": R["t"], "l": R["l"], "shop": R["shop_full"]}, aud, SR, rpath, rposter,
                                    dur=RDUR, seed=look_seed(ymd, R["key"], "reel", str(REEL_V)), motion=motion)
            det = None
        except Exception as e:
            log("shapeloop failed, falling back:", e)
            look = None
    if look is None and det and getattr(a, "want_key", None) == R["key"]:
        try:
            look = reelfx.reel_detail(rel, aud, det, rpath, rposter, dur=RDUR) + " · type " + sch
        except Exception as e:
            log("detail reel failed, falling back to effects:", e)
            det = None
    else:
        det = None
    if look is None:
        # liquid metal (tools/liquid.py): asked for via reel_request "fx": "liquid", or automatically when the
        # cover suits it (textured / colourful, no big type, no people) and none of the last 2 reels was liquid
        import liquid
        want = getattr(a, "want_fx", None)
        recent = [(e.get("reel") or {}).get("look", "") for e in history[:2]]
        score, why = liquid.suits(rc["cover"])
        log("liquid suitability %.2f (%s)" % (score, why))
        if want == "liquid" or (want is None and score >= .5 and not any("liquid" in lk for lk in recent)):
            try:
                look = liquid.reel_liquid(rel, aud, look_seed(ymd, R["key"], "reel", str(REEL_V)), rpath, rposter, dur=RDUR) + " · type " + sch
            except Exception as e:
                log("liquid reel failed, falling back to effects:", e)
                look = None
    if look is None:
        avoid = recent_avoid(history)
        log("avoid (recent looks):", sorted(avoid))
        look = reelfx.reel_single(rel, aud, look_seed(ymd, R["key"], "reel", str(REEL_V)), rpath, rposter, dur=RDUR,
                                  avoid=avoid, cmode=(getattr(a, "want_fx", None) if getattr(a, "want_fx", None) != "liquid" else None)) + " · type " + sch
    hk = None                                             # text hook removed (26.10.26)
    rcap = reel_caption(R, rc["arr"])
    sec = section("reel%d" % idx, "Reel %d · one release" % idx, "%d s · post as a Reel · look: %s" % (RDUR, look), base + rname,
                  base + os.path.basename(rposter), rname, rcap, [R],
                  "" if R["strict"] else "Note: already listed in another shop before yesterday.")
    log("reel %d" % idx, R["shop"], "|", R["a"], "–", R["t"], "|", R["genre"], "|", look)
    entry = {"key": R["key"], "title": "%s – %s" % (R["a"], R["t"]), "video": base + rname, "look": look, "v": REEL_V,
             "cover": base + os.path.basename(rcover)}
    if hk:
        entry["hook"] = hk
    if det:
        entry["detail"] = json.dumps(det, sort_keys=True)
    return {"files": [rpath, rposter, rcover], "cap": rcap, "section": sec, "entry": entry}

def reel_only(a, data, day, date_s, ymd, history, keep, cands, fx, hist_p):
    base = "https://github.com/%s/releases/download/%s/" % (REPO, RELEASE_TAG)
    cap_p = os.path.join(OUT, "caption.txt")
    cap = open(cap_p, encoding="utf-8").read().rstrip("\n") if os.path.exists(cap_p) else ""
    fams = set()
    G = {}
    for s_ in data["shops"]:
        for it in s_.get("items") or []:
            G.setdefault(gkey(it), it)
    for k in keep.get("keys", []):
        if k in G: fams.add(family(G[k].get("g")))
    # a re-render of the reel on the same day picks a different release than the reel before
    tried = set(keep.get("reel_tried", []))
    for r in keep.get("reels") or ([keep["reel"]] if keep.get("reel") else []):
        if r.get("key"):
            tried.add(r["key"])
    keep["reel_tried"] = sorted(tried)
    rels = make_reels(a, cands, fx, set(keep.get("keys", [])) | tried, fams, [keep] + history, date_s, ymd, base)
    video = keep.get("video", "")
    fname = video.rsplit("/", 1)[-1]
    items = "".join("<li><b>%s</b> <span class=\"m\">(%s)</span></li>" % (html.escape(t), html.escape(s_))
                    for t, s_ in zip(keep.get("titles", []), keep.get("shops", [])))
    digs_sec = section("digs", "Today's Digs · post video", "3 releases · 3 × 10 s · post in the feed", video,
                       video.replace(".mp4", ".jpg"), fname, cap, [], "").replace("<ol></ol>", "<ol>%s</ol>" % items).replace("<h2>Release</h2>", "<h2>Releases</h2>")
    sections, caps, files = [digs_sec], [cap], []
    for j, rel in enumerate(rels):
        sections.insert(j, rel["section"]); caps.append(rel["cap"]); files += rel["files"]
    keep["reels"] = [r["entry"] for r in rels]
    keep["reel"] = rels[0]["entry"] if rels else {"key": "", "title": "(none)", "video": ""}
    history.insert(0, keep)
    write_page(date_s, sections, history, caps)
    json.dump(history[:60], open(hist_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"skip": not files, "video": files[0] if files else "", "poster": files[1] if files else "", "files": files, "date": day}))

# ---------------------------------------------------------------- main
def main():
    global LOOSE_LABELS
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--offline", action="store_true", help="synthetic media, for layout tests")
    ap.add_argument("--work", default=os.environ.get("DIGS_WORK") or tempfile.mkdtemp())
    a = ap.parse_args()
    data_day = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))["updated"]
    a.want_fam = reel_request(a.date or data_day).get("family")
    a.want_fx = reel_request(a.date or data_day).get("fx")
    a.want_key = reel_request(a.date or data_day).get("key")
    a.want_detail = None                                                  # detail animation dropped (22.10.26)
    if a.want_fam:
        log("reel wish:", a.want_fam)
    data = json.load(open(os.path.join(ROOT, "releases.json"), encoding="utf-8"))
    day = a.date or data["updated"]
    date_s = dt.date.fromisoformat(day).strftime("%d.%m.%y")
    ymd = day.replace("-", "")[2:]
    hist_p = os.path.join(OUT, "history.json")
    history = json.load(open(hist_p, encoding="utf-8")) if os.path.exists(hist_p) else []
    dsig = json.dumps(a.want_detail, sort_keys=True) if a.want_detail else None
    if dsig and history and history[0]["date"] == day and (history[0].get("reel") or {}).get("detail") != dsig:
        history[0].setdefault("reel", {})["v"] = -1                       # detail wish for today's reel: render it again
    if not a.force and history and history[0]["date"] == day and (history[0].get("reel") or {}).get("v") == REEL_V \
            and history[0].get("dv") == DIGS_V:
        log("digs + reel for", day, "already done")
        print(json.dumps({"skip": True}))
        return
    keep = None
    if not a.force and history and history[0]["date"] == day and history[0].get("dv") == DIGS_V \
            and (history[0].get("reel") or {}).get("v") != REEL_V:
        keep = history[0]          # digs done earlier today: keep exactly that video, add the reel only
    history = [e for e in history if e["date"] != day]
    seen = load_seen(skip_day=day)
    fx = data.get("fx", {})
    cands = candidates(data, day, seen)
    log(len(cands), "candidates for", day)
    rate_covers(cands, a.offline)
    banned, picks = set(), None
    loose = 0
    NP = int(reel_request(day).get("n") or 3)        # number of digs records (3 again since 08.12.26: back to the one view of 04.12.)
    NP_MIN = NP                                      # never fewer
    if keep:
        return reel_only(a, data, day, date_s, ymd, history, keep, cands, fx, hist_p)
    want_keys = [k.lower() for k in (reel_request(day).get("keys") or [])]   # hand-picked digs in this order (user wish)
    if want_keys:
        NP = len(want_keys)
    while True:
        if want_keys:
            by = {}
            pref = {k.lower(): v for k, v in (reel_request(day).get("shops") or {}).items()}   # key -> shop, e.g. when one shop's data is wrong
            for c in cands:
                if pref.get(c["key"]) == c["shop"]:
                    by[c["key"]] = c
                elif c["key"] not in pref or pref[c["key"]] not in {x["shop"] for x in c["arr"]}:
                    by.setdefault(c["key"], c)
            missing = [k for k in want_keys if k not in by or k in banned]
            if missing and loose + 1 < len(LOOSEN):      # hand-picked record only found with loosened filters
                loose += 1
                window, LOOSE_LABELS, rei, why = LOOSEN[loose]
                log("LOOSEN filters for requested digs, level", loose, ":", why)
                cands = candidates(data, day, seen, window, rei)
                rate_covers(cands, a.offline)
                continue
            if missing:
                raise SystemExit("requested digs not available: %s" % ", ".join(missing))
            combo = [by[k] for k in want_keys]
        else:
            combo = choose(cands, banned, NP)
        if not combo and not want_keys and NP > NP_MIN:
            NP -= 2
            log("not enough records with sharp covers, trying", NP)
            continue
        if not combo and not want_keys and loose + 1 < len(LOOSEN):
            loose += 1
            window, LOOSE_LABELS, rei, why = LOOSEN[loose]
            log("LOOSEN filters, level", loose, ":", why)
            cands = candidates(data, day, seen, window, rei)
            log(len(cands), "candidates for", day, "at level", loose)
            rate_covers(cands, a.offline)
            continue
        if not combo:
            raise SystemExit("not enough releases with previews for %s" % day)
        ok = []
        for n, c in enumerate(combo):
            if "audio" not in c:
                try:
                    for ti, tr in enumerate(c["tracks"][:3]):
                        try:
                            c["audio"] = get_audio(tr, a.offline, a.work, n * 10 + ti)
                            c["track"] = tr
                            break
                        except Exception as e:
                            log("audio fail", c["key"], e)
                    if "audio" not in c:
                        raise RuntimeError("no audio")
                    if "cover" not in c:
                        c["cover"] = get_cover_strict(c, a.offline, n)
                except Exception as e:
                    log("drop", c["key"], e)
                    banned.add(c["key"])
                    break
            ok.append(c)
        if len(ok) == NP:
            picks = ok
            break
    P = []
    for c in picks:
        p = prepare(c, fx)
        p["audio"] = c["audio"]
        p["start"], _ = pick_start(c["audio"])
        p["cover"] = c["cover"]
        p["fam"] = c["fam"]
        p["tl"] = list(dict.fromkeys(t["n"] for t in c["tracks"] if t.get("named") and t["shop"] == c["shop"])) \
            or list(dict.fromkeys(t["n"] for t in c["tracks"] if t.get("named")))
        P.append(p)
        log("pick", p["shop"], "|", p["a"], "–", p["t"], "|", p["genre"], "| start %.1fs" % p["start"], "| strict" if p["strict"] else "| newly listed at shop")
    fname = "todays-digs-%s.mp4" % ymd
    vpath = os.path.join(a.work, fname)
    poster = os.path.join(a.work, "todays-digs-%s.jpg" % ymd)
    seeds = [look_seed(ymd, p["key"], "digs") for p in P]
    # «Fresh today» (06.–07.12.26) did not work (user 08.12.26): back to the one view of 04.12.26
    offs = [max(0.0, min(p["start"] - 1.0, len(p["audio"]) / SR - 15.5)) for p in P]
    DSEG = 15 if NP <= 3 else 10
    import digs_oneview                                   # one view, all three covers (since 26.10.26)
    d_ = dt.date.fromisoformat(day)
    digs_oneview.render(P, [fade(seg(p["audio"], o, DSEG), 0.25, 0.6) for p, o in zip(P, offs)], DSEG,
                        "%d %s %d" % (d_.day, MONTHS[d_.month - 1][:3].upper(), d_.year), vpath, poster)
    looks = ["one view"]
    dhook = None                                          # text hook removed (26.10.26)
    base = "https://github.com/%s/releases/download/%s/" % (REPO, RELEASE_TAG)
    cap = caption(P, date_s)
    nonstrict = [p for p in P if not p["strict"]]
    note = ("Note: %s was already listed in another shop before yesterday (new at %s today)." %
            (", ".join("%s – %s" % (p["a"], p["t"]) for p in nonstrict), ", ".join(p["shop"] for p in nonstrict))) if nonstrict else ""
    entry = {"date": day, "keys": [p["key"] for p in P], "titles": ["%s – %s" % (p["a"], p["t"]) for p in P],
             "shops": [p["shop"] for p in P], "video": base + fname, "looks": looks, "dv": DIGS_V}
    if loose:
        entry["loose"] = LOOSEN[loose][3]          # filters relaxed: say so in the preview
    if dhook:
        entry["hook"] = dhook
    files = [vpath, poster]
    sections = [section("digs", "Today's Digs · post video", "%d releases · %d × %d s · post in the feed" % (NP, NP, DSEG), base + fname,
                        base + os.path.basename(poster), fname, cap, P, note)]
    caps = [cap]
    # Reel: one other release, RDUR (45) s
    rels = []          # single show-case reels switched off (user 30.10.26 stopped posting them, 07.12.26: «ja abschalten»)
    for j, rel in enumerate(rels):
        files += rel["files"]; caps.append(rel["cap"]); sections.insert(j, rel["section"])
    entry["reels"] = [r["entry"] for r in rels]
    entry["reel"] = rels[0]["entry"] if rels else {"key": "", "title": "(none)", "video": "", "v": REEL_V}   # v: no reel_only re-run
    history.insert(0, entry)
    write_page(date_s, sections, history, caps)
    json.dump(history[:60], open(hist_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"skip": False, "video": vpath, "poster": poster, "files": files, "date": day}))

if __name__ == "__main__":
    main()
