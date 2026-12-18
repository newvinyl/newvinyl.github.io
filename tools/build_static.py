#!/usr/bin/env python3
"""Baut aus releases.json die für Suchmaschinen und KI lesbaren Teile der Website:
- eine statische Plattenliste in index.html (zwischen <!--STATIC--> und <!--/STATIC-->),
- Genre-Links im Footer (zwischen <!--GENRES--> und <!--/GENRES-->),
- eine Unterseite pro Genre (/techno/, /ambient/ …),
- eine Release-Seite pro Platte (/r/<slug>/) mit Cover, Previews und Preisvergleich (indexierbar),
- sitemap.xml und llms.txt.
Die interaktive Seite überschreibt die statische Liste beim Laden; Besucher sehen davon nichts.
Aufruf im Repo-Ordner:  python3 tools/build_static.py
"""
import urllib.parse
import unicodedata
import json, re, os, html, unicodedata, datetime
from zoneinfo import ZoneInfo
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from group_keys import assign_group_keys, group_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://monthlyvinyl.net"
CORE = ["House", "Deep House", "Tech House", "Minimal", "Techno", "Dub Techno", "Electro",
        "Acid House", "Balearic", "Ambient", "Disco", "Italo Disco"]
NOT_GENRE = re.compile(r'^(reissue|repress|remaster(ed)?|lp|ep|edits?|2×12"?|12")$', re.I)
REISSUE = re.compile(r'\b(reissue|repress|remaster(ed)?)\b', re.I)
e = lambda s: html.escape(str(s or ""), quote=True)

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

RELEASE_CSS = """:root{color-scheme:dark;--bg:#0d0d0d;--fg:#ecebe7;--muted:#a0a4a9;--line:#3c4046;--yellow:#fbed4f;--neon:#fbed4f}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 "Libre Baskerville",Georgia,serif;-webkit-text-size-adjust:100%}
a{color:var(--fg)}
.wrap{max-width:1080px;margin:0 auto;padding:16px 16px 64px}
.band{display:block;color:var(--yellow);font-weight:800;font-size:clamp(26px,6vw,48px);letter-spacing:-.01em;line-height:1;text-decoration:none;padding:6px 0 14px;border-bottom:4px solid var(--yellow)}
.crumbs{font-size:13px;color:var(--muted);margin:14px 0 22px}
.crumbs a{color:var(--muted)}
.rel{display:grid;grid-template-columns:minmax(0,1fr);gap:24px}
@media (min-width:760px){.rel{grid-template-columns:minmax(0,440px) minmax(0,1fr);gap:40px}}
.cover{width:100%;height:auto;aspect-ratio:1;object-fit:cover;background:#1a1a1a;display:block}
h1{font-size:clamp(28px,4.4vw,44px);line-height:1.05;margin:0 0 6px}
h1 small{display:block;font-size:.62em;font-weight:400;margin-top:6px}
.meta{color:var(--muted);font-size:14px;margin:0 0 16px}
.tags{margin:0 0 20px;display:flex;flex-wrap:wrap;gap:8px}
.tags a{font-size:13px;border:1.5px solid var(--neon);color:var(--neon);padding:3px 10px;text-decoration:none}
.cta{display:inline-block;background:var(--yellow);color:#000;font-weight:700;text-decoration:none;padding:13px 18px;margin:0 0 26px}
h2{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:26px 0 8px;font-weight:700}
table{width:100%;border-collapse:collapse;font-size:15px}
td{padding:10px 0;border-top:1px solid var(--line);vertical-align:middle}
td.p{text-align:right;white-space:nowrap;font-weight:700;padding-left:12px}
td.go{text-align:right;width:1%;white-space:nowrap;padding-left:14px}
td .w{display:block;color:var(--muted);font-size:12px}
.best td.p{color:var(--yellow)}
.best td.p::before{content:"cheapest ";font-weight:400;font-size:11px;color:var(--yellow);margin-right:4px}
td.p .w{font-weight:400}
ol{list-style:none;margin:0;padding:0}
ol li{display:flex;align-items:center;gap:12px;padding:8px 0;border-top:1px solid var(--line);flex-wrap:wrap}
ol li b{font-family:ui-monospace,Menlo,monospace;font-weight:400;color:var(--muted);font-size:12px;min-width:2.2em}
ol li span{flex:1;min-width:140px}
audio{height:34px;max-width:100%;width:260px}
@media (max-width:520px){ol li span{flex-basis:calc(100% - 3.4em)}audio{width:100%;margin-left:calc(2.2em + 12px)}}
.more{margin-top:52px;border-top:4px solid var(--yellow);padding-top:8px}
.grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:20px}
.grid a{text-decoration:none;display:block}
.grid img{width:100%;aspect-ratio:1;object-fit:cover;background:#1a1a1a;display:block;margin-bottom:6px}
.grid b{display:block;font-size:14px;line-height:1.2}
.grid i{font-style:normal;color:var(--muted);font-size:13px}
footer{margin-top:48px;border-top:1px solid var(--line);padding-top:14px;font-size:13px;color:var(--muted)}
.band,h1,.cta,td.p,.grid b{font-family:"Archivo Black","Helvetica Neue",Arial,sans-serif;font-weight:400}
h1 small{font-family:"Libre Baskerville",Georgia,serif;font-style:italic}
.crumbs,.meta,.tags a,h2,td .w,ol li b,.grid i,footer,.best td.p::before{font-family:"Hanken Grotesk","Helvetica Neue",Arial,sans-serif}
"""

def nkey(a, t):
    """not_ours key without edition details (user 18.12.26): lower case, no accents, no (…)/[…] parts,
    no trailing " - Green Vinyl / 180g / Repress …", only letters and digits. So "Call !t A Rem!x (Purple Vinyl)"
    matches the blocked "Call !t A Rem!x" from another shop."""
    def n(s):
        s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
        s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
        s = re.sub(r"\s[-\u2013]\s[^-\u2013]*\b(vinyl|repress|reissue|remaster(ed)?|edition|180g|colou?red|limited|gatefold)\b.*$", " ", s)
        return re.sub(r"[^a-z0-9]+", "", s)
    return n(a) + "|" + n(t)

def blocked_artist(a, names):
    """True if the artist (or one name of a split / collab) is in not_ours.json "artists" (user rule 06.12.26)"""
    a = (a or "").lower().strip()
    if not a or not names: return False
    parts = {x.strip() for x in re.split(r"\s*(?:/|&|,|\+|\bx\b|\bvs\.?|\bfeat\.?|\band\b)\s*", a) if x.strip()}
    return a in names or bool(parts & names)

def rslug(a, t):
    # muss genau der Funktion rslug() in index.html entsprechen
    return slug(f"{a} {t}")[:80].strip("-")

def hires(u):
    # grösste Cover-Version pro Shop, wie hiRes() in index.html
    if not u: return u
    if re.search(r"media\.hardwax\.com/images/", u) and not u.endswith("big.jpg"): return re.sub(r"\.jpg$", "big.jpg", u)
    if "redeyerecords.co.uk/imagery/" in u: return re.sub(r"-2\.jpg$", "-1.jpg", u)
    if "rushhourrecords" in u: return u.replace("/styles/cover_medium/", "/styles/cover_large/")
    if "clone.nl/platen/artwork/small/" in u: return u.replace("/artwork/small/", "/artwork/large/")
    if "yoyaku.io/wp-content/uploads/" in u: return re.sub(r"-\d+x\d+(\.\w+)$", r"\1", u)
    if "imagescdn.juno.co.uk/300/" in u: return re.sub(r"-MED\.jpg$", "-BIG.jpg", u.replace("/300/", "/full/"))
    if "decks.de/decks/gfx/co_mid/" in u: return u.replace("/co_mid/", "/co_big/")
    return u

def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    s = re.sub(r'\b(ep|lp|12"?|2x12"?)\b', "", s)
    return re.sub(r"[^\w]", "", s)

def genres_of(g):
    out = []
    for part in re.split(r"[/·]", g or ""):
        x = re.sub(r"\s+Edits$", "", part.strip(), flags=re.I)
        if x and not NOT_GENRE.match(x) and x not in out:
            out.append(x)
    return out

SYM = {"€": "€", "£": "£", "$": "$", "CHF": "CHF ", "zł": "zł "}
def price(S, p):
    if p is None: return "price in shop"
    return f'{SYM.get(S.get("cur"), S.get("cur", ""))}{p:.2f}'.replace(".00", "")

def playable(r):
    return any(t.get("u") or t.get("yt") or t.get("ytl") for t in r.get("tr", []))

def fix_redeye_previews(data):
    """Redeye-Clips (sounds.redeyerecords.co.uk/ID.mp3, IDb.mp3 …) existieren oft noch nicht (404). Führt ein anderer Shop dieselbe Platte mit
    abspielbaren Tracks, übernimmt der Redeye-Eintrag diese Trackliste."""
    def base(t):  # Redeye-Zusatz wie " - Standard Weight, Blue Ripple Coloured Vinyl" weg
        return norm(re.split(r"\s+-\s+", t or "", maxsplit=1)[0])
    good = {}
    for S in data.get("shops", []):
        if S.get("shop") == "Redeye Records":
            continue
        for r in S.get("items") or []:
            tr = [t for t in r.get("tr", []) if t.get("u") and "redeyerecords" not in t["u"]]
            if not tr:
                continue
            k = (norm(r.get("a")), base(r.get("t")))
            if len(tr) > len(good.get(k, [])):
                good[k] = tr
    n = 0
    for S in data.get("shops", []):
        if S.get("shop") != "Redeye Records":
            continue
        for r in S.get("items") or []:
            tr = r.get("tr", [])
            if tr and not all("sounds.redeyerecords" in (t.get("u") or "") for t in tr):
                continue
            src = good.get((norm(r.get("a")), base(r.get("t"))))
            # Redeye hat seit 28.11. Einzelclips A, B, C …: nur ersetzen, wenn der andere Shop mehr Tracks hat
            if src and len(src) > len({t.get("u") for t in tr if t.get("u")}):
                r["tr"] = [dict(t) for t in src]
                n += 1
    return n

SIDE = re.compile(r"^(?:([A-Da-d]\d{1,2})(?:[.:]\s*|\s+-\s+|\s+)|([A-Da-d])(?:[.:]\s*|\s+-\s+)|(\d{1,2})(?:[.:]\s*|\s+))(.+)$")

def parse_tracklist(s):
    """Redeye-Tracklisten-Text ('A1. X | A2. Y' oder 'A1. X A2. Y') -> [{'s','n'}]."""
    s = re.sub(r"\s+:\s+[^|]*$", "", s or "").strip().rstrip("|").strip()
    out = []
    for seg in s.split(" | "):
        seg = seg.strip()
        if not seg or seg.startswith(":"):
            continue
        parts = [seg]
        if re.match(r"^[A-Da-d]\d", seg):
            parts = re.split(r"\s+(?=[A-Da-d]\d{0,2}\.\s)", seg)
            if len(parts) == 1:
                parts = re.split(r"\s+(?=[A-D]\d\s)", seg)
        for p in parts:
            p = p.strip()
            m = SIDE.match(p)
            side, name = "", p
            if m:
                if m.group(1) or m.group(2):
                    side, name = (m.group(1) or m.group(2)).upper(), m.group(4)
                elif int(m.group(3)) == len(out) + 1:
                    side, name = m.group(3), m.group(4)
            name = re.sub(r"\s+", " ", name).strip(" ,|")
            if name and not re.fullmatch(r"[A-D]\d?", name):
                out.append({"s": side, "n": name})
    return out

def add_redeye_tracklists(data):
    """Redeye hat nur einen Hörprobe-Clip pro Platte. Die Titelliste (tools/redeye_tracklists.json,
    Schlüssel = Nummer in der Redeye-URL) kommt als "tl" an den Eintrag, damit die Seite alle Tracks zeigt."""
    p = os.path.join(ROOT, "tools", "redeye_tracklists.json")
    if not os.path.exists(p):
        return 0
    lists = json.load(open(p, encoding="utf-8"))
    n = 0
    for S in data.get("shops", []):
        if S.get("shop") != "Redeye Records":
            continue
        for r in S.get("items") or []:
            m = re.search(r"/vinyl/(\d+)-", r.get("url", ""))
            tl = parse_tracklist(lists.get(m.group(1), "")) if m else []
            if len(tl) > 1 and r.get("tl") != tl:
                r["tl"] = tl
                n += 1
    return n

def main():
    path = os.path.join(ROOT, "releases.json")
    data = json.load(open(path, encoding="utf-8"))
    # Platten, die der Besitzer entfernt hat (tools/not_ours.json): aus releases.json und aus /r/ entfernen
    try:
        no = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "not_ours.json"), encoding="utf-8"))["items"]
    except Exception:
        no = []
    no_urls = {x.get("url") for x in no}
    no_keys = {x.get("key") for x in no}
    no_nkeys = {nkey(*x["key"].split("|", 1)) for x in no if "|" in (x.get("key") or "")}
    try:   # artists we never list (big names, user 06.12.26)
        no_art = {x["name"].lower() for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "not_ours.json"), encoding="utf-8")).get("artists", [])}
    except Exception:
        no_art = set()
    removed = 0
    gone = []
    for S in data.get("shops", []):
        keep = [i for i in S.get("items", []) if i.get("url") not in no_urls
                and ("%s|%s" % (i.get("a", ""), i.get("t", ""))).lower() not in no_keys
                and nkey(i.get("a"), i.get("t")) not in no_nkeys
                and not blocked_artist(i.get("a"), no_art)]
        gone += [(i.get("a", ""), i.get("t", "")) for i in S.get("items", []) if i not in keep]
        removed += len(S.get("items", [])) - len(keep)
        if "items" in S: S["items"] = keep
    if removed:
        print(f"not_ours: {removed} Einträge entfernt")
    import shutil
    for k in list(no_keys) + ["%s|%s" % g for g in gone]:
        if k and "|" in k:
            d = os.path.join(ROOT, "r", rslug(*k.split("|", 1)))
            if os.path.isdir(d):
                shutil.rmtree(d); print(f"not_ours: Seite {d} entfernt")
    fixed = fix_redeye_previews(data)
    tls = add_redeye_tracklists(data)
    if tls:
        print(f"Redeye: Tracklisten für {tls} Einträge ergänzt")
    gk_changed, gk_groups = assign_group_keys(data)
    print(f"Gruppen: {gk_groups} Platten aus verschieden geschriebenen Shop-Einträgen zusammengefasst")
    if fixed or tls or gk_changed or removed:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(f"Redeye: {fixed} Einträge mit vollständiger Trackliste aus anderem Shop")
    today = datetime.datetime.now(ZoneInfo("Europe/Zurich")).date()
    now = f"{today.year}-{today.month:02d}"
    pm = today.month - 1 or 12
    prev = f"{today.year if today.month > 1 else today.year - 1}-{pm:02d}"
    months = {now, prev}
    MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]
    mlabel = lambda k: f"{MONTHS[int(k[5:]) - 1]} {k[:4]}"

    # Gleiche Platte in mehreren Shops zusammenführen
    groups, order = {}, []
    for S in data["shops"]:
        if S.get("blocked"): continue
        for r in S.get("items", []):
            if r.get("m") not in months: continue
            k = group_key(r)
            if k not in groups: groups[k] = []; order.append(k)
            groups[k].append((S, r))
    recs = []
    for k in order:
        offers = groups[k]
        S, r = sorted(offers, key=lambda o: (not playable(o[1]), o[1].get("p") is None))[0]
        recs.append({"S": S, "r": r, "offers": offers, "genres": genres_of(r.get("g")),
                     "m": min(o[1]["m"] for o in offers),
                     "seen": min(o[1].get("first_seen", o[1]["m"] + "-01") for o in offers)})
    recs.sort(key=lambda x: x["seen"], reverse=True)

    def offers_html(rec):
        return " · ".join(f'<a href="{e(r.get("url"))}" rel="nofollow noopener">{e(S["shop"])} {e(price(S, r.get("p")))}</a>'
                          for S, r in rec["offers"])

    def item_html(rec, with_img=False):
        r = rec["r"]
        meta = " · ".join(x for x in [r.get("l"), r.get("cat"), r.get("f"), r.get("g")] if x)
        img = (f'<img src="{e(r.get("cover"))}" alt="{e(r["a"])} – {e(r["t"])} vinyl cover" loading="lazy" width="300" height="300">'
               if with_img and r.get("cover") else "")
        return (f'<li>{img}<h3><a href="/r/{rslug(r["a"], r["t"])}/">{e(r["a"])} – {e(r["t"])}</a></h3><p>{e(meta)}</p>'
                f'<p class="buy">Buy: {offers_html(rec)}</p></li>')

    # Genres mit Platten
    gcount = {}
    for rec in recs:
        for g in rec["genres"]: gcount[g] = gcount.get(g, 0) + 1
    genre_list = [g for g in CORE if gcount.get(g)] + sorted(g for g in gcount if g not in CORE and gcount[g] >= 3)

    # 1. Statische Liste in index.html
    idx_path = os.path.join(ROOT, "index.html")
    idx = open(idx_path, encoding="utf-8").read()
    parts = [f'<section class="static"><h2>New vinyl releases: {e(mlabel(now))} and {e(mlabel(prev))}</h2>'
             f'<p>{len(recs)} new house, techno, disco, balearic and ambient records from {len({o[0]["shop"] for x in recs for o in x["offers"]})} record shops, newest first. Updated {today.isoformat()}.</p><ul>']
    # Startseite nur mit den neusten Platten (sonst >1 MB HTML, schlecht für Ladezeit und Crawler);
    # alle übrigen sind über die Genre-Seiten, die Release-Seiten und sitemap.xml erreichbar.
    HOME_MAX = 300
    parts += [item_html(x) for x in recs[:HOME_MAX]]
    parts.append("</ul>")
    if len(recs) > HOME_MAX:
        parts.append(f'<p>Showing the {HOME_MAX} newest of {len(recs)} records. More new vinyl by genre: '
                     + " · ".join(f'<a href="/{slug(g)}/">new {e(g.lower())} vinyl</a>' for g in CORE if any(g in x["genres"] for x in recs))
                     + '.</p>')
    parts.append("</section>")
    static = "".join(parts)
    idx = re.sub(r"<!--STATIC-->.*?<!--/STATIC-->", lambda m: f"<!--STATIC-->{static}<!--/STATIC-->", idx, flags=re.S)
    # Kurzer eigener Text im Footer der Startseite (für Suchmaschinen, sichtbar, Variante A vom 13.11.26)
    nshop = len({o[0]["shop"] for x in recs for o in x["offers"]})
    seotxt = (f'<p class="seotxt">Monthly Vinyl collects new electronic vinyl releases from {nshop} independent record shops '
              'in Europe every morning: house, techno, electro, disco, ambient and everything in between. Listen to the '
              'previews here, compare prices, then buy the records directly from the shop. No ads, no affiliate links, no cookies.</p>')
    # Alle Shops mit Startseite verlinken (Shopnamen als Suchbegriffe, 13.11.26)
    shopl = {}
    for x in recs:
        for Sx, o in x["offers"]:
            if Sx["shop"] not in shopl and o.get("url"):
                pu = urllib.parse.urlsplit(o["url"])
                shopl[Sx["shop"]] = (f"{pu.scheme}://{pu.netloc}/", Sx.get("where", ""))
    seotxt += ('<p class="seotxt">Record shops: ' + " · ".join(
        f'<a href="{e(u)}" rel="noopener">{e(n)}</a>{(" (" + e(w) + ")") if w else ""}'
        for n, (u, w) in sorted(shopl.items(), key=lambda t: t[0].lower())) + '</p>')
    if "<!--SEOTXT-->" not in idx:
        idx = idx.replace('<nav class="flinks">', '<!--SEOTXT--><!--/SEOTXT-->\n  <nav class="flinks">', 1)
    idx = re.sub(r"<!--SEOTXT-->.*?<!--/SEOTXT-->", lambda m: f"<!--SEOTXT-->{seotxt}<!--/SEOTXT-->", idx, flags=re.S)
    glinks = " · ".join(f'<a href="/{slug(g)}/">{e(g)}</a>' for g in genre_list)
    idx = re.sub(r"<!--GENRES-->.*?<!--/GENRES-->",
                 lambda m: f'<!--GENRES--><p class="fgenres"><b>Browse by genre:</b> {glinks}</p><!--/GENRES-->', idx, flags=re.S)
    open(idx_path, "w", encoding="utf-8").write(idx)

    # 2. Genre-Seiten
    for g in genre_list:
        gs = slug(g)
        items = [x for x in recs if g in x["genres"]]
        n = len(items)
        others = " · ".join(f'<a href="/{slug(o)}/">{e(o)}</a>' for o in genre_list if o != g)
        title = f"New {g} Vinyl Releases | Monthly Vinyl"  # Bing: Titel unter 60 Zeichen
        desc = f"{n} new {g.lower()} vinyl records from independent shops like Hardwax, Clone and Phonica. Listen, compare prices, order per shop. Updated daily."
        # Eigenes Vorschaubild pro Genre (tools/og_genre.py), sonst das allgemeine
        gog = f"{SITE}/og/genre-{gs}.jpg" if os.path.isfile(os.path.join(ROOT, "og", f"genre-{gs}.jpg")) else f"{SITE}/og-image-v2.png"
        page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/{gs}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}/{gs}/">
<meta property="og:image" content="{gog}">
<link rel="icon" type="image/png" href="/favicon-32.png?v=2">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2">
<meta name="theme-color" content="#0d0d0d">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"New {g} vinyl releases", "url": f"{SITE}/{gs}/", "isPartOf": {"@type": "WebSite", "name": "Monthly Vinyl Releases", "url": SITE + "/"}, "dateModified": today.isoformat()}, ensure_ascii=False)}</script>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--bg:#0d0d0d;--fg:#ecebe7;--muted:#a0a4a9;--line:#3c4046}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 "Libre Baskerville",Georgia,serif}}
.wrap{{max-width:1180px;margin:0 auto;padding:20px 16px 60px}}
a{{color:var(--fg)}}
.band{{display:block;background:#000;border-top:4px solid #fff;border-bottom:4px solid #fff;padding:14px 16px;text-decoration:none;font-weight:700;font-size:clamp(24px,5vw,44px);color:#fff}}
h1{{font-size:clamp(26px,4vw,40px);line-height:1.1;margin:28px 0 8px}}
.lede{{font-size:17px;max-width:760px;margin:0 0 16px}}
.cta{{display:inline-block;margin:6px 0 18px;padding:12px 18px;background:#fff;color:#000;font-weight:700;text-decoration:none}}
.genres{{font-size:14px;color:var(--muted);margin:0 0 24px;line-height:1.9}}
ul{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:28px 24px}}
li{{border-top:1.5px solid #fff;padding-top:14px;min-width:0}}
li img{{width:100%;height:auto;aspect-ratio:1;object-fit:cover;background:#1a1a1a;display:block;margin-bottom:10px}}
h3{{font-size:18px;line-height:1.2;margin:0 0 4px}}
li p{{margin:0 0 6px;font-size:13px;color:var(--muted)}}
li .buy{{color:var(--fg)}}
footer{{margin-top:48px;border-top:4px solid #fff;padding-top:16px;font-size:13px;color:var(--muted)}}
.band,h1,h3,.cta{{font-family:"Archivo Black","Helvetica Neue",Arial,sans-serif;font-weight:400}}
.genres,li p,footer{{font-family:"Hanken Grotesk","Helvetica Neue",Arial,sans-serif}}
</style>
</head>
<body>
<div class="wrap">
<a class="band" href="/">Monthly Vinyl Releases</a>
<h1>New {e(g)} vinyl releases</h1>
<p class="lede">{n} new {e(g.lower())} records from {e(mlabel(now))} and {e(mlabel(prev))}, collected every morning from independent record shops. Prices and stock come from the shops and may have changed.</p>
<a class="cta" href="/?genre={e(g)}">Listen to previews &amp; compare prices →</a>
<p class="genres">More genres: {others}</p>
<ul>
{"".join(item_html(x, True) for x in items)}
</ul>
<!--ARCHIVE--><!--/ARCHIVE-->
<footer><p style="max-width:70ch;margin:0 0 10px;line-height:1.55">Every morning Monthly Vinyl collects new {e(g.lower())} vinyl releases from {nshop} independent record shops in Europe. Listen to the previews, compare prices, then buy the records directly from the shop.</p>Updated {today.isoformat()} · <a href="/">monthlyvinyl.net</a> · Monthly Vinyl Releases is independent and not affiliated with the shops listed.</footer>
</div>
</body>
</html>
'''
        os.makedirs(os.path.join(ROOT, gs), exist_ok=True)
        open(os.path.join(ROOT, gs, "index.html"), "w", encoding="utf-8").write(page)

    # 2a. Genre-Seiten, deren Genre nicht mehr in genre_list ist (z.B. /electronic/, /acid/), blieben früher
    #     eingefroren online und bei Google. Sie werden jetzt zu einer Weiterleitung auf die Startseite
    #     (noindex, canonical Startseite), damit Google sie ersetzt (27.11.26).
    live = {slug(g) for g in genre_list}
    for d in sorted(os.listdir(ROOT)):
        f = os.path.join(ROOT, d, "index.html")
        if d in live or not os.path.isfile(f): continue
        old = open(f, encoding="utf-8").read()
        if '"@type": "CollectionPage"' not in old: continue
        open(f, "w", encoding="utf-8").write(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Monthly Vinyl</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{SITE}/">
<meta http-equiv="refresh" content="0; url=/">
<script>location.replace("/")</script>
</head>
<body><a href="/">monthlyvinyl.net</a></body>
</html>
''')
        print(f"Genre-Seite /{d}/ ist verwaist: Weiterleitung auf Startseite")

    # 2b. Release-Seiten: eine Seite pro Platte (/r/<slug>/) mit Cover, Tracklist, Previews und Preisvergleich.
    #     Für Google indexierbar. Geteilte Links tragen ?s=1 und springen direkt zur Platte auf der Hauptseite.
    import shutil
    rdir = os.path.join(ROOT, "r")
    # Alte Seiten werden NICHT gelöscht (13.11.26): Platten, die aus releases.json fallen, bleiben als
    # "older release" online und in der Sitemap, damit Google sie nicht als 404 verliert (siehe unten, 2c).
    old_dirs = set(os.listdir(rdir)) if os.path.isdir(rdir) else set()
    fx = data.get("fx") or {}
    CURK = {"€": "EUR", "£": "GBP", "$": "USD", "CHF": "CHF", "zł": "PLN"}
    def chf(Sx, o):
        p = o.get("p")
        if p is None: return None
        rate = fx.get(CURK.get(Sx.get("cur"), ""), 1 if Sx.get("cur") == "CHF" else None)
        return p * rate if rate else None
    allg, allo = {}, []
    for S in data["shops"]:
        if S.get("blocked"): continue
        for r in S.get("items", []):
            k = group_key(r)
            if k not in allg: allg[k] = []; allo.append(k)
            allg[k].append((S, r))
    # Hauptslug pro Platte festlegen (für Links und canonical)
    done, prim, alias, info = set(), {}, {}, {}
    for k in allo:
        offers = allg[k]
        slugs = []
        for _, o in offers:
            sl = rslug(o["a"], o["t"])
            if sl and sl not in done and sl not in slugs: slugs.append(sl)
        if not slugs: continue
        done.update(slugs); prim[k] = slugs[0]; alias[k] = slugs[1:]
        S, r = sorted(offers, key=lambda o: (not o[1].get("cover"), not playable(o[1]), o[1].get("p") is None))[0]
        info[k] = {"S": S, "r": r, "offers": offers, "genres": genres_of(r.get("g")),
                   "seen": min(o[1].get("first_seen", o[1].get("m", "2026-01") + "-01") for o in offers)}
    STOCK = {"in": "In stock", "low": "Low stock", "pre": "Pre-order", "out": "Sold out"}
    newest = sorted(info, key=lambda k: info[k]["seen"], reverse=True)
    sitemap_rel = []
    for k, R in info.items():
        S, r, offers = R["S"], R["r"], R["offers"]
        sl = prim[k]; url = f"{SITE}/r/{sl}/"
        name = f'{r["a"]} – {r["t"]}'
        meta_bits = [x for x in [r.get("l"), r.get("cat"), r.get("f")] if x]
        meta = " · ".join(meta_bits)
        gl = R["genres"]
        reiss = bool(REISSUE.search(r.get("g") or ""))
        img = hires(r.get("cover")) or f"{SITE}/og-image-v2.png"
        # link previews (WhatsApp, iMessage, Facebook): small square JPEG via image proxy – shop CDNs are often too big or block bots
        ogimg = ("https://wsrv.nl/?url=" + urllib.parse.quote(img, safe="") + "&w=600&h=600&fit=cover&output=jpg&q=80") \
            if r.get("cover") else f"{SITE}/og-image-v2.png"
        # X shows large cards in 1.91:1 and would crop a square cover: whole cover on a dark 1200×630 ground
        ximg = ("https://wsrv.nl/?url=" + urllib.parse.quote(img, safe="") + "&w=1200&h=630&fit=contain&cbg=0d0d0d&output=jpg&q=82") \
            if r.get("cover") else f"{SITE}/og-image-v2.png"
        # Angebote nach Preis in CHF sortieren
        ofs = sorted(offers, key=lambda o: (chf(*o) is None, chf(*o) or 0))
        priced = [o for o in ofs if chf(*o) is not None]
        best = priced[0] if priced else None
        nsh = len({Sx["shop"] for Sx, _ in offers})
        lowtxt = f" from {price(best[0], best[1].get('p'))}" if best else ""
        # Bing: Titel höchstens ~60, Description höchstens ~160 Zeichen
        title = next((t for t in ([f'{name} – {r.get("l")} Vinyl | Monthly Vinyl'] if r.get("l") else [])
                      + [f'{name} Vinyl | Monthly Vinyl', f'{name} | Monthly Vinyl'] if len(t) <= 60),
                     name if len(name) <= 60 else name[:59].rsplit(" ", 1)[0] + "…")
        desc = (f'{name} on {r.get("f") or "vinyl"}' + (f' ({r.get("l")}' + (f', {r.get("cat")}' if r.get("cat") else "") + ')' if r.get("l") else "")
                + (f'{", " + ", ".join(gl[:3]) if gl else ""}{" reissue" if reiss else ""}.')
                + f' Listen to the previews and compare prices at {nsh} record shop{"" if nsh == 1 else "s"}{lowtxt}.')
        if len(desc) > 160: desc = desc[:159].rsplit(" ", 1)[0] + "…"
        mixed = len({Sx.get("cur") for Sx, o in priced}) > 1
        rows = []
        for Sx, o in ofs:
            st = STOCK.get(o.get("st"), "")
            where = ", ".join(x for x in [Sx.get("where"), Sx.get("country")] if x)
            sub = " · ".join(x for x in [where, st] if x)
            cv = chf(Sx, o)
            conv = f'<span class="w">≈ CHF {cv:.2f}</span>' if mixed and cv is not None else ""
            cls = ' class="best"' if best and o is best[1] and len(priced) > 1 else ""
            rows.append(f'<tr{cls}><td>{e(Sx["shop"])}<span class="w">{e(sub)}</span></td><td class="p">{e(price(Sx, o.get("p")))}{conv}</td>'
                        f'<td class="go"><a href="{e(o.get("url"))}" rel="nofollow noopener" target="_blank" aria-label="Buy at {e(Sx["shop"])}">Buy ↗</a></td></tr>')
        # Tracklist: bevorzugt die Variante mit abspielbaren mp3s
        trsrc = sorted(offers, key=lambda o: -sum(1 for t in o[1].get("tr", []) if t.get("u")))[0][1].get("tr", []) or r.get("tr", [])
        tl = []
        for t in trsrc:
            n = t.get("n") or "Preview"
            if t.get("ytl"): continue
            play = ""
            if t.get("u"): play = f'<audio controls preload="none" src="{e(t["u"])}"></audio>'
            elif t.get("yt"): play = f'<a href="https://www.youtube.com/watch?v={e(t["yt"])}" rel="nofollow noopener" target="_blank">YouTube ↗</a>'
            tl.append(f'<li><b>{e(t.get("s") or "")}</b><span>{e(n)}</span>{play}</li>')
        ytl = next((t["ytl"] for o in offers for t in o[1].get("tr", []) if t.get("ytl")), None)
        if ytl: tl.append(f'<li><b></b><span>Whole release</span><a href="https://www.youtube.com/playlist?list={e(ytl)}" rel="nofollow noopener" target="_blank">YouTube ↗</a></li>')
        tags = "".join(f'<a href="/{slug(g)}/">{e(g)}</a>' for g in gl if slug(g) in live) 
        # Ähnliche Platten: gleiches Genre, neueste zuerst
        rel = []
        for k2 in newest:
            if k2 == k: continue
            if gl and not set(gl[:2]) & set(info[k2]["genres"]): continue
            rel.append(k2)
            if len(rel) == 8: break
        grid = "".join(
            f'<li><a href="/r/{prim[k2]}/"><img src="{e(info[k2]["r"].get("cover"))}" alt="{e(info[k2]["r"]["a"])} – {e(info[k2]["r"]["t"])} vinyl cover" loading="lazy" width="150" height="150">'
            f'<b>{e(info[k2]["r"]["a"])}</b><i>{e(info[k2]["r"]["t"])}</i></a></li>' for k2 in rel)
        g0 = next((g for g in gl if slug(g) in live), None)
        crumb = f' › <a href="/{slug(g0)}/">{e(g0)}</a>' if g0 else ""
        ld_offers = []
        for Sx, o in ofs:
            if o.get("p") is None or not o.get("url"): continue
            of = {"@type": "Offer", "price": f'{o["p"]:.2f}', "priceCurrency": CURK.get(Sx.get("cur"), "EUR"), "url": o["url"],
                  "seller": {"@type": "Organization", "name": Sx["shop"]}}
            if o.get("st") in ("in", "low"): of["availability"] = "https://schema.org/InStock"
            elif o.get("st") == "pre": of["availability"] = "https://schema.org/PreOrder"
            elif o.get("st") == "out": of["availability"] = "https://schema.org/OutOfStock"
            ld_offers.append(of)
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "MusicAlbum", "name": r["t"], "byArtist": {"@type": "MusicGroup", "name": r["a"]}, "image": img, "url": url,
             "recordLabel": {"@type": "Organization", "name": r.get("l")} if r.get("l") else None,
             "catalogNumber": r.get("cat") or None, "genre": gl or None,
             "albumReleaseType": "https://schema.org/AlbumRelease",
             "track": {"@type": "ItemList", "numberOfItems": len(trsrc), "itemListElement": [
                 {"@type": "MusicRecording", "name": t.get("n") or "Preview", "position": i + 1} for i, t in enumerate(x for x in trsrc if not x.get("ytl"))]} if trsrc else None,
             "offers": ld_offers or None},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Monthly Vinyl", "item": SITE + "/"}]
                + ([{"@type": "ListItem", "position": 2, "name": g0, "item": f"{SITE}/{slug(g0)}/"}] if g0 else [])
                + [{"@type": "ListItem", "position": 3 if g0 else 2, "name": name, "item": url}]}]}
        def clean(x):
            if isinstance(x, dict): return {a: clean(b) for a, b in x.items() if b is not None}
            if isinstance(x, list): return [clean(b) for b in x]
            return x
        ldj = json.dumps(clean(ld), ensure_ascii=False).replace("</", "<\\/")
        page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="music.album">
<meta property="og:site_name" content="Monthly Vinyl">
<meta property="og:title" content="{e(name)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{e(ogimg)}">
<meta property="og:image:secure_url" content="{e(ogimg)}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="600">
<meta property="og:image:height" content="600">
<meta property="og:image:alt" content="{e(name)} vinyl cover">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{e(ximg)}">
<meta name="twitter:image:alt" content="{e(name)} vinyl cover">
<meta name="theme-color" content="#0d0d0d">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png?v=2">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2">
<script>if(/[?&]s=1/.test(location.search))location.replace("/?r={sl}")</script>
<script type="application/ld+json">{ldj}</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="56d072fe-6ab0-4180-9a6f-e9926985275c" data-domains="monthlyvinyl.net"></script>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>{RELEASE_CSS}</style>
</head>
<body>
<div class="wrap">
<a class="band" href="/">MONTHLY VINYL</a>
<nav class="crumbs"><a href="/">New vinyl releases</a>{crumb} › {e(r["a"])}</nav>
<article class="rel">
<img class="cover" src="{e(img)}" alt="{e(name)} vinyl cover" width="440" height="440">
<div>
<h1>{e(r["a"])}<small>{e(r["t"])}</small></h1>
<p class="meta">{e(meta)}{" · Reissue" if reiss else ""}{(" · " + e(r["d"])) if r.get("d") else ""}</p>
<p class="tags">{tags}</p>
<a class="cta" href="/?r={sl}" data-umami-event="Release page: open player">▶ Listen &amp; compare on Monthly Vinyl</a>
<h2>Prices at {nsh} shop{"" if nsh == 1 else "s"}</h2>
<table>{"".join(rows)}</table>
{f'<h2>Tracklist</h2><ol>{"".join(tl)}</ol>' if tl else ""}
</div>
</article>
{f'<section class="more"><h2>More {e(g0 or "new")} vinyl</h2><ul class="grid">{grid}</ul></section>' if grid else ""}
<footer>First seen {e(R["seen"])} · Prices and stock as listed by the shops, they may have changed. · <a href="/">monthlyvinyl.net</a> is independent and not affiliated with any shop.</footer>
</div>
</body>
</html>
"""
        os.makedirs(os.path.join(rdir, sl), exist_ok=True)
        open(os.path.join(rdir, sl, "index.html"), "w", encoding="utf-8").write(page)
        sitemap_rel.append((url, R["seen"]))
        # weitere Schreibweisen derselben Platte: gleiche Seite, canonical auf den Hauptslug
        for al in alias[k]:
            os.makedirs(os.path.join(rdir, al), exist_ok=True)
            open(os.path.join(rdir, al, "index.html"), "w", encoding="utf-8").write(page.replace(f'location.replace("/?r={sl}")', f'location.replace("/?r={al}")'))
    print(f"release pages: {len(sitemap_rel)} (+{sum(len(v) for v in alias.values())} aliases)")

    # 2c. Ältere Release-Seiten (nicht mehr in releases.json): mit Hinweis online lassen, Hauptseiten in die Sitemap.
    written = {u.rstrip("/").rsplit("/", 1)[-1] for u, _ in sitemap_rel} | {al for v in alias.values() for al in v}
    OLD_NOTE = ('<p class="oldrel" style="border:1.5px solid var(--muted);color:var(--muted);padding:10px 14px;margin:0 0 22px;font-size:14px">'
                'Older release: no longer in our daily list. Prices and stock may have changed, check the shop. '
                '<a href="/">See today&#39;s new vinyl</a></p>')
    n_old = 0
    for d in sorted(old_dirs - written):
        fp = os.path.join(rdir, d, "index.html")
        if not os.path.isfile(fp): continue
        pg = open(fp, encoding="utf-8").read()
        if 'class="oldrel"' not in pg:
            pg = re.sub(r'<script>if\(/\[\?&\]s=1/.*?</script>\n?', "", pg)
            pg = re.sub(r'<a class="cta"[^>]*>.*?</a>\n?', "", pg)
            pg = pg.replace('<article class="rel">', OLD_NOTE + '\n<article class="rel">', 1)
            open(fp, "w", encoding="utf-8").write(pg)
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', pg)
        if canon and canon.group(1) == f"{SITE}/r/{d}/":
            seen = re.search(r"First seen (\d{4}-\d{2}-\d{2})", pg)
            sitemap_rel.append((canon.group(1), seen.group(1) if seen else "2026-09-01"))
        n_old += 1
    print(f"older release pages kept: {n_old}")


    # 2d. Monatsarchive pro Genre (/<genre>/<yyyy-mm>/), damit Google auch ältere Release-Seiten
    #     über interne Links findet und nicht nur über die Sitemap (27.11.26). Seiten ohne Inhalt mehr
    #     werden zur Weiterleitung auf die Genre-Seite.
    def stub(f, target):
        open(f, "w", encoding="utf-8").write(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Monthly Vinyl</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{SITE}{target}">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}")</script>
</head>
<body><a href="{target}">monthlyvinyl.net</a></body>
</html>
''')
    MRE = re.compile(r"^\d{4}-\d{2}$")
    arch_urls = []
    for d in sorted(os.listdir(ROOT)):  # Archive verwaister Genres weiterleiten
        if d in live or not os.path.isdir(os.path.join(ROOT, d)): continue
        for mdir in os.listdir(os.path.join(ROOT, d)):
            f = os.path.join(ROOT, d, mdir, "index.html")
            if MRE.match(mdir) and os.path.isfile(f) and "noindex" not in open(f, encoding="utf-8").read()[:600]:
                stub(f, "/")
    for g in genre_list:
        gs = slug(g)
        bym = {}
        for k in newest:
            if g in info[k]["genres"]:
                bym.setdefault(info[k]["seen"][:7], []).append(k)
        months_g = sorted((m for m in bym if MRE.match(m)), reverse=True)
        mnav = " · ".join(f'<a href="/{gs}/{m}/">{e(mlabel(m))}</a>' for m in months_g)
        for m in months_g:
            ks = bym[m]
            lis = "".join(
                f'<li><a href="/r/{prim[k]}/">'
                + (f'<img src="{e(info[k]["r"].get("cover"))}" alt="{e(info[k]["r"]["a"])} – {e(info[k]["r"]["t"])} vinyl cover" loading="lazy" width="150" height="150">' if info[k]["r"].get("cover") else "")
                + f'<b>{e(info[k]["r"]["a"])}</b><i>{e(info[k]["r"]["t"])}</i></a>'
                + f'<span>{e(" · ".join(x for x in [info[k]["r"].get("l"), info[k]["r"].get("cat")] if x))}</span></li>'
                for k in ks)
            title = f"{g} Vinyl Releases {mlabel(m)} | Monthly Vinyl"
            desc = f"{len(ks)} new {g.lower()} vinyl records first listed in {mlabel(m)} at independent European record shops. Previews, prices and shops for each record."
            url = f"{SITE}/{gs}/{m}/"
            ld = {"@context": "https://schema.org", "@graph": [
                {"@type": "CollectionPage", "name": f"{g} vinyl releases, {mlabel(m)}", "url": url,
                 "isPartOf": {"@type": "WebSite", "name": "Monthly Vinyl Releases", "url": SITE + "/"}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Monthly Vinyl", "item": SITE + "/"},
                    {"@type": "ListItem", "position": 2, "name": g, "item": f"{SITE}/{gs}/"},
                    {"@type": "ListItem", "position": 3, "name": mlabel(m), "item": url}]}]}
            gog = f"{SITE}/og/genre-{gs}.jpg" if os.path.isfile(os.path.join(ROOT, "og", f"genre-{gs}.jpg")) else f"{SITE}/og-image-v2.png"
            page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{gog}">
<link rel="icon" type="image/png" href="/favicon-32.png?v=2">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2">
<meta name="theme-color" content="#0d0d0d">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--bg:#0d0d0d;--fg:#ecebe7;--muted:#a0a4a9;--line:#3c4046}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 "Libre Baskerville",Georgia,serif}}
.wrap{{max-width:1180px;margin:0 auto;padding:20px 16px 60px}}
a{{color:var(--fg)}}
.band{{display:block;background:#000;border-top:4px solid #fff;border-bottom:4px solid #fff;padding:14px 16px;text-decoration:none;font-weight:700;font-size:clamp(24px,5vw,44px);color:#fff}}
.crumb{{font-size:14px;color:var(--muted);margin:18px 0 0}}
h1{{font-size:clamp(26px,4vw,40px);line-height:1.1;margin:10px 0 8px}}
.lede{{font-size:17px;max-width:760px;margin:0 0 16px}}
.genres{{font-size:14px;color:var(--muted);margin:0 0 24px;line-height:1.9}}
ul{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:22px 18px}}
li{{min-width:0;font-size:13px}}
li a{{text-decoration:none;display:block}}
li img{{width:100%;height:auto;aspect-ratio:1;object-fit:cover;background:#1a1a1a;display:block;margin-bottom:8px}}
li b,li i{{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
li i{{font-style:normal;color:var(--fg)}}
li span{{display:block;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
footer{{margin-top:48px;border-top:4px solid #fff;padding-top:16px;font-size:13px;color:var(--muted)}}
.band,h1,li b{{font-family:"Archivo Black","Helvetica Neue",Arial,sans-serif;font-weight:400}}
.crumb,.genres,li span,footer{{font-family:"Hanken Grotesk","Helvetica Neue",Arial,sans-serif}}
</style>
</head>
<body>
<div class="wrap">
<a class="band" href="/">Monthly Vinyl Releases</a>
<p class="crumb"><a href="/">Home</a> › <a href="/{gs}/">{e(g)}</a> › {e(mlabel(m))}</p>
<h1>{e(g)} vinyl releases, {e(mlabel(m))}</h1>
<p class="lede">{len(ks)} {e(g.lower())} records that first appeared at independent record shops in {e(mlabel(m))}, newest first. Open a record for previews, prices and shops.</p>
<p class="genres">Other months: {mnav}</p>
<ul>
{lis}
</ul>
<footer><a href="/{gs}/">New {e(g.lower())} vinyl</a> · <a href="/">monthlyvinyl.net</a> · Monthly Vinyl Releases is independent and not affiliated with the shops listed.</footer>
</div>
</body>
</html>
'''
            os.makedirs(os.path.join(ROOT, gs, m), exist_ok=True)
            open(os.path.join(ROOT, gs, m, "index.html"), "w", encoding="utf-8").write(page)
            arch_urls.append((url, max(info[k]["seen"] for k in ks)))
        for mdir in os.listdir(os.path.join(ROOT, gs)):  # Monate ohne Platten mehr
            f = os.path.join(ROOT, gs, mdir, "index.html")
            if MRE.match(mdir) and mdir not in bym and os.path.isfile(f):
                stub(f, f"/{gs}/")
        gp = os.path.join(ROOT, gs, "index.html")
        gpage = open(gp, encoding="utf-8").read()
        gpage = re.sub(r"<!--ARCHIVE-->.*?<!--/ARCHIVE-->",
                       lambda _: f'<!--ARCHIVE--><p class="genres" style="margin:40px 0 0">{e(g)} vinyl by month: {mnav}</p><!--/ARCHIVE-->',
                       gpage, flags=re.S)
        open(gp, "w", encoding="utf-8").write(gpage)
    print(f"genre archives: {len(arch_urls)} pages")
    try:  # Vorschaubild für neue Genres (wirkt ab dem nächsten Lauf); ohne Pillow einfach überspringen
        import og_genre; og_genre.main()
    except Exception as ex:
        print(f"og_genre übersprungen: {ex}")

    # 3. Sitemap
    urls = [f"{SITE}/"] + [f"{SITE}/{slug(g)}/" for g in genre_list]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for i, u in enumerate(urls):
        sm.append(f"  <url><loc>{u}</loc><lastmod>{today.isoformat()}</lastmod><changefreq>daily</changefreq><priority>{'1.0' if i == 0 else '0.8'}</priority></url>")
    sm.append(f"  <url><loc>{SITE}/about/</loc><changefreq>monthly</changefreq><priority>0.5</priority></url>")
    for u, last in arch_urls:
        sm.append(f"  <url><loc>{u}</loc><lastmod>{last[:10]}</lastmod><changefreq>weekly</changefreq><priority>0.6</priority></url>")
    for u, seen in sorted(sitemap_rel, key=lambda x: x[1], reverse=True):
        sm.append(f"  <url><loc>{u}</loc><lastmod>{seen[:10]}</lastmod><changefreq>weekly</changefreq><priority>0.6</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")

    # 4. llms.txt
    shops = sorted({o[0]["shop"] + " (" + o[0].get("where", "") + ", " + o[0].get("country", "") + ")" for x in recs for o in x["offers"]})
    llms = [
        "# Monthly Vinyl Releases",
        "",
        "> Independent overview of new house, techno, disco, balearic and ambient vinyl releases from record shops, updated every morning. Visitors can listen to previews, compare prices across shops and order directly from each shop. No shop affiliation, no sales on this site.",
        "",
        f"Last update: {today.isoformat()} · {len(recs)} releases from {mlabel(prev)} and {mlabel(now)}.",
        "",
        "## Pages",
        f"- [Home: all new releases]({SITE}/): interactive list grouped by shop or by date, with previews, price comparison and a shipping/customs calculator",
    ]
    llms += [f"- [New {g} vinyl releases]({SITE}/{slug(g)}/): {gcount[g]} release{'' if gcount[g]==1 else 's'}" for g in genre_list]
    llms += [
        "",
        "## Data",
        f"- [releases.json]({SITE}/releases.json): full machine-readable list (artist a, title t, label l, catalog number cat, format f, price p in the shop's currency, genre g, month m, first_seen, product url, cover, tracks tr, stock st)",
        "",
        "## Shops",
    ] + [f"- {s}" for s in shops] + [
        "",
        "## Contact",
        "- Record shops that want to be listed: see the footer on the home page.",
    ]
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write("\n".join(llms) + "\n")
    # /all/ = Startseite mit allen Tagen, immer im gleichen Design (27.11.26)
    import make_all; make_all.main()
    print(f"built: {len(recs)} releases, {len(genre_list)} genre pages: {', '.join(slug(g) for g in genre_list)}")

if __name__ == "__main__":
    main()
