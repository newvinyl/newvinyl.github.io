#!/usr/bin/env python3
"""Lädt jeden Morgen die Neuheiten-Seiten der Shops und speichert sie als kompakten Text
(Links, Bilder und Text, ohne Skripte) im Branch "shop-pages", Ordner pages/.
Grund: die geplante Claude-Aufgabe darf Shop-Seiten nicht selbst abrufen (WebFetch lässt nur
Adressen aus Benutzernachrichten zu). Sie liest stattdessen diese Dateien.
Ausgabe: <OUT>/pages/*.txt, <OUT>/pages/index.json"""
import datetime as dt, html.parser, json, os, re, sys, time, urllib.parse, urllib.request
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36"
URLS = """
https://hardwax.com/this-week/
https://hardwax.com/this-week/?page=2
https://hardwax.com/this-week/?page=3
https://www.rushhour.nl/
https://www.decks.de/decks/workfloor/lists/list.php?wo=ten&now_Sub=zh&now_Was=news&now_Date=nodate&aktuell=0
https://www.decks.de/decks/workfloor/lists/list.php?wo=ten&now_Sub=zz&now_Was=news&now_Date=nodate&aktuell=0
https://www.deejay.de/m_House/sm_News
https://www.deejay.de/m_House/sm_News/page_2
https://www.deejay.de/m_Techno/sm_News
https://www.deejay.de/m_Techno/sm_News/page_2
https://clone.nl/all/new
https://clone.nl/all/new?page=2
https://clone.nl/all/tag/Dub+Techno
https://clone.nl/all/tag/Minimal
https://clone.nl/all/tag/Tech+House
https://clone.nl/all/tag/Italo
https://clone.nl/all/tag/Ambient
https://clone.nl/all/genre/Electro
https://clone.nl/all/genre/Disco
https://clone.nl/all/genre/Acid
https://www.phonicarecords.com/new-releases
https://www.phonicarecords.com/new-releases/18
https://www.redeyerecords.co.uk/house-disco/new-releases
https://www.redeyerecords.co.uk/techno-electro/new-releases
https://www.redeyerecords.co.uk/balearic-and-downtempo/new-releases
https://www.redeyerecords.co.uk/experimental/new-releases
https://yoyaku.io/releases/
https://kompakt.fm/releases
https://kompakt.fm/releases?page=2
""".split()
# Juno: pausiert seit 17.11.26 (alle Seiten 403). Wir warten auf einen offiziellen Produkt-Feed
# (Juno-Partnerprogramm / Awin) und rufen die gesperrten Seiten bis dahin nicht mehr ab.
# Kommt der Feed, gehört Juno nach tools/shop_feeds.py (FEEDS) und der Eintrag hier wird gelöscht.
PAUSED = {"Juno Records": "waiting for official product feed (pages answered 403 since 2026-11-17)"}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "en,de;q=0.8"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")

def diagnose(ex):
    """Bei Sperre oder Weiterleitung festhalten, was der Server antwortet: Ziel der Weiterleitung,
    Server/CDN, Namen gesetzter Cookies (ohne Werte), Seitentitel und ob eine Bot-Abfrage kommt.
    Nur zur Diagnose (ist es ein Fehler in unserem Skript oder eine gewollte Sperre?), kein Umgehen."""
    h = getattr(ex, "headers", None)
    if h is None:
        return None
    d = {"code": getattr(ex, "code", None)}
    for k in ("Location", "Server", "Via", "Retry-After", "cf-mitigated", "cf-ray", "x-datadome", "x-cache"):
        v = h.get(k)
        if v:
            d[k.lower()] = v[:200]
    ck = [c.split("=", 1)[0].strip() for c in (h.get_all("Set-Cookie") or [])]
    if ck:
        d["set_cookie_names"] = ck[:10]
    try:
        body = ex.read(4000).decode("utf-8", "replace")
        m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
        if m:
            d["title"] = re.sub(r"\s+", " ", m.group(1)).strip()[:150]
        if re.search(r"cloudflare|cf-chl|challenge-platform", body, re.I):
            d["challenge"] = "cloudflare"
        elif re.search(r"datadome|captcha|are you a robot|access denied", body, re.I):
            d["challenge"] = "bot check"
    except Exception:
        pass
    return d

class Compact(html.parser.HTMLParser):
    """Text mit [link: url] / [img: url] / [audio: url], ohne Skripte, Styles und Navigation-Ballast."""
    SKIP = {"script", "style", "noscript", "svg", "head", "iframe"}
    BLOCK = {"div", "li", "tr", "p", "h1", "h2", "h3", "h4", "article", "section", "br", "td", "ul", "table"}
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.skip = base, [], 0
    def abs(self, u):
        return urllib.parse.urljoin(self.base, u.strip())
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag == "a" and a.get("href") and not a["href"].startswith(("#", "javascript:", "mailto:")):
            self.out.append(" [link: %s] " % self.abs(a["href"]))
        if tag == "img":
            src = a.get("data-src") or a.get("data-lazy-src") or a.get("src") or ""
            if src and not src.startswith("data:"):
                self.out.append(" [img: %s] " % self.abs(src))
        for k in ("data-src", "data-mp3", "data-url", "data-audio", "data-track", "src", "href"):
            v = a.get(k) or ""
            if re.search(r"\.mp3(\?|$)", v):
                self.out.append(" [audio: %s] " % self.abs(v))
                break
    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
    def handle_data(self, d):
        if not self.skip and d.strip():
            self.out.append(" " + d.strip())
    def text(self):
        t = "".join(self.out)
        t = re.sub(r"[ \t]+", " ", t)
        return re.sub(r"\n\s*\n+", "\n", t).strip()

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

def slug(u):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"^https?://(www\.)?", "", u.lower())).strip("-")[:90]

# ---------------------------------------------------------------- shops with structured data (tools/shop_feeds.py)
def shop_feeds(pdir):
    """ready-made items per shop: pages/items/<id>.json + pages/items/index.json"""
    import shop_feeds as SF
    idir = os.path.join(pdir, "items")
    os.makedirs(idir, exist_ok=True)
    idx = []
    try:   # releases that are not ours (tools/not_ours.json)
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
    for fid, shop, where, country, cur, fn in SF.FEEDS:
        e = {"id": fid, "shop": shop, "where": where, "country": country, "cur": cur, "file": "items/%s.json" % fid}
        try:
            # no pre-orders / pre-sales (user, 28.11.26): they come in once the shop lists them as available
            items = [i for i in fn(fetch) if i.get("st") != "pre" and i.get("url") not in no_urls
                     and ("%s|%s" % (i.get("a", ""), i.get("t", ""))).lower() not in no_keys
                     and nkey(i.get("a"), i.get("t")) not in no_nkeys
                     and not blocked_artist(i.get("a"), no_art)]
            json.dump({"fetched": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "shop": shop, "items": items},
                      open(os.path.join(idir, fid + ".json"), "w"), indent=1, ensure_ascii=False)
            e.update(items=len(items), playable=sum(1 for i in items if i.get("tr")))
        except Exception as ex:
            e["error"] = str(ex)[:300]
        print(e, file=sys.stderr)
        idx.append(e)
    json.dump({"fetched": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "shops": idx},
              open(os.path.join(idir, "index.json"), "w"), indent=1, ensure_ascii=False)

def main():
    pdir = os.path.join(OUT, "pages")
    os.makedirs(pdir, exist_ok=True)
    idx = {"fetched": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "pages": [], "paused": PAUSED}
    rush = []
    for u in URLS:
        e = {"url": u, "file": slug(u) + ".txt"}
        try:
            st, body = fetch(u)
            c = Compact(u); c.feed(body)
            t = c.text()
            t += "\n" + "\n".join(sorted(set(" [audio: %s]" % m for m in re.findall(r"https?://[^\s\"'<>]+?\.mp3", body))))
            open(os.path.join(pdir, e["file"]), "w", encoding="utf-8").write("SOURCE %s\nFETCHED %s\n\n%s\n" % (u, idx["fetched"], t))
            e.update(status=st, chars=len(t))
            if "rushhour.nl" in u:
                rush = sorted(set(re.findall(r"https://www\.rushhour\.nl/record/[^\s\"'<>#?]+", body)))[:40]
        except Exception as ex:
            e.update(error=str(ex)[:300])
            d = diagnose(ex)
            if d:
                e["diag"] = d
        print(e, file=sys.stderr)
        idx["pages"].append(e)
        time.sleep(1.5)
    # Rush Hour: mp3-Links stehen nur auf den Produktseiten
    found = {}
    for u in rush:
        try:
            st, body = fetch(u)
            mp3 = sorted(set(re.findall(r"https?://[^\s\"'<>]*objectstore[^\s\"'<>]+?\.mp3", body)))
            if mp3:
                found[u] = mp3
        except Exception as ex:
            if "429" in str(ex):
                break
        time.sleep(2)
    json.dump(found, open(os.path.join(pdir, "rushhour-product-mp3.json"), "w"), indent=1)
    idx["rushhour_products_checked"] = len(rush)
    shop_feeds(pdir)
    json.dump(idx, open(os.path.join(pdir, "index.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
