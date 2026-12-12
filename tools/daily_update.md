# Daily update – Monthly Vinyl (monthlyvinyl.net)

This file is the single source of truth for the daily update task. The scheduled task only says
"follow tools/daily_update.md". To add or change a shop, edit this file (commit to main); no change
to the scheduled task is needed.

Reply to the user in German (Swiss spelling, "ss" not "ß"), one short final message.

The site runs in two places with the same data file: the live website https://monthlyvinyl.net
(GitHub Pages, repo newvinyl/newvinyl.github.io, branch main) and a preview artifact
https://claude.ai/artifact/MYi1YSiJFww9TC4v8payVT. It lists new vinyl releases from several online
shops in these genres (all subgenres): House (deep, tech, minimal, acid, Chicago, Detroit …), Techno
(dub, minimal, acid, deep …), Electro, Balearic / Downtempo, Ambient, Disco / Nu-Disco / Disco Edits,
Italo Disco / Cosmic. Skip drum & bass, jungle, UK hardcore, dubstep, UK garage, hip hop, reggae, pop,
rock, jazz, soundtracks, CDs, cassettes, merchandise, books. The page's genre filter offers House,
Deep House, Tech House, Minimal, Techno, Dub Techno, Electro, Acid House, Balearic, Ambient, Disco and
Italo Disco; always tag a release with the most specific of these subgenres the shop names, so every
filter has records.

Your job: add today's new releases to releases.json, make sure as many as possible can be listened to,
and publish it to both places. Do not change the page design or code by hand (never edit index.html
yourself; only tools/build_static.py may regenerate parts of it). Other automation also commits to
this repo (GitHub Actions "Today's Digs" and "Preview check"); always pull/rebase before pushing.

## 1. Data sources to start from

Read the artifact with the Artifact tool (action "read", url above) so the publish is allowed (its page
is replaced in step 9 by the current index.html; do not reuse the saved page). Then read its data file: Artifact action "read" with the same url and path
"releases.json". Load it as JSON. Also load <dir>/releases.json from the repo. Merge both (union by
shop + url) so no item is lost; for shop-level fields (where, country, cur, blocked, note) the repo
version wins. Use the newer "fx".

## 2. Data format of releases.json

{"updated":"YYYY-MM-DD","fx":{"CHF":1,"EUR":rate,"GBP":rate,"USD":rate,"date":"YYYY-MM-DD"},"shops":[{"shop":"Hardwax","where":"Berlin","country":"DE","cur":"€","date":"new wk 40","items":[ITEM,...]}, ..., {"shop":"OYE Records","country":"DE","where":"Berlin","blocked":true,"note":"..."}]}

"country" is the ISO code of the shop's home country (CH, DE, NL, FR, UK …) and "where" its city; keep
both on every shop. "fx" = value of 1 unit of each currency in CHF.

ITEM = {"a":artist,"t":title,"l":label,"cat":catalog number or "","f":format like "12\"" / "LP" / "2×12\"","p":price number or null,"g":genre string in English using " / " between genres and " · Reissue" / " · Repress" when relevant (use these names where they fit: House, Deep House, Tech House, Minimal, Minimal House, Acid House, Chicago House, Detroit House, Techno, Dub Techno, Minimal Techno, Acid Techno, Deep Techno, Electro, Breakbeat, Balearic, Downtempo, Ambient, Disco, Italo Disco, Cosmic, Edits; never use "Lo-Fi House" — use House instead),"m":"YYYY-MM" month it first appeared,"first_seen":"YYYY-MM-DD","url":product page URL,"cover":cover image URL,"tr":[TRACK,...],"d":optional release date / week text,"st":optional stock status "in" | "low" | "pre" | "out" (only if the shop page states it: in stock / low stock or "last copies" / pre-order / sold out),"bpm":optional number,"mk":optional musical key text like "Am" or "8A"}

Only fill "st", "bpm" and "mk" when the shop page shows them; never guess. Never use a field named
"key" in items (the page uses that name internally).

TRACK is one of: {"s":side like "A1","n":track name,"u":direct mp3 preview URL} (preferred) or
{"s":..,"n":..,"yt":YouTube video id} or {"s":"","n":"Whole EP on YouTube","ytl":YouTube playlist id}
or {"s":"","n":"<title> on Bandcamp","bc":numeric Bandcamp album id,"bcu":Bandcamp album URL}
or {"s":..,"n":..,"page":product URL} (last resort, not playable on the page).

Keep every existing item (never delete; the start page shows this month and last month, older months
are on the "Past" page). Keep shop order. The same record may appear in several shops — keep each
shop's item; the page merges them into one card with a price comparison, so keep artist and title
spelled as the shop does. Shops spell the same record differently ("Various" / "VARIOUS ARTISTS",
"Title - Green Vinyl", "X Presents Title"); tools/group_keys.py (run automatically by
tools/build_static.py) detects these and writes a shared group key "gk" into the items. Never edit or
remove "gk" by hand; if two different records were merged or one record still shows twice, fix the
rules in tools/group_keys.py. Keep any extra fields other automation added to items (e.g. preview-check
fields); do not remove them.

## 3. Exchange rates

Look up today's EUR→CHF, GBP→CHF, USD→CHF and PLN→CHF rates (WebSearch, e.g. "EUR CHF exchange rate today"; a
central bank or major financial site). If you find clear current values, update "fx" with them and
today's date; otherwise leave "fx" unchanged.

## 4. Shops

IMPORTANT – where the pages come from: in a scheduled task WebFetch refuses shop URLs
(PROVENANCE_REQUIRED). Therefore a GitHub Action fetches all pages listed below every morning
(~06:10 Zurich) and stores them as compact text on branch "shop-pages":
`git fetch origin shop-pages && git worktree add ../shop-pages origin/shop-pages` (or
`git show origin/shop-pages:pages/index.json`). pages/index.json lists every URL with its file name,
HTTP status or error and the fetch time; each pages/<file>.txt starts with "SOURCE <url>" and contains
the page text with [link: …], [img: …] and [audio: …] markers (absolute URLs). Read these files
instead of calling WebFetch. pages/rushhour-product-mp3.json maps Rush Hour product pages to their
mp3 URLs. Use the files only if their FETCHED date is today; if a page has an error or is missing,
skip that page for today and name it in the final message. When an entry has an "error", it may also
carry "diag" (HTTP code, redirect target "location", server/CDN, cookie names, page title, "challenge"
if a bot check answered). Quote the short form in the final message (e.g. "Phonica: 307 → <location>"
or "Deejay.de: 403, Cloudflare-Abfrage") so the user can tell a fixable script problem (redirect to
another address, cookie or consent page) from an intended block. Never work around a block (no
proxies, other IPs, fake browsers or captcha solving); a plain redirect or cookie problem may be fixed
in tools/fetch_pages.py, but only after telling the user what the diag showed.

If pages/index.json is not from today (GitHub often starts the scheduled Action hours late or
skips it), start the Action yourself and wait for it. Do not finish with "0 new releases" before
doing this:
1. Start it: GitHub MCP tool actions_run_trigger (method "run_workflow", owner "newvinyl", repo
   "newvinyl.github.io", workflow_id "shop_pages.yml", ref "main"). If that tool is not available
   or fails, append one line "requested <UTC time>" to tools/shop_pages_request.txt, commit it
   (author "Claude" / noreply@anthropic.com, message "Request shop pages <date>"), pull --rebase and
   push to main; the push starts the Action.
2. Wait in one background shell loop (the Action takes 10–15 minutes), e.g.
   `until git fetch -q origin shop-pages && git show origin/shop-pages:pages/index.json | grep -q "\"fetched\": \"$(date -u +%F)"; do sleep 60; done`
   with a limit of 45 minutes. pages/items/index.json is written by the same run.
3. If the pages are still not from today after 45 minutes, stop without publishing and say so
   clearly in the final message (it must not look like a normal day without new records). Do not try WebFetch, curl or Python
requests for shop pages. Extract the release data exactly as it appears in the text (artist, title,
label, cat. no., format, price, product link, cover image, audio links); never invent anything.
When a shop is added, add its URLs to URLS in tools/fetch_pages.py.

Pages per shop (only those that are in the saved files are read; "next page" = the ?page=2/3 files):

- Hardwax (Berlin, DE): https://hardwax.com/this-week/ and ?page=2, ?page=3. Direct mp3s at
  media.hardwax.com/audio/ID_SIDE.mp3 (use the vinyl links, not "_clip"). Price €.
- Rush Hour (Amsterdam, NL): https://www.rushhour.nl/ (new releases with week numbers; prices usually
  not shown → null; store the week as "d"; skip pre-orders, see step 5). Rush Hour only tags coarse genres; use its Disco / Italo / Electro /
  Ambient / Balearic tags where given. Direct mp3s from the product pages are in
  pages/rushhour-product-mp3.json (objectstore.true.nl/rushhourrecords:files/tracks/…).
- Decks.de (DE): https://www.decks.de/decks/workfloor/lists/list.php?wo=ten&now_Sub=zh&now_Was=news&now_Date=nodate&aktuell=0
  (house) and the same with now_Sub=zz (techno); the page sometimes breaks after one entry — take what
  is there.
- Deejay.de (Wiesbaden, DE): https://www.deejay.de/m_House/sm_News and
  https://www.deejay.de/m_Techno/sm_News (page 1 and /page_2). Take releases whose shown date lies within the
  last 7 days (Europe/Zurich, but not before 2026-11-16) and that are not in releases.json yet, so a
  missed day is caught up the next morning (9.–12.11. were lost with the old "yesterday or today"
  rule); skip pre-orders (later dates, "ships from …", "collecting"). Price €. Style
  tags: House+Deep → Deep House, House+Minimal → Minimal House, House+Tech → Tech House, House alone
  → House, Techno → Techno (Techno+Minimal without House → Minimal Techno), Electro → Electro, Disco
  → Disco, Breaks → Breakbeat; join several with " / "; add " · Reissue" if tagged Classics. Format
  "12inch"/"excl" → 12", "2x12inch" → 2×12", "LP" → LP. "In Stock" → "st":"in"; "ships from …" or
  "collecting" = pre-order → skip. No direct mp3s: store tracks as {"s":side,"n":name,"page":product URL}
  and let step 6 find previews. The shop entry must not carry "blocked"/"note".
- Clone (Rotterdam, NL): https://clone.nl/all/new and ?page=2. Also the subgenre lists (sorted newest
  first, with release dates; take releases dated within the last 7 days, page 1 only):
  https://clone.nl/all/tag/Dub+Techno (→ "Dub Techno"), https://clone.nl/all/tag/Minimal (→
  "Minimal"), https://clone.nl/all/tag/Tech+House (→ "Tech House"), https://clone.nl/all/tag/Italo
  (→ "Italo Disco"), https://clone.nl/all/tag/Ambient (→ "Ambient"), https://clone.nl/all/genre/Electro
  (→ "Electro"), https://clone.nl/all/genre/Disco (→ "Disco", skip soul/funk),
  https://clone.nl/all/genre/Acid (→ "Acid House" if house-based, "Acid Techno" if techno-based). Put
  the list's subgenre into "g" (join several with " / "); future release dates = pre-order → skip. Direct
  mp3s follow https://clone.nl/platen/mp3/ITEMID/<track label as listed, e.g. "1 Meteora">.mp3
  (URL-encode the label; ITEMID is the number in itemNNNNN.html).
- Phonica (London, UK): https://www.phonicarecords.com/new-releases and /new-releases/18 (price £;
  genre pages are blocked by robots, do not use them; skip merchandise). No direct mp3s.
- Redeye Records (London, UK): https://www.redeyerecords.co.uk/house-disco/new-releases,
  https://www.redeyerecords.co.uk/techno-electro/new-releases,
  https://www.redeyerecords.co.uk/balearic-and-downtempo/new-releases (→ "Balearic" / "Downtempo")
  and https://www.redeyerecords.co.uk/experimental/new-releases (only its ambient releases →
  "Ambient") (price incl. VAT £; only in-stock → "st":"in"). Store the first clip
  https://sounds.redeyerecords.co.uk/IMAGEID.mp3 (IMAGEID = number in the cover URL
  /imagery/IMAGEID-2.jpg) as track {"s":"","n":"Preview","u":…}. The Preview check Action then reads
  each product page and replaces it with one clip per track (IDb.mp3, IDc.mp3 …) and the full tracklist.
- Yoyaku (Paris, FR): https://yoyaku.io/releases/ (genres listed per release; skip items whose image
  upload path is older than the current year unless clearly a current-year reissue). No direct mp3s.
  Use the product page links containing "/release/", never add-to-cart links.
- Kompakt (Cologne, DE): https://kompakt.fm/releases and https://kompakt.fm/releases?page=2 — take
  product URLs, covers, artist, title, label, cat no., format and € price from the list; assign genres
  only if the page or the product page names them, otherwise use the label's known style
  conservatively (e.g. Kompakt → Techno / Minimal) or skip the item. Skip CDs and merchandise.
- Juno Records (London, UK): PAUSED since 2026-11-17. All Juno pages answered 403, so
  tools/fetch_pages.py no longer fetches them (listed under "paused" in pages/index.json). We wait for
  an official product feed (Juno affiliate programme / Awin); when it exists it goes into
  tools/shop_feeds.py like the other structured shops. Until then: do not look for Juno pages, do not
  report Juno as an error or as "skipped"; keep all existing Juno items unchanged (they still count
  for price comparison and step 6). In the final message write only "Juno: wartet auf Feed".

- Shops with structured data (no page reading): the Action already turns their product data into finished items
  in pages/items/<id>.json, listed in pages/items/index.json with shop name, city ("where"), country, currency and
  item count (or "error"). Currently: Vinyl Underground (Northampton, UK, £), Sound Metaphors (Berlin, DE),
  Discos Paradiso (Barcelona, ES), Syncrophone (Paris, FR), Betino's (Paris, FR), Bordello A Parigi (Amsterdam, NL),
  Diggers.fr (FR), Carpet & Snares (Lisbon, PT), KMA60 (Paris, FR), Side One (Warsaw, PL, zł), SoundGround (Sofia, BG),
  Divert Records (Bratislava, SK), Ultrasuoni (Rome, IT), Rubadub (Glasgow, UK, £). For each entry: if the shop does not exist in releases.json yet, add it (after the last shop
  before OYE Records) as {"shop", "where", "country", "cur", "items": []} from the index. Then add every item whose url
  is not yet in that shop (also skip it if the same artist + title is already in that shop), with "m" and
  "first_seen" as usual; for existing urls update "p" and "st", and copy "cid" if the existing item has none ("cid" = the shop's cart id, used by the bag's one-click checkout; never remove it). Take the items as they are – do not change their
  genres, tracks or covers. If index.json is missing, not from today, or a shop entry has "error", skip that shop for
  today and name it in the final message. These items already have direct mp3 tracks where the shop offers them;
  items without tracks go through step 6 like all others.

Blocked shops stay blocked: OYE Records Berlin (product links and covers on its new-releases page
cannot be read). Swiss shops were checked (Plattfon Basel blocks automated reading; Six Pack, Sihl
Records, Panthera, Zero Zero, Ex Libris, cede.ch have no readable list of new house/techno records) —
do not add them unless one clearly offers a readable new-releases list; if so, add it as a new shop
with "country":"CH".

Only use data that is actually on the pages; never invent prices, dates, tracks, genres or URLs. If a
WebFetch answer looks inconsistent (old years like 2020, empty urls), discard it. If a site refuses
automated access or fails (including 403 or rate limits), skip it for today, leave its items as they
are and do not retry that page. Do not work around a blocked site.

## 5. New vs. existing

Never add pre-orders / pre-sales (user rule, 28.11.26): skip every release the shop shows as pre-order,
pre-sale, presale, forthcoming, upcoming, coming soon, expected, "ships from …" or with a future release date. It is
added later as a normal new release on the day the shop shows it as available. The structured-shop items
(pages/items) are already filtered.

Never add a release listed in tools/not_ours.json (match by url or lower-case "artist|title"); the user removed
these because they are not our genres. If one is still in releases.json or in the artifact data, remove it.
Its "artists" list blocks every release of that artist (also as one name of a split / collab).

No well-known reissues of big records or big artists (user rule, 06.12.26; trigger: Portishead – Dummy, trip hop
classic from Vinyl Underground tagged Downtempo / Electro). The feed is for DJs, scene people, promoters and radios
like NTS. Skip a release when BOTH apply:
- it is a reissue / repress / remaster / anniversary edition / "best of" of an album or artist known far beyond
  DJ culture (chart albums, household names, e.g. Portishead, Massive Attack, Air – Moon Safari, Leftfield – Leftism,
  Michael Jackson, Gorillaz), typically on a major-label catalogue (Universal / UMC / Polydor / Island / Virgin,
  Sony / Columbia / Epic / RCA / Arista, Warner / Rhino / Parlophone / Atlantic, Demon, Music On Vinyl), and
- it is not a DJ record (LP album of songs, trip hop, pop, rock, soundtrack, not made for the dance floor).
Keep: new releases on big labels (e.g. XL, Warp, Ninja Tune), and sought-after reissues of scene records (Rush Hour,
Dark Entries, Drexciya, Model 500, Chicago / Detroit house, italo, cosmic, rare disco 12"s). If unsure, leave it out
and name it in the final message under "Bewusst ausgelassen (grosse Nachpressung)", so the user can decide. Never pick
such a release for Today's Digs or Instagram. When the user confirms one, add it to tools/not_ours.json (items, or
"artists" for a whole artist).

A release is new if no existing item in that shop has the same url or the same artist + title. For
each new one add an ITEM with "m" = current month (YYYY-MM, Europe/Zurich) and "first_seen" = today.
For existing items you see again today, update "p" and "st" if the page shows new values (a pre-order
whose release date has passed and is shown as available → "in"), and refine "g" if the shop now names
a more specific subgenre (keep " · Reissue" / " · Repress").

Track names corrected by hand (label/artist request) win over the shop text, also for new items of the same
release in other shops: Skee Mask – Peacemanagement (Ilian Tape ISS013) B1 = "Messedub" (not "Messdub"; label, 27.11.26).
Torre – "Amindoné/Dis-Moi" (Musiq Voyage MV 005; not "Amidoné" as in Betino's title), track "Amindoné"; hint from a
listener, user 12.12.26. Same spelling for this release in every shop.

## 6. Make releases listenable

For every item (new or existing, current month first) that has no track with "u", "yt" or "ytl":
(a) if the same artist + title exists in another shop with playable tracks, copy those tracks;
(b) otherwise search YouTube with WebSearch (allowed_domains ["youtube.com"], query "<artist> <title>"
plus label if helpful) and use a result only if its title clearly names this artist and this release
or one of its tracks. Use youtube.com/watch?v=ID as {"yt":ID} and official album playlists
(list=OLAK5uy_… or a label playlist named after this release) as {"ytl":ID}. Never guess IDs. Do at
most 40 YouTube searches per run; new items first.
(c) if YouTube has nothing, search Bandcamp (WebSearch, allowed_domains ["bandcamp.com"]); use an album page only
if it clearly is this release (artist / label + title). Store {"bc":album id,"bcu":url} when the numeric album id is
known (item_id in the page's bc-page-properties, or album=… in its embed code); otherwise only {"bcu":url}.
Since 07.12.26 (user) the start page also shows records without any mp3 when they have "yt", "ytl", "bc" or "bcu":
play opens a YouTube / Bandcamp player inside the cover (bcu without id opens the Bandcamp page). Records with
none of these stay hidden, so step 6 matters most for today's really new records.

## 7. Write

Set "updated" to today's date (YYYY-MM-DD). Write releases.json (valid JSON, UTF-8, indent=1,
ensure_ascii=False). Check it parses (python3 -m json.tool) before publishing.

## 8. Publish to the live website

Inside <dir>: copy your releases.json over <dir>/releases.json, run `python3 tools/build_static.py`
(regenerates the crawlable list in index.html, genre pages, /r/ release pages, sitemap.xml, llms.txt).
Do not change any other file by hand; never delete CNAME, .nojekyll, favicon-32.png,
apple-touch-icon.png, og-image.png, og-image-v2.png, robots.txt, BingSiteAuth.xml or tools/. If the build script
fails, still publish releases.json alone and report the error. If nothing changed, skip this step.
Otherwise `git add -A`, commit with author name "Claude" and email "noreply@anthropic.com" and the
message "Daily update YYYY-MM-DD: N new releases", `git pull --rebase origin main` (rerun the build
script and recommit if releases.json changed in the rebase), then `git push origin main` (GitHub
Pages publishes only from main). If the push fails, retry once. Then verify: `git fetch origin` and
check that origin/main contains your commit. If it does not, say so clearly in the final message —
never report success without this check.

**Start "Today's Digs" right after the verified push (required, since 10.11.26).** The large daily-update
push does NOT start the Action by itself, and its scheduled fallback often runs hours late. So:
1. GitHub MCP tool actions_run_trigger (method "run_workflow", owner "newvinyl", repo "newvinyl.github.io",
   workflow_id "digs.yml", ref "main").
2. If that tool is not available or fails: append one line "requested <UTC time>" to tools/digs_request.txt,
   commit it alone (author "Claude" / noreply@anthropic.com, message "Request Today's Digs <date>"),
   pull --rebase and push to main; this small push starts the Action.
Do not wait for the render. Mention in the final message whether the Action was started.

## 9. Republish the preview artifact

The artifact shows the CURRENT start page of the website (user decision 30.11.26), never an old saved copy.
After step 8 (and after the last pull), build the page file from the repo's index.html:
`sed -e 's#fetch("/releases.json"#fetch("releases.json"#' -e 's#fetch("/genre_rank.json"#fetch("genre_rank.json"#' <dir>/index.html`
and delete the one long line that holds `<details class="seo">` (crawler-only list, its /r/ links do not
work in the artifact). Save the result in the scratchpad as preview/index.html and read it completely before
publishing. Artifact publish with url https://claude.ai/artifact/MYi1YSiJFww9TC4v8payVT, file_path =
that preview/index.html, files = {"releases.json": "<dir>/releases.json", "genre_rank.json":
"<dir>/genre_rank.json"}. Do not pass favicon/icon files or capabilities. If the publish reports a
conflict, re-read and merge, then publish again.

## 10. Final message (German)

One short line: new releases per shop, how many items became playable, whether fx was updated,
whether the website push succeeded (verified), and which shops were skipped and why.

Count two things separately (user, 07.12.26): "wirklich neu auf der Website" = records whose earliest
first_seen across all shops (grouped by "gk" after tools/build_static.py, else artist + title) is today –
only these appear under "Fresh today"; and "nur neuer Shop für bekannte Platte" = items added today to a
shop for a record already on the site from an earlier day. Never report the second kind as new releases.
If nothing is really new today, say so plainly ("heute keine neue Platte auf der Website").
