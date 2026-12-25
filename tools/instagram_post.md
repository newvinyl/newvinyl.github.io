# Instagram – tägliche Vorschau und Posting von «Today's Digs» und Karussell «Fresh today» (@monthlyvinyl)

Einzige Quelle für die tägliche Instagram-Aufgabe. Sprache gegenüber dem Nutzer: Deutsch, Schweizer
Schreibweise (ss statt ß), kurz und sachlich.

**Kürzel des Nutzers (26.12.26):** «pdt» = Platte des Tages vorbereiten und Vorschau schicken; «dd» = Today's Digs (Daily Digs) vorbereiten und Vorschau schicken. Gepostet wird weiterhin erst nach dem OK.

**Grundregel: Nie posten ohne ausdrückliches OK des Nutzers.**

**Zweite Grundregel: Nur Platten posten, die auf monthlyvinyl.net unter «Fresh today» stehen** – also
`first_seen` = heute in `releases.json` (frühestes Datum über alle Shops). Die automatischen Videos halten das
ein; bei allem, was von Hand gewählt wird (Nutzerwunsch), vor dem Posten prüfen. Eine Platte, die
Besucher auf der Startseite nicht finden, wird nicht gepostet (27.10.26: TRANSPAC war seit dem 4.10. bei Redeye). Zuerst immer eine Vorschau
(Video, Caption, Markierungen) schicken. Gepostet wird erst, wenn er in derselben Unterhaltung
zustimmt. Änderungswünsche zuerst umsetzen und neu vorlegen.

**Filter lockern, wenn sonst kein Digs entsteht (Nutzer, 25.12.26: «Falls alle durch die Filter fallen, lockern wir die
Filter entsprechend»).** Findet `tools/digs.py` keine 3 Platten, lockert es selbst stufenweise (`LOOSEN`), nur so weit wie nötig:
1. dasselbe Label zweimal erlaubt, 2. Platte heute neu in einem Shop, aber bis 3 Tage früher schon in einem anderen Shop,
3. bis 14 Tage früher, 4. grosse Katalog-Reissues erlaubt. **Nie gelockert:** Sony, Second-hand, Hörprobe, schon gepostet.
Die Stufe steht im Action-Log («LOOSEN filters») und in `92h6fy/history.json` (`loose`); in der Vorschau nennen, welche
Regel gelockert wurde und für welche Platte. Scheitert das Digs am Morgen nur an fehlenden Hörproben (25.12.26: Yoyaku,
Hörproben kamen erst mit der Hörproben-Prüfung um 18:14), nach der Hörproben-Prüfung erneut starten.

**Dritte Grundregel: Respekt vor dem Cover.** Das Artwork gehört Artist, Label und Designer. Darum:
- Das Cover wird nicht verfremdet, sondern unverändert gezeigt.
- Ist der Cover-Designer bekannt (Bandcamp-Credits, Discogs «Artwork By»/«Design»), kommt eine Zeile
  `Cover art: <Name>` bzw. `Cover art: @handle` (Handle nur verifiziert, siehe Schritt 2) in die Caption.
- Bittet jemand (Artist, Label, Designer) darum, ein Video zu löschen: sofort entfernen, ohne Diskussion, freundlich
  bestätigen und dem Nutzer melden.

**Vierte Grundregel: Keine Releases, bei denen Sony Music die Rechte hält (seit 10.11.26).** Instagram sperrt
solche Reels in 9 Regionen, u. a. USA. `tools/digs.py` (auch Karussell, Wochenrückblick) filtert über
`tools/rights_block.json` (Sony-Labels wie Columbia, Epic, RCA, Arista, Legacy, Ministry Of Sound, Deconstruction,
Ultra, The Orchard, AWAL …, dazu Artists und Titel). Zusätzlich in der Vorschau jede Platte prüfen: Reissues,
Edits, Remixe und Bootlegs bekannter Hits → Rechteinhaber des Originals suchen (Discogs «Phonographic Copyright ℗»,
«Licensed From», «Copyright ©»). Gehört er zu Sony: nicht vorlegen, sondern ersetzen (bei Digs `92h6fy/reel_request.json`,
beim Karussell neu rendern) und den Fall in `rights_block.json` ergänzen. Meldet der Nutzer eine Sperre, den Release
dort sofort eintragen.

**NUR 29.11.–2.12.26: Syncrophone pausieren (Nutzer, 29.11.26).** Wir hatten am 28.11. einen Austausch mit Syncrophone;
4 Tage lang Syncrophone weder zeigen noch erwähnen noch markieren (Digs, Karussells, Snack, Wochenrückblick, Stories). Steht eine
Syncrophone-Platte im Digs: vor dem Vorlegen per `92h6fy/reel_request.json` durch eine Platte eines anderen Shops ersetzen
(gleiches Genre, z. B. House) und `digs.yml` mit `force: true` neu starten. Ab 3.12.26 wieder normal.
**Allgemein (Nutzer, 29.11.26):** Ist ein Shop pausiert und steht eine seiner Platten im Digs, die Platte ohne Rückfrage
selbst durch eine frische Platte desselben Genres aus einem anderen Shop ersetzen (Reihenfolge sonst beibehalten), neu
rendern und erst dann die Vorschau schicken; den Ersatz in der Vorschau nennen.

**Bilder ohne URL (Nutzer, 01.12.26):** In keinem Bild und Video steht mehr «monthlyvinyl.net» (Instagram mag keine Werbung).
Digs: oben links TODAY'S DIGS, rechts das Datum; «Available at <Shop>» gleich gross wie das Datum. Karussell: unten «Available at <Shop>».
Wochenrückblick: «Available at <Shop>» statt URL. Stories: Datum oben rechts, unten «Available at <Shop>». Immer «Available at», nie «Sold by» (Nutzer, 01.12.26). Typo wie die Website: Artist Archivo Black, Titel Libre
Baskerville kursiv, Kleintexte Hanken Grotesk. **Artist und Titel in der Schreibweise des Shops** (Gross-/Kleinschreibung
unverändert, nicht mehr versal; Nutzer, 02.12.26 – gilt für Website und Instagram).
**Zeilenabstand (Nutzer, 02.12.26):** Artist- und Titelzeile klar getrennt, Buchstaben verschiedener Zeilen berühren sich nie (Abstand aus den Schriftmetriken, inkl. Unterlängen und Akzente). **Enger und gleichmässig (Nutzer, 06.12.26):** Grundlinie zu Grundlinie 0.86 × Artist-Grösse; nur wenn sich die echten Unterlängen des Artists und die Ober-/Akzenthöhe des Titels näher als 12 px kämen, grösser.
**Katalognummer und Genre (Nutzer, 02.12.26):** Nach dem Label steht die Katalognummer (`digs.label_cat`, z. B. «Key Vinyl 063»,
«Rawax RAWAXS027») – in Today's Digs und in allen Karussells. Today's Digs zeigt zudem das Genre (erstes Genre des Shops).
Der Wochenrückblick bleibt wie er ist (ohne Katalognummer/Genre), nur die Platten drehen dort ebenfalls.
**Kein Zoom, Platten drehen (Nutzer, 02.12.26):** In allen Videos (Digs, Karussell, Platte des Tages) kein Zoom/Push-in mehr –
das Cover ist immer ganz zu sehen. Fotos, die die Platte bzw. das Label zeigen (z. B. Hardwax), werden nie beschnitten
(`coverlife.autocrop` lässt sie unverändert) und die Platte dreht sich im Original-Tempo 33⅓ rpm (`coverlife.spin`,
`record_disc`); der Hintergrund bleibt stehen. Ragt die Platte schon im Shop-Foto über den Rand, dreht sie nicht.
**Today's Digs: nur die laufende Platte dreht (Nutzer, 06.12.26).** Die anderen Platten stehen still (an ihrem letzten
Winkel), solange ein anderer Track läuft (`digs_oneview.render`).
**Qualität muss perfekt sein (Nutzer, 07.12.26):** Alles, was nach aussen geht, muss einwandfrei sein. Das Digs vom 7.12.
wurde nach dem Posten wieder gelöscht: die erste Platte wabbelte beim Drehen und mehrere Covers waren unscharf (Shop-Bilder
mit 140–150 px hochgezogen). Darum: nur Covers ab ca. 1000 px (sonst hochaufgelöste Quelle in `tools/cover_override.json`,
z. B. Bandcamp `_10.jpg`) und vor jeder Vorschau die Videos auf Schärfe und ruhiges Drehen prüfen. Das Wabbeln kam von einer
ungenauen Plattenmitte (256-px-Analyse); `coverlife._refine_disc` misst sie seit 7.12.26 in voller Auflösung (< 0.2 px).
**Keine Platte in schwarzer Hülle drehen (Nutzer, 07.12.26):** Zeigt das Bild die Platte/das Label in bzw. auf einer
(schwarzen) Fläche, die wie ein Cover wirkt, sieht das Drehen fake aus («als würde sich ein Teil des Covers drehen»).
Solche Platten nicht als Platte des Tages (und nicht im Digs) wählen, sondern eine andere nehmen (7.12.: Radial – A Cloudless Sky ersetzt).
**Cover immer identisch mit dem Shop-Bild (Nutzer, 07.12.26, ohne Ausnahme):** Wir erwähnen die Shops – sie sollen sich nicht
ärgern und die Käufer nicht verwirrt werden. Zeigt der Shop ein anderes Bild als Bandcamp/Label (z. B. Chris Stussy – Lost, Found
& Forgotten: Vinyl Underground Himmel mit Drachen, Bandcamp Tempeldach), die Platte NICHT posten. Eine hochaufgelöste Quelle nur
verwenden, wenn sie genau dasselbe Bild zeigt.
**Erste Vinyl-Ausgabe ist ok (Nutzer, 07.12.26):** Meist erscheint das Vinyl zuerst, dann digital. Ist die Musik schon früher
digital erschienen, darf die Platte trotzdem gepostet werden, wenn sicher ist, dass es die **erste Vinyl-Ausgabe** ist (Bandcamp/Label/
Discogs: kein früheres Vinyl, kein «repress»/«reissue»). Lässt sich das nicht sicher klären, nicht posten bzw. in der Vorschau klar sagen.
**Abwechslung bei den Genres (Nutzer, 07.12.26):** Nicht immer Techno; wenn möglich auch Ruhiges, Ambient oder House.
**Signature-Farbe Gelb #fbed4f (Nutzer, 06.12.26):** Gelb ist unsere Signature-Farbe, auf Instagram und auf der Website (Mint #8fd3b0 dort überall durch Gelb ersetzt, `--neon`). Kein Mint mehr in neuen Designs.
**Karussell-Regel (Nutzer, 01.12.26):** nie weisser Hintergrund, Schrift immer gelb (`yellow_ground()` in genre_carousel.py).

**Platte des Tages: nur ausgestaltete Covers (Nutzer, 22.12.26, gilt immer):** Für die Platte des Tages nur Platten, deren
Cover über die ganze Fläche gestaltet ist (Foto, Grafik oder Typo randlos über das ganze Quadrat, z. B. Mr. G – RSD 2021
Unreleased Gemz Vol. 3). Nie ein Foto der Platte oder des Labels, keine weisse/schwarze Fläche, keine Standardhülle mit Loch
(Nutzer: «Solche nie», z. B. Mood II Swing – Penetration (Groovin GR-12142, weisses Label auf Schwarz) und Laurent – Lost in
Millenia (Label auf Weiss)). **Immer Covers in Top-Auflösung** (Nutzer, 22.12.26): mind. ca. 1000 px; ist das Shop-Bild
kleiner, eine hochaufgelöste Quelle desselben Covers suchen (Bandcamp `_10.jpg`, Label, anderer Shop, Juno `full`) und in
`tools/cover_override.json` eintragen, sonst die nächste Platte nehmen.
Das Karussell-Design der Platte des Tages ist das vom 16.12.26 (Operator – Island Nights), nicht das Beat-Reel, seit
22.12.26 als Stil **«flow»** (`"style": "flow"` in `carousel_pick.json`, `flow_slide` in genre_carousel.py, `tools/flow_bg.py`):
Cover flach auf dem Hintergrund, ohne Schatten und ohne Effekt; nur der Hintergrund bewegt sich langsam fliessend, kaum
wahrnehmbar, ein Zyklus pro Slide, kein Takt, kein Zoom, kein Ein-/Ausblenden. Effekt nach Cover: Farbraster (flache
Grafik), Licht und Korn (Foto), beides (Verläufe). Dunkles Cover: Hintergrund = dunkelste Cover-Farbe; helles Cover: Farbe wie
bisher. Zeile unter dem Titel: Label + Katalognr. · Datum · Format, kein Genre. Immer der ganze Release, pro Track eine
Slide (Karussell-Beitrag). Erster Post: Mr. G – RSD 2021 Unreleased Gemz Vol. 3, https://www.instagram.com/p/DhQq29ElRYz/ Gibt es keine frische Platte mit ausgestaltetem Cover, an dem Tag keine Platte des Tages.

**PLATTEN OHNE COVER WIEDER ERLAUBT (Nutzer, 11.12.26: «Es dürfen auch Platten ohne Cover sein. Diese Regel wieder
verwerfen.») – gilt vor allen älteren Regeln unten («keine Platten-Fotos», «keine Platte in schwarzer Hülle»):** Zeigt das
Shop-Bild die Platte/das Label statt eines gedruckten Covers, darf die Platte ins Digs. Ein echtes
Cover hat Vorrang, wenn es eines gibt (`get_cover_strict`). Mindestgrösse 300 px bleibt.
**In Today's Digs dreht sich NIE eine Platte (Nutzer, 11.12.26)** – auch keine Platten-Fotos (z. B. Platte ohne Cover in
quadratischer Fläche). Alles steht still (`digs_oneview.render`, `DIGS_V` 14). Ersetzt die Dreh-Regeln vom 02.12./06.12.26 für das Digs.

**REGELN GELOCKERT (Nutzer, 08.12.26: «sonst haben wir täglich Probleme») – gilt vor allen älteren Cover-Regeln unten:**
- **Cover ab 300 px** überall (Digs `COVER_MIN` in digs.py, Karussell/Platte des Tages in genre_carousel.py; vorher 500 bzw. 450).
- **Cover aus anderem Shop/Bandcamp erlaubt:** das schärfste Bild derselben Platte (eigener Shop, `cover_override.json`,
  sonst ein anderer unserer Shops). Es muss NICHT mehr exakt das Bild des genannten Shops sein (`get_cover_strict`).
- **Platte des Tages: Artist ODER Label markierbar** genügt (`record_of_day.py`), nicht mehr beide.
- Weiterhin: keine Fotos der Platte/des Labels in schwarzer Hülle (nicht gelockert), keine Nachpressungen, kein Sony,
  nur Fresh today, Qualität prüfen.

**ZURÜCK ZUR VERSION VOM 4.12.26 (Nutzer, 08.12.26: «Die neue Idee funktioniert nicht»):** Today's Digs wieder im
Design «one view» (`tools/digs_oneview.py`, `DIGS_V` 13): **3 Platten** à 15 s, drei verschiedene Labels, die laufende
Platte gross, `known_first()` wieder aktiv (bekanntester markierbarer Artist vorne, nie Ambient). Die Designs «Fresh today»
(06.12.) und «Design 2» (07.12.) unten gelten NICHT mehr. Weiter gelten die Regeln vom 6./7.12. zur Qualität: nur die
laufende Platte dreht, Zeilenabstand, Cover identisch mit dem Shop-Bild (`get_cover_strict`, mind. **500 px**, da das
grosse Cover 584 px zeigt; sonst identische hochaufgelöste Quelle in `cover_override.json`), keine Platten-Fotos.
Erster Lauf: 08.12.26 (Digs neu gerendert, Fresh-today-Video vom 8.12. nicht gepostet).

**(Nicht mehr gültig seit 08.12.26) Design 2 «Fresh today» (Nutzer, 07.12.26, `tools/digs_fresh.py`, `DIGS_V` 12) – ersetzt das Design vom 06.12.26:**
Die Startansicht bleibt stehen (nichts swipt, kein Zoom, keine gelbe Kontur, keine drehenden Platten): «Fresh today» +
«N RECORDS», **6 Covers** im 2×3-Raster über den ganzen 9:16-Bildschirm (Website-Abstände 44/22 px), Datum darunter.
Die Platten laufen in **zufälliger, spielerischer Reihenfolge** (`order()`: nie die nächste in Leserichtung, nie ein direkter
Nachbar, kein regelmässiges Muster, nie Ambient zuerst), **je 5 s**. Die laufende Karte **dreht sich wie auf der Website**
(rotateY mit Perspektive, 0.55 s) und zeigt die Rückseite: Artist, Titel kursiv, Label + Katalognr. · Format, Trackliste
(laufender Track gelb mit ▶), «Available at <Shop>»; dann zurück. Total ca. 31 s, Startbild = Raster.
**Cover-Regeln im Skript (`get_cover_strict`):** nur das Bild des genannten Shops, mindestens **300 px** (Nutzer 07.12.26:
im Raster vertretbar; 240 px wird weich), sonst ein identisches hochaufgelöstes Bild aus `cover_override.json` (wird
automatisch auf «gleiches Bild» geprüft), nie ein Foto der Platte selbst. Gibt es keine 6, werden es 4.

**Altes Design «Fresh today» (Nutzer, 06.12.26, `tools/digs_fresh.py`, ersetzt `digs_oneview`):** Ziel: näher an der Website
(Wiedererkennung) und keine Platte hervorheben – alle bekommen gleich viel Fläche und Zeit. **4 Platten** à 11 s (4 Labels).
Titelseite = Startbild: «Fresh today» (gelb, Archivo Black) links, rechts «N RECORDS» (grau) = Anzahl unter «Fresh today»
auf der Website (`fresh_count()` in digs.py, gleiche Gruppierung wie index.html), darunter die Covers im 2er-Raster mit den
Abständen der mobilen Website (44 px Rand, 22 px Abstand), Datum grau darunter. Kein Logo, keine Linie, keine URL.
Dann jede Platte allein über die volle Breite (992 px), darunter Artist, Titel (kursiv), eine graue Zeile Label + Katalognr.
· Format · Shop, Fortschritt in 4 Teilen. Kein Track-Name, kein Genre, kein Equalizer. Am Schluss zurück zum Raster. **Kein Zoom (Nutzer, 06.12.26):** Raster und Einzelansicht wechseln per Ausblenden/Einblenden (nacheinander, keine Doppelbelichtung), zwischen den Platten seitliches Schieben.
`known_first()` wird nicht mehr verwendet (keine Platte bevorzugen); «nie Ambient zuerst» bleibt.
**Fresh today: nur markieren, keine Mitautoren/Collabs (Nutzer, 06.12.26).** Shops generell nur markieren, nie als Collab einladen.
Erster Post im neuen Design: 06.12.26, https://www.instagram.com/reel/Dgm-S08h7GP/

**Beat-Reel Design 5 (Nutzer, 19.12.26) – ersetzt die feste Abfolge von Design 4:** Jede Animation ist einzigartig,
das Cover gibt die Elemente vor, die Musik die Bewegung. `tools/beat_reel/analyze.py`:
- **Cover lesen:** Farben, Elemente (Buchstaben, Wörter, Formen, Flächen; bei Fotos Kacheln/Streifen), Charakter
  typografisch / grafisch / Foto, Symmetrie, Diagonalen, Kreise, Streifen. Jedes Element wird ein Sprite aus den
  unveränderten Cover-Pixeln. Typografisch → Spiel mit Buchstaben und Farben (Zeilen gleiten, Buchstaben im Raster,
  Wortstapel, Farbwechsel); grafisch → Formen und Flächen (Kacheln, Orbit, Explosion, Echo, Spiegelung); Foto → Kacheln,
  Streifen, Mosaik, Details.
- **Musik lesen:** Stärke und Regelmässigkeit des Kicks → Gefühl `step` (harte Schritte auf dem Beat, starker 4/4-Kick),
  `bounce` (wippen), `sway` (schwanken, halbes Tempo), `float` (nur schweben). Je stärker der Kick, desto mehr Bewegung
  (Amplitude + Kick-Hüllkurve schiebt das Bild). Von Hand übersteuerbar: `"feel"` im Request.
- **Plan:** Abfolge von Szenen (8 oder 16 Beats, fliessende Übergänge), gewichtet nach Cover, Musik, Abwechslung.
  Nie dieselbe Reihenfolge wie ein früheres Reel (`tools/beat_reel/history.json`, schreibt die Action).
- **Lernen:** `tools/beat_reel/performance.json` = Insights pro Reel (`{"<name>": {"media_id", "views", "reach",
  "avg_watch_ms", "shares", "saved"}}`). Beim Posten eines Beat-Reels Name und `media_id` eintragen. Bei jedem täglichen
  Lauf für Beat-Reels, die mindestens 2 Tage alt sind, `INSTAGRAM_GET_IG_MEDIA_INSIGHTS` (views, reach,
  ig_reels_avg_watch_time, shares, saved) holen, eintragen, committen. Ab 3 gemessenen Reels bekommen Bewegungen
  aus gut geschauten Reels mehr Gewicht (`learned_weights`).
- Vorschau: in der Vorschau Charakter, Gefühl und Szenenfolge nennen (steht in `<name>-meta.json` bzw. im Action-Log).

**Platte des Tages als Beat-Reel, Design 4 (Nutzer, 19.12.26: «Geil!»):** `tools/beat_reel/` (`request.json` → Action «Beat reel»,
Release `beat-reel`). Die Animation entsteht aus dem Cover: Start auf dem ausgeschnittenen Cover (`cut_out`, ohne Shop-Rand/Schatten),
dann lösen sich seine Elemente (Zeilen verschieben sich, gespiegelte Wiederholung, Zoom in Details, eine Zeile wird zu Streifen,
Drehung 45°/90°), nur in den Cover-Farben (`cover_palette`), Schritte auf dem Beat, alle 8 Beats ein fliessender Übergang (kein harter
Cut), kein Höhepunkt am Schluss. Ein Track, 30 s. Text klein unten links. Hintergrund nie Weiss. Gepostet als REELS mit
`collaborators` über `proxy_execute` (Label). Erster Post: Jovonn – Syndicate Deep EP, https://www.instagram.com/reel/DhHUplpME4K/

## 1. Ist das Video von heute fertig?

- Repo `newvinyl/newvinyl.github.io` (Branch `main`) holen bzw. `git pull`.
- `92h6fy/history.json`, erster Eintrag: `date` muss heute sein (Europe/Zurich) und `dv` muss dem
  `DIGS_V` in `tools/digs.py` entsprechen. Sonst prüfen, ob die Action «Today's Digs» (`digs.yml`) heute
  schon läuft oder in der Warteschlange ist (GitHub MCP `actions_list`, `list_workflow_runs`, `digs.yml`).
  **Läuft keine, sie sofort selbst starten** (`actions_run_trigger`, `run_workflow`, `digs.yml`, ref `main`;
  geht das nicht: Zeile in `tools/digs_request.txt` anhängen, committen, pushen). Nicht nur warten: der
  grosse Push des Daily Updates startet die Action nicht von selbst (10.11.26 deshalb ohne Video bis Mittag).
  Voraussetzung: `releases.json` hat `updated` = heute; sonst läuft das Daily Update noch, dann warten.
  Das Rendern dauert ca. 30–45 Minuten; bis zu 60 Minuten warten und erneut prüfen. Ist es dann immer noch
  nicht da, dem Nutzer kurz melden (PushNotification) und aufhören.
- Video: `https://github.com/newvinyl/newvinyl.github.io/releases/download/digs/todays-digs-<yymmdd>.mp4`
- Startbild: gleiche URL mit `.jpg` statt `.mp4`
- Caption: `92h6fy/caption.txt` (genau so übernehmen)

Video herunterladen, die Bilder bei 0 s, 3 s, 18 s und 33 s ansehen und prüfen: kein schwarzes
Startbild, Titel lesbar, Cover sauber (kein Aufkleber/Mockup, richtige Platte), Shop-Zeile vorhanden.
Fehler dem Nutzer melden statt zu posten.

**Erste Platte nie Ambient (Nutzer, 16.11.26).** Ambient ist meist zu ruhig, die Betrachter klicken gleich weg;
House und Techno halten sie eher. `choose()` in `tools/digs.py` stellt darum eine House-/Techno-Platte (sonst eine
andere Nicht-Ambient-Platte) an den Anfang. In der Vorschau trotzdem prüfen; bei Bedarf Reihenfolge per
`92h6fy/reel_request.json` (`keys` in gewünschter Reihenfolge) ändern und `digs.yml` mit `force: true` starten.

**Immer drei verschiedene Labels (Nutzer, 04.12.26: «Zwei mal Nu Groove ist nicht sinnvoll»).** Die drei Platten im Digs
stammen von drei unterschiedlichen Labels (`labels_distinct()` in `tools/digs.py`, «Nu Groove» = «Nu Groove Records»).
In der Vorschau prüfen; bei Doppel per `92h6fy/reel_request.json` ersetzen und `digs.yml` mit `force: true` neu starten.
Auch die Platte des Tages möglichst nicht vom selben Label wie eine Digs-Platte.

**Neue Releases vor Nachpressungen (Nutzer, 24.11.26, gilt immer – Digs, Karussell, Snack, Wochenrückblick):**
Reissues, Repress, Nachpressungen und Klassiker-Neuauflagen (z. B. AIR – Love 2, Egyptian Lover – Egypt, Egypt)
nur nehmen, wenn es nicht genug neue Platten gibt. In der Vorschau jede Platte darauf prüfen; ist eine Nachpressung
dabei, vor dem Vorlegen per `92h6fy/reel_request.json` durch eine neue Platte von heute ersetzen und `digs.yml` mit
`force: true` neu starten.

**Keine Show-Case-Reels (Einzel-Reels) mehr (seit 30.10.26).** Sie brachten kaum Views und Reaktionen;
der Nutzer hat sie gestoppt. Die Action rendert sie eventuell weiter (`reels` in `history.json`,
`caption_reel_*.txt`): ignorieren, nicht vorlegen, nicht posten. Genre weglassen, wenn sich die Shops beim
Genre widersprechen.

## 2. Markierungen recherchieren

Für jede der drei Platten: Shop, Artist(s), Label.

- **Shops:** `tools/shop_instagram.json` (geprüft). `null` = nicht markieren.
- **Artists/Labels:** zuerst `tools/artist_instagram.json` (Schlüssel = Name klein geschrieben).
  Fehlt ein Eintrag: Handle über offizielle Quellen suchen (Bandcamp, eigene Website, Linktree,
  Resident Advisor, Discogs «Sites», Booking-Agentur) mit WebSearch/WebFetch. Suchtreffer-Titel allein
  reichen nicht.
- Jeden neuen Handle mit `SCRAPECREATORS_GET_INSTAGRAM_PROFILE` (über den Instagram-Konnektor /
  Composio, `cache_max_age: "30d"`) prüfen: öffentlich, Name/Bio passen, verlinkt die richtige Seite.
  Kostet ca. 0,001 $ pro Abfrage.
- **Markierbar? (Nutzer, 05.12.26):** In derselben Abfrage `is_professional_account` / `is_business_account` ansehen.
  Beide `false` (privates oder persönliches Konto, z. B. @keyvinyl am 05.12.26: «cannot be accessed») → das Konto lässt
  sich über die API weder markieren noch als Mitautor einladen. Dann in `artist_instagram.json` `"note": "not taggable
  via API … mention only"` setzen und es in der Vorschau schon als «nur Erwähnung (Caption)» führen, nicht als Markierung
  oder Mitautor.
- **Nur markieren, wenn eindeutig.** Bei Zweifel (Allerweltsname, unpassende Bio) weglassen und in der
  Vorschau erwähnen.
- Gefundene und geprüfte Handles in `tools/artist_instagram.json` ergänzen (auch `null`, wenn sicher
  kein Konto existiert) und committen/pushen.
- Der Nutzer will gezielt auch kleine, aktive Konten pushen: grosse Konten sind kein Muss.
- **So viele Markierungen wie möglich (Standard seit 4.11.26):** mehr Markierungen bringen mehr Reichweite.
  Für jede Platte gründlich suchen (Artist, Label, Remixer, Cover-Designer, Shop) und das Maximum von 20
  pro Post möglichst ausschöpfen. Nur das Kriterium «eindeutig» bleibt: lieber eine Markierung weniger als
  ein falsches Konto.
- Maximal 20 Markierungen pro Post.
- **Reihenfolge der Priorität (Nutzer, 11.11.26), für alle Beiträge und Reels:** 1. Artists (inkl. Remixer,
  Aliase), 2. Labels, 3. Shops. Reicht das Limit von 20 nicht, zuerst Shop-Markierungen streichen (Shop dann nur
  als @Erwähnung in der Caption), danach Labels; Artists zuletzt. In der Vorschau und in `user_tags` die Konten in
  dieser Reihenfolge auflisten (Artists zuerst).

## 3. Vorschau schicken (SendUserMessage + SendUserFile)

- Video als Datei
- Caption im Wortlaut (Codeblock)
- Liste der Markierungen: @handle, wer das ist, Follower, Quelle der Prüfung
- Cover-Designer (gefunden oder nicht)
- Auffälligkeiten (fehlendes Format, Pre-order, unsichere Handles)
- Frage: «Soll ich posten?»

## 4. Nach dem OK posten

1. `INSTAGRAM_POST_IG_USER_MEDIA`: `ig_user_id: "me"`, `media_type: "REELS"`, `share_to_feed: true`,
   `video_url` = Video-URL, `cover_url` = Startbild-URL (.jpg), `caption` = caption.txt,
   `user_tags` = `[{"username": "..."}]` (ohne x/y bei Reels).
2. `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` mit der `creation_id`, `max_wait_seconds: 240`.
3. Mit `INSTAGRAM_GET_IG_USER_MEDIA` (limit 1) prüfen, dass der Post live ist; Link (permalink) melden.
Nie Erfolg melden, ohne den Post gesehen zu haben.

**NUR AM 25.11.26:** Die «Platte des Tages» von heute wird bereits in einer anderen Unterhaltung mit dem Nutzer vorbereitet
(Recherche, `carousel_pick.json`, Rendern, Vorschau). Im geplanten Lauf vom 25.11.26 darum **nur Today's Digs** vorlegen,
`tools/carousel_pick.json` nicht anfassen und die Action «Genre carousel» nicht starten. Ab 26.11.26 gilt Abschnitt 5a normal.

**TEST-Design «fullzoom» für die Platte des Tages (Nutzer, 11.12.26):** `"style": "fullzoom"` in `carousel_pick.json`.
Slides 9:16 (1080 × 1920), die Platte füllt den ganzen Bildschirm (links/rechts abgeschnitten, Platten-Fotos auf Weiss etwas
mehr gezoomt), nichts dreht, Text gelb unten auf dunklem Verlauf (über der Instagram-Leiste). Nur mit Covers ab ca. 1000 px.
Gepostet als Karussell-Beitrag (alle Tracks nacheinander). Erster Post: SOST – SOST 1, https://www.instagram.com/p/Dg0SG62CtYJ/

## 5a. TEST 25.11.–8.12.26: «Platte des Tages» ersetzt das 10er-Karussell (Nutzer, 25.11.26)

Auswertung vom 25.11.26: unsere 23 Karussells erreichten im Mittel 16 Konten (84 Follower), Today's Digs ca. 105, die
Markierungen brachten keine messbare Reichweite, 10 Slides nicht mehr als 2–4. Bei Shops und Labels laufen Karussells
mit **einer Platte, pro Slide ein Track** und gemeinsame Beiträge mit dem Artist am besten. Darum zwei Wochen lang
**statt Abschnitt 5** täglich nach Today's Digs:

1. Handles recherchieren wie in Abschnitt 5 (`python3 tools/ig_handles.py`, TODO-Namen prüfen, `artist_instagram.json`
   committen/pushen) – gründlich, alle frischen Platten.
2. `python3 tools/record_of_day.py` listet die Kandidaten (frisch heute, nicht im Digs, Artist UND Label mit geprüftem
   Konto, mind. 2 benannte Hörproben), bekanntester Artist zuerst. Von Hand prüfen und sonst den nächsten nehmen:
   neues Release (keine Nachpressung, auch wenn «RE?» fehlt), kein Sony, echtes Cover, nicht schon gestern/vorgestern
   gepostet (gleiche Platte in anderem Shop!), `first_seen` = heute über alle Shops.
3. `python3 tools/record_of_day.py --write <nr>` schreibt `tools/carousel_pick.json` (`"tracks": 10` = pro Track eine Slide,
   alle benannten Hörproben, max. 10 = API-Grenze; Nutzer 05.12.26: «Vollständigkeit ist wichtiger». Hat ein anderer Shop
   mehr Hörproben als der verkaufende, nimmt `genre_carousel.py` dessen Trackliste), committen, pushen, Action «Genre carousel» mit `pick: true` starten → Release `carousel-pick`
   (`carousel.json`, `slide-01.mp4` …; `name` muss `record-<datum>` sein). Ca. 10–20 Min.
   `cover_w` in carousel.json unter 450 px: hochaufgelöstes Cover in `tools/cover_override.json` eintragen und neu rendern
   oder den nächsten Kandidaten nehmen. Technik am 25.11.26 mit Slam (4 Slides) getestet.
4. Kein Kandidat: kein Karussell an diesem Tag, dem Nutzer kurz sagen (nicht auf die 10er-Liste ausweichen).

**Caption:**
```
Fresh today: Artist – Title (@label), swipe to listen →

1. Track
2. Track

Artist: @artist · Remixes: @remixer
Available at @shop        (bzw. Pre-order at @shop)

Previews and prices for all new releases: monthlyvinyl.net

#newvinyl #<genre> #monthlyvinyl
```
**Markierungen** auf jeder Slide: Artist(s), Remixer des Tracks, Label, Shop (max. 20 insgesamt, Priorität wie Schritt 2).

**Mitautoren (Collab):** NIE Shops einladen (Nutzer, 04.12.26: «wir laden die Shops zukünftig nicht mehr zum Collab ein,
nur noch Artists und Labels etc.»). Eingeladen werden max. 3 Konten aus Artist(s), Label, Remixer, Cover-Designer
(Vorrang: Artist, Label, dann weiterer Artist/Remixer). Shops werden weiterhin markiert und in der Caption erwähnt.
Als Mitautoren einladen – nehmen sie an, erscheint
der Beitrag auch auf ihrem Profil. In der Vorschau angeben: «Mitautor-Einladung an: @…»; das OK des Nutzers gilt auch dafür.
Der Konnektor kennt das Feld nicht, darum den Karussell-Container direkt anlegen (Workbench):
`proxy_execute("POST", "/17841462137037853/media", "instagram", body={"media_type": "CAROUSEL", "children": "<id1>,<id2>,…",
"caption": …, "collaborators": ["artist", "label", "shop"]})` (Test 25.11.26: Container mit `collaborators` wird angenommen),
dann wie gewohnt Status prüfen und publizieren. Nach dem Posten prüfen und dem Nutzer melden, ob die Einladung
sichtbar ist; scheitert der Container mit `collaborators`, ohne anlegen und dem Nutzer sagen, dass er die Mitautoren
in der App von Hand einlädt.

**Erster Beitrag 25.11.26:** Skee Mask – Peacemanagement, https://www.instagram.com/p/DgKROgRjmwT/, Einladungen an
@skeemask, @ilian_tape, @rubadubgla. Der Container mit `collaborators` wurde angenommen und publiziert; ob die Einladungen
ankamen, lässt sich über die Schnittstelle NICHT lesen (Feld `collaborators` existiert dort nicht) – der Nutzer sieht es in der App.

### Shop-Karussell (Nutzer, 25.11.26: «wir machen beides») – täglich zusätzlich, nach der Platte des Tages

Bis zu 10 frische Platten, die alle im **selben Shop** erhältlich sind. **Seit 04.12.26 wird der Shop NICHT mehr als
Mitautor eingeladen** (Nutzer); höchstens Artists/Labels der Platten (max. 3), sonst ohne Mitautoren. Der Shop wird nur markiert.
1. `python3 tools/shop_carousel.py --skip "<key der Platte des Tages>"` listet die Shops von heute (nur Shops mit Konto in
   `shop_instagram.json`), zuerst die, die in den letzten 3 Shop-Karussells nicht dran waren, dann nach Anzahl neuer Platten.
   Den obersten Shop mit mindestens 3 Platten nehmen; gibt es keinen, kein Shop-Karussell.
2. Die Regel «Artist und Label markierbar» gilt hier NICHT (der Partner ist der Shop); markiert wird, was geprüft ist.
   TODO-Namen dieses Shops trotzdem recherchieren. Von Hand prüfen: keine Nachpressungen («RE?» und Klassiker raus),
   kein Sony, Cover ok, `first_seen` = heute.
3. `python3 tools/shop_carousel.py --write "<Shop>" --skip …` schreibt `carousel_pick.json` (Name `shop-<datum>-<shop>`) und
   `tools/shop_carousel_log.json`; unerwünschte Platten vorher aus der JSON-Datei streichen. Committen, pushen, Action
   «Genre carousel» mit `pick: true` → eigenes Release **`carousel-shop`** (`…/download/carousel-shop/slide-01.mp4`,
   `carousel.json`), überschreibt die Platte des Tages (`carousel-pick`) also nicht. Erst starten, wenn der Lauf der
   Platte des Tages fertig ist (die Action bricht laufende Läufe ab).
4. Caption wie in Abschnitt 5 («Fresh today at @shop: <n> new records, swipe to listen →», Liste, Artists,
   «Available at @shop», monthlyvinyl.net, Hashtags). Markierungen pro Slide: Artist, Label; der Shop auf Slide 1.
   Mitautoren: keine Shops (seit 04.12.26), nur Artists/Labels. Vorschau mit «Mitautor-Einladung an: @…» bzw. «keine», OK abwarten.

**Today's Digs im Test:** die Platte mit dem bekanntesten markierbaren Artist steht vorne (`known_first()` in
`tools/digs.py`, nie Ambient). Nur prüfen, nichts von Hand umstellen.

**Auswertung:** beim Lauf vom 9.12.26 Insights der Testbeiträge holen (Reichweite, Shares, Profilbesuche, Follows) und
mit den 10er-Karussells (Mittel 16 Reichweite) vergleichen; dem Nutzer vorlegen und fragen, wie es weitergeht.
Ohne neue Anweisung gilt danach wieder Abschnitt 5.

## 5. Karussell «Fresh today» (seit 2.11.26; 16.–17.11.26 nur jeden 2. Tag, ab 18.11.26 wieder täglich)

Zweiter Post, **täglich** (siehe unten), **nach** Today's Digs: **bis zu 10 weitere Platten** von heute («Fresh today», Standard seit
4.11.26 = Instagram-Maximum; mehr Releases = mehr Reichweite; `n: 10` in `tools/genre_carousel.json`, weniger,
wenn nicht genug frische Platten die Markierungsregel erfüllen), die nicht im Digs-Video sind, je eine Video-Slide (4:5, 30 s, eigene Hörprobe). Gleiche Grundregeln wie oben (OK des
Nutzers, nur Fresh today, Respekt vor dem Cover). Digs-Vorschau und Karussell-Vorschau dürfen in derselben
Nachricht kommen; das OK muss klar sagen, was gepostet werden soll (z. B. «beide», «nur Digs»).

**Wieder täglich (Nutzer, 18.11.26, ersetzt «nur jeden 2. Tag» vom 16.11.26):** Jeden Tag ein Karussell vorbereiten und
vorlegen, sofern mindestens 2 Platten die Markierungsregel unten erfüllen. Sonst an diesem Tag kein Karussell (Schritt 4 unten).

**Nur voll markierbare Platten (Nutzer, 16.11.26, Pflicht, ersetzt die 8/10-Regel):** Ins Karussell kommen nur Platten,
bei denen **Artist und Label** ein geprüftes öffentliches Konto haben (Stufe 0 in `tools/ig_handles.py`). Die Anzahl
der Slides ergibt sich daraus: erfüllen nur 3 Platten die Regel, hat das Karussell 3 Slides (max. 10). Nie mit
Platten ohne Konto auffüllen. `genre_carousel.py` nimmt nur Stufe 0; `carousel.json` enthält pro Slide `ig_a`, `ig_l`,
`ig_todo`. Ablauf (täglich), bevor die Vorschau rausgeht:
1. `python3 tools/ig_handles.py` listet alle frischen Platten von heute (ohne Digs) mit Status; Zeilen mit `TODO` =
   Artist/Label noch nicht recherchiert.
2. Die TODO-Namen wie in Schritt 2 recherchieren und prüfen, Ergebnis in `artist_instagram.json` (Handle oder `null`),
   committen, pushen – damit möglichst viele Platten (bis 10) Stufe 0 erreichen.
3. Action «Genre carousel» von Hand starten (workflow_dispatch `genre_carousel.yml`, ref `main`), ca. 30–45 Min.
   warten, carousel.json erneut prüfen. Erst dann die Vorschau schicken.
4. Weniger als 2 Platten Stufe 0 (Instagram verlangt mind. 2 Slides): kein Karussell, dem Nutzer kurz sagen.
In der Vorschau angeben: «x Platten erfüllen die Markierungsregel → x Slides».

**Ist es fertig?** Die Action «Genre carousel» (`tools/genre_carousel.py`, Modus `fresh` in
`tools/genre_carousel.json`) läuft automatisch nach jedem Today's-Digs-Lauf. Release `carousel`:
`https://github.com/newvinyl/newvinyl.github.io/releases/download/carousel/carousel.json` muss
`date` = heute haben und `digs_keys` = `keys` des heutigen Eintrags in `92h6fy/history.json`. Sonst bis zu
45 Minuten warten; dann Action von Hand starten (workflow_dispatch `genre_carousel.yml`) oder dem Nutzer melden.
Slides: `…/download/carousel/slide-01.mp4` … `slide-04.mp4` (Anzahl = `slides` in carousel.json),
Standbilder `slide-01.jpg` … ansehen: Cover sauber, richtige Platte, Typo lesbar.
Jede Platte gegen `releases.json` prüfen (`first_seen` = heute, nicht in `tools/not_ours.json`).

**Design der Slides (Nutzer, 17.11.26):** Hintergrund = eine der zwei Hauptfarben des Covers, und zwar die, vor der sich
das Cover besser abhebt (mittlerer Farbabstand ΔE, farbige Kandidaten +30 %, Sekundärfarbe nur bei klar höherem Wert;
`cover_palette()` in `tools/genre_carousel.py`). Schrift gelb oder schwarz, je nach besserem Kontrast. Dezenter Schatten
im Winkel unter dem Cover (nur rechts und unten sichtbar). Zu kleine Shop-Covers (< 450 px): hochaufgelöste Quelle
(Bandcamp `_10.jpg`, Label-/Shopseite) in `tools/cover_override.json` eintragen.
**Farbe und Trennung (Nutzer, 06.12.26, gilt für alle Karussells):** Farbe ist immer erwünscht, wenn möglich. Cover und
Hintergrund müssen sich stets klar trennen (nie schwarzes Cover auf schwarzem Grund). Hat das Cover eine Farbe in Typo/Akzenten
(ab 2 %), wird diese der Hintergrund statt eines schwarzen/grauen Haupttons (z. B. MAD002: Violett/Blau des Logos; Risar: das
weiche Lachs-Rot-Orange der Kontur), nur leicht abgedunkelt (Gelb-Kontrast ≥ 3, Farbton bleibt). Abstand zum Coverrand ΔE ≥ 25
(`cover_palette()`). In der Vorschau prüfen; Einzelfälle über `tools/carousel_bg.json`.

**Caption** (aus carousel.json bauen, Format wie bisher):
```
Fresh today: <n> new records, swipe to listen →

1. Artist – Title (@label oder Label)
2. …

Artists: @artist1 · @artist2
Available at @shop (1), @shop2 (2–3) and Shop ohne Handle (4, pre-order)

Previews and prices for all new releases: monthlyvinyl.net

#newvinyl #<genre> … #monthlyvinyl
```
Label nur in Klammern, wenn bekannt; Pre-order beim Shop vermerken; Hashtags aus den Genres (ohne Dubletten,
Genre weglassen bei Widerspruch). `Cover art: …` je Platte, wenn bekannt (Grundregel 3).
**Markierungen:** wie Schritt 2 (Shops, Artists, Labels, max. 20), neue Handles in `artist_instagram.json`.
Bei Karussells kommen die `user_tags` an die einzelnen Slides (die Platte, zu der das Konto gehört): pro Slide
Artist(s) + Label + Shop, soweit geprüft – Priorität Artists > Labels > Shops (siehe Schritt 2): wird es über 20,
zuerst wiederholte bzw. alle Shop-Tags streichen, dann Labels. **Pflicht seit 10.11.26** – die Karussells vom 4.–10.11. gingen ganz ohne
Markierungen raus, und nachträglich lassen sich Markierungen und Caption über die API NICHT ändern (nur von Hand in
der App). Private Konten (z. B. trinidadiandeep) lassen sich nicht markieren: nur als @Erwähnung in die Caption,
immer mit «@». In der Vorschau pro Slide die Markierungen auflisten.

**Vorschau:** die Slides als Dateien, Caption im Codeblock, Markierungen pro Slide, Auffälligkeiten, «Soll ich posten?».

**Posten nach dem OK:**
1. Pro Slide `INSTAGRAM_POST_IG_USER_MEDIA`: `ig_user_id: "me"`, `video_url` = Slide-URL, `is_carousel_item: true`,
   `user_tags` = `[{"username": "..."}]` (nur username, Video-Items lehnen x/y ab). `creation_id`s merken.
   Dann ca. 60 s warten, bis die Items verarbeitet sind (2.11.26 so erfolgreich gepostet).
   Wenn ein Item mit Tags scheitert: ohne Tags neu anlegen und die Konten in der Caption erwähnen.
2. `INSTAGRAM_CREATE_CAROUSEL_CONTAINER` bzw. `INSTAGRAM_POST_IG_USER_MEDIA` mit `media_type: "CAROUSEL"`,
   `children` = die IDs in Reihenfolge, `caption`.
3. `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` (`max_wait_seconds: 240`), dann mit `INSTAGRAM_GET_IG_USER_MEDIA` den
   Post prüfen und den Link melden.

**Erfahrung 4.11.26 (10 Video-Slides):** Den Karussell-Container erst anlegen, wenn alle Items `FINISHED` sind.
Items aus einem gescheiterten Karussell-Container nicht wiederverwenden (der nächste scheitert auch), immer neu anlegen.
**Test 10.11.26:** 10 Video-Items mit 15 `user_tags` (1–2 pro Slide) → alle Items und der Karussell-Container
`FINISHED`. Also: Items MIT Markierungen anlegen, ca. 60–90 s warten, Status aller Items prüfen
(`INSTAGRAM_GET_MULTIPLE_NODES`, fields `status_code`), dann Container anlegen und dessen Status prüfen, erst dann
publizieren. Nur wenn ein Item oder der Container `ERROR` meldet: neue Items anlegen, zuerst mit weniger Tags
(max. 2 pro Slide), erst als letzte Möglichkeit ohne Tags – und das dem Nutzer melden.

## 5c. «MV Snack!» – ABGESCHAFFT (Nutzer, 01.12.26). Nicht mehr vorschlagen, vorbereiten oder posten.

(Alter Ablauf nur noch als Archiv:)

Extra-Post für ruhige Tage, damit wir spontan nachlegen können. **Nicht automatisch**, nur wenn der Nutzer es verlangt.
- **Auswahl:** 3 Platten von heute («Fresh today», `first_seen` = heute), die heute noch nicht auf Instagram waren
  (nicht im Digs, nicht im Karussell). Artist **und** Label müssen markierbar sein (geprüfte Handles in
  `artist_instagram.json`, sonst wie Schritt 2 recherchieren). Grundregeln wie immer (Sony-Check, Respekt vor dem Cover).
- **Look:** wie die Karussell-Slides (4:5, 30 s Hörprobe, Cover unverändert), aber **Typo mint** (Artist, Titel, Label, Balken) statt gelb, unten **«MV SNACK!» und monthlyvinyl.net in gelb**, keine Pegel-Animation, und nur
  **Artist, Titel, Label** – kein Datum, Format, Genre, Track, Shop, keine Website. `"style": "snacks"` in
  `tools/carousel_pick.json`.
- **Rendern:** `tools/carousel_pick.json` schreiben (`name: snacks-<datum>`, `style: snacks`, `items` mit `a`/`t`/`shop`),
  committen, pushen, dann Action «Genre carousel» per workflow_dispatch mit `pick: true` starten → Release
  `carousel-pick` (`slide-01.mp4` …, `carousel.json`). Ca. 10–15 Min.
- **Caption:**
```
MV Snack! <n> more fresh ones for today →

1. Artist – Title (@label)
2. …

Artists: @a · @b · @c
Available at @shop (1, 3) and @shop2 (2)

Previews and prices for all new releases: monthlyvinyl.net

#newvinyl #<genres> #mvsnack #monthlyvinyl
```
- **Markierungen** pro Slide: Artist, Label, Shop (Priorität wie Schritt 2). Vorschau, OK, posten wie Karussell (Schritt 5).

## 5b. Wochenrückblick (jeden Sonntag 16:00, seit 8.11.26)

Ein Reel, **eine Platte pro Wochentag** (Montag–Sonntag der laufenden Woche), je 6 s Hörprobe, 42 s.
Design (vom Nutzer am 8.11.26 abgenommen): **gelber Hintergrund, schwarze Typo**, reduziert – Wochentag gross
(MONDAY …), Cover unverändert, Artist fett, Titel, klein monthlyvinyl.net. Soll sich klar von Digs und Karussell
abheben (nicht das Digs-Layout verwenden).
**Titelbild** (abgenommen 8.11.26, `"intro": 2.0` in weekly_recap.json, Stil `row`): klein «WEEKLY» / «WEEK NN»,
riesiges «RECAP», alle 7 Covers nebeneinander von Rand zu Rand (keine Wochentag-Labels), klein Datum und
«7 RECORDS». Es läuft 2 s am Anfang des Reels und ist das Startbild (`cover_url` = `weekly-recap-week-NN-title.jpg`).
Erster Rückblick: KW 45, gepostet 8.11.26 um 16:55.

**Ablauf (Sonntag, Vorschau ca. 14:30):**
1. Insights der Woche holen (`INSTAGRAM_GET_IG_USER_MEDIA` ab Montag 00:00, dann `INSTAGRAM_GET_IG_MEDIA_INSIGHTS`
   mit views, reach, likes, comments, saved, shares, total_interactions, ig_reels_avg_watch_time) und kurz auswerten
   (Tabelle pro Tag: Digs-Reel und Karussell).
2. **Pro Wochentag die Platte des am besten performenden Beitrags (Nutzer, 29.11.26: «nimm immer diese als recap»):**
   alle Beiträge des Tages (Digs-Reel, Platte des Tages, Shop-Karussell, Snack) nach Reichweite, Views und Interaktionen
   vergleichen (Mehrheit der drei entscheidet). Sieger = Digs-Reel → dessen erste Platte; Platte des Tages → diese Platte;
   Karussell mit mehreren Platten → Slide 1. Verstösst die Platte gegen eine Grundregel (Nachpressung, Sony, pausierter
   Shop, nicht mehr in `releases.json`, kein brauchbares Cover): nächste Platte desselben Beitrags, sonst der
   zweitbeste Beitrag des Tages. Die Rangliste pro Tag in der Vorschau zeigen. Cover-Ansprüche bleiben: **echtes Cover in
   guter Auflösung** (kein Mockup, keine schwarze Hülle, kein kleines Label-Foto).
3. `tools/weekly_recap.json` schreiben (`week`, `range`, `seg`, `picks` mit day/artist/title/show_artist/show_title),
   committen und pushen → Action «Weekly recap» rendert (`tools/weekly_recap.py`, nur dort sind die Shops erreichbar)
   und lädt `weekly-recap-week-NN.mp4/.jpg` + `recap.json` ins Release `recap`. `recap.json` zeigt Cover-Quelle und
   -Grösse; unter ~500 px lieber eine andere Platte des Tages nehmen.
4. Vorschau (Video, Übersicht, Caption, Markierungen, Auswertung), «Soll ich posten?». Posten erst nach OK des
   Nutzers **in seiner eigenen Nachricht** (eine geplante Erinnerung zählt nicht als OK), wie Today's Digs als
   REELS mit `user_tags` (max. 20). GitHub-Release-Downloads können scheitern (8.11.26: 504): dann Video kurz unter
   `ig/<yymmdd>/` auf GitHub Pages legen, `https://monthlyvinyl.net/ig/...` verwenden und danach wieder löschen.

**Caption:**
```
Week <NN> in 7 records – one dig for every day (<range>) 🎧

Monday – Artist – Title (@label) · @shop
…
Artists: @a · @b

Previews and prices for all new releases: monthlyvinyl.net

#newvinyl #vinylrecords #weeklydigs #<genres> #monthlyvinyl
```

## 6. Stories (nur auf Wunsch des Nutzers, seit 4.11.26)

**Nicht automatisch und nicht geplant** – nur wenn der Nutzer Stories verlangt (4.11.26: «nicht planen, zu aggressiv»).
**Höchstens 5 Stories** pro Tag, gepostet **zwischen 13:00 und 22:45** (Europe/Zurich). Nur nach
Today's Digs und dem Karussell (beide müssen gepostet sein). Gleiche Grundregeln (OK des Nutzers, nur Fresh today,
Respekt vor dem Cover).

**Bauen:** `python3 tools/stories.py --date <heute> --work <tmp> --out stories/<yymmdd>` holt Digs-Video und
Karussell-Slides aus den Releases (kein Shop-Zugriff nötig) und wählt die 5 Platten mit den meisten geprüften
Handles (Digs bei Gleichstand zuerst). Design (vom Nutzer am 4.11.26 abgenommen): reduziert, Cover gross, Artist fett,
Titel, monthlyvinyl.net, gelb auf Schwarz; @handles (Shop, Label, Artist, nur aus `shop_instagram.json` und
`artist_instagram.json`) als Typewriter-Sticker, weiss auf schwarzem Kasten, leicht schräg, auf einer Kante des Covers,
jedes Mal an einer anderen Stelle. Ton: Hörprobe (Digs 10 s, Karussell 15 s). Ergebnis: `story-01.mp4` … und
`stories.json` (Datei, Handles).

**Vorschau:** Übersichtsbild + die Videos, Handles pro Story, «Soll ich posten?».

**Posten nach dem OK** (nur zwischen 13:00 und 22:45):
1. Dateien in `stories/<yymmdd>/` committen und pushen (GitHub Pages, ca. 1 Min.), URL
   `https://monthlyvinyl.net/stories/<yymmdd>/story-NN.mp4`.
2. Pro Story `INSTAGRAM_POST_IG_USER_MEDIA`: `ig_user_id: "me"`, `media_type: "STORIES"`, `video_url`,
   `user_tags` = `[{"username": "..."}]` (wie in stories.json; am 4.11.26 so akzeptiert).
3. In der Reihenfolge `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` (`max_wait_seconds: 240`), dann mit
   `INSTAGRAM_GET_IG_USER_STORIES` prüfen und die Links melden.
4. `stories/<yymmdd>/` wieder löschen, committen, pushen.
