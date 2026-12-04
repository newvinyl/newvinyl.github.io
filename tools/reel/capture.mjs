// Reel «So funktioniert das Diggen»: records the mobile site with real taps (CDP screencast) and logs every action.
import { chromium } from 'playwright';
import fs from 'fs';
const OUT = process.env.OUT || 'out'; fs.mkdirSync(OUT + '/frames', { recursive: true });
const DPR = 4, VW = 405, VH = 720;
const SLOW = 0.25; // page animations run at quarter speed so screenshots keep up; encode.py speeds it back up
const sleep = ms => new Promise(r => setTimeout(r, ms / SLOW));
const now = () => Date.now() / 1000;
const T0 = Date.now() / 1000;
const ev = []; const log = (name, box = null, extra = {}) => { ev.push({ t: now(), name, box, ...extra }); console.log(new Date().toISOString(), name, JSON.stringify(box), JSON.stringify(extra)); };

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: DPR, isMobile: true, hasTouch: true,
  locale: 'en-GB', timezoneId: 'Europe/Zurich',
  userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' });
await ctx.route(/umami/, r => r.abort());
await ctx.addInitScript(() => {
  const css = `#igbadge{display:none!important}
  .mvtap{position:fixed;z-index:99999;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;border:4px solid #fbed4f;box-shadow:0 0 18px rgba(251,237,79,.7);pointer-events:none;animation:mvtap .55s ease-out forwards}
  @keyframes mvtap{0%{transform:scale(.3);opacity:1}100%{transform:scale(1.35);opacity:0}}
  .mvpulse{animation:mvpulse .38s ease-in-out 2!important;box-shadow:0 0 0 3px #fbed4f,0 0 24px rgba(251,237,79,.8)!important}
  @keyframes mvpulse{0%,100%{transform:scale(1)}50%{transform:scale(1.14)}}`;
  const add = () => { const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    const hide = () => document.querySelectorAll('.chip').forEach(c => { if (/^Vinyl Underground/.test(c.textContent.trim())) c.style.display = 'none' });
    new MutationObserver(hide).observe(document.body, { childList: true, subtree: true }); hide(); };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', add) : add();
  let last = 0; const ring = e => { const p = e.touches ? e.touches[0] : e; if (!p || Date.now() - last < 250) return; last = Date.now();
    const d = document.createElement('div'); d.className = 'mvtap'; d.style.left = p.clientX + 'px'; d.style.top = p.clientY + 'px'; document.body.appendChild(d); setTimeout(() => d.remove(), 700) };
  addEventListener('touchstart', ring, { capture: true, passive: true }); addEventListener('mousedown', ring, true);
  try { localStorage.setItem('mvr-g2', 'false') } catch (_) {}
});
const page = await ctx.newPage();
const BASE = process.env.BASE || 'https://monthlyvinyl.net';
await page.goto(BASE + '/', { waitUntil: 'networkidle' });
await sleep(1500);
// pick records: R3 = Rubadub record of today with >=3 tracks, R1/R2 = the two cards before it (never Vinyl Underground)
const pick = await page.evaluate(() => {
  const day = RECS.map(r => r.first).sort().pop();
  const ok = r => r && !r.out && r.cover && r.main.S.shop !== 'Vinyl Underground' && r.tracks.length >= 1 && r.first === day;
  const order = RECS.map((r, i) => i).filter(i => ok(RECS[i]));
  let k = order.findIndex((i, n) => n >= 2 && RECS[i].main.S.shop === 'Rubadub' && RECS[i].tracks.length >= 3);
  if (k < 0) k = order.findIndex((i, n) => n >= 2 && RECS[i].tracks.length >= 3 && RECS[i].shops === 1);
  const R3 = order[k], R2 = order[k - 1], R1 = order[k - 2];
  const shop = RECS[R3].main.S.shop;
  const extra = RECS.findIndex((r, i) => i !== R3 && !r.out && r.main.S.shop === shop);
  const gen = [...gTok(RECS[R3])][0] || '';
  return { day, R1, R2, R3, shop, extra, extraKey: extra >= 0 ? RECS[extra].key : null, gen,
    info: [R1, R2, R3, extra].map(i => i >= 0 ? `${RECS[i].main.a} / ${RECS[i].main.t} @ ${RECS[i].main.S.shop} tracks ${RECS[i].tracks.length}` : '') };
});
console.log(JSON.stringify(pick, null, 1));
await page.evaluate(k => localStorage.setItem('mvr-cart', JSON.stringify(k ? [k] : [])), pick.extraKey);
await page.reload({ waitUntil: 'networkidle' }); await sleep(2500);

// capture: full-resolution screenshots in a loop while animations run slowed down
const cdp = await ctx.newCDPSession(page); let fn = 0; const frames = []; let rec = true;
const slow = () => cdp.send('Animation.enable').then(() => cdp.send('Animation.setPlaybackRate', { playbackRate: SLOW })).catch(e => console.log('rate', e.message));
await slow(); page.on('load', () => slow());
const dump = () => fs.writeFileSync(`${OUT}/timeline.json`, JSON.stringify({ slow: SLOW, pick, vw: VW, vh: VH, dpr: DPR, frames, events: ev }, null, 1));
process.on('SIGTERM', () => { console.log('SIGTERM, frames', fn); dump(); process.exit(0); });
setInterval(() => console.log('frames', fn, new Date().toISOString()), 15000);
const loop = (async () => { while (rec) { const t1 = now(); try { const buf = await page.screenshot({ type: 'jpeg', quality: 88, timeout: 5000 });
  const name = String(fn++).padStart(5, '0') + '.jpg'; fs.writeFileSync(`${OUT}/frames/${name}`, buf); frames.push({ name, t: (t1 + now()) / 2 }); } catch (e) { await new Promise(r => setTimeout(r, 50)) } } })();
await sleep(1200);
const box = async sel => { const b = await page.locator(sel).first().boundingBox({ timeout: 3000 }).catch(() => null); return b && { x: b.x, y: b.y, w: b.width, h: b.height } };
const tap = async (sel, name, extra) => { const b = await box(sel); log(name, b, extra); await page.locator(sel).first().tap(); };
const scrollTo = async (y, ms, tag) => { const y0 = await page.evaluate(() => scrollY); const n = Math.max(2, Math.round(ms * SLOW / 33)); if (tag) log(tag + '_s');
  for (let k = 1; k <= n; k++) { const p = k / n, e = p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; await page.evaluate(v => window.scrollTo(0, v), y0 + (y - y0) * e); await new Promise(r => setTimeout(r, 33 / SLOW)); }
  if (tag) log(tag + '_e'); };
const centerY = async sel => page.evaluate(s => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return scrollY + r.top + r.height / 2 - innerHeight / 2 }, sel);

// 1 hook
log('hook_start'); await scrollTo(3200, 1900 / SLOW, 'hookscroll'); log('hook_end'); await sleep(300);
await page.evaluate(() => scrollTo(0, 0)); await sleep(900);
// 2 grid
await tap('#gridbtn', 'grid'); await sleep(1500);
// 3-5 play three records
await page.evaluate(i => buildTo(i + 2), pick.R3);
const C = i => `.card[data-i="${i}"]`;
await page.evaluate(y => scrollTo(0, y), await centerY(C(pick.R1))); await sleep(900);
await tap(C(pick.R1) + ' .play', 'play1'); await sleep(2000);
await scrollTo(await centerY(C(pick.R2)), 600 / SLOW, 'scroll2'); await sleep(300);
await tap(C(pick.R2) + ' .play', 'play2'); await sleep(1800);
await scrollTo(await centerY(C(pick.R3)), 400 / SLOW, 'scroll3'); await sleep(200);
await tap(C(pick.R3) + ' .play', 'play3'); await sleep(1800);
// 6 flip: tap the upper left of the cover (play/add buttons sit elsewhere)
{ const b = await box(C(pick.R3) + ' .front'); log('flip', b); await page.touchscreen.tap(b.x + b.w * 0.22, b.y + b.h * 0.2); }
await sleep(1700); log('back', await box(C(pick.R3) + ' .backf'));
await sleep(1500);
// 8-9 tracks
await tap(C(pick.R3) + ' .backf li[data-t="1"] button', 'track2'); await sleep(1800);
await tap(C(pick.R3) + ' .backf li[data-t="2"] button', 'track3'); await sleep(1800);
// 10 add to bag
const addSel = C(pick.R3) + ' .backf .ctl .add';
log('pulse', await box(addSel)); await page.locator(addSel).evaluate(e => e.classList.add('mvpulse')); await sleep(850);
await tap(addSel, 'add'); await sleep(400); log('bagtop', await box('#bagtop')); await sleep(1300);
// close the card again
await page.touchscreen.tap(20, 360); await sleep(1000);
// 12-14 filter
await tap('#ffab', 'filter_open'); await sleep(1300);
await tap('#cw .chip:has-text("Today")', 'chip_when'); await sleep(1300);
const gsel = pick.gen ? `#cg .chip:has-text("${pick.gen}")` : '#cg .chip'; await tap(gsel, 'chip_genre', { v: pick.gen }); await sleep(1200);
await page.locator(`#cs .chip:has-text("${pick.shop}")`).first().scrollIntoViewIfNeeded(); await sleep(300);
await tap(`#cs .chip:has-text("${pick.shop}")`, 'chip_shop'); await sleep(1200);
log('ffab_label', await box('#ffab')); await tap('#sclose', 'filter_close'); await sleep(1800);
await scrollTo(500, 900 / SLOW); await sleep(500); await scrollTo(0, 500 / SLOW); await sleep(500);
// 15 bag
const [popupWait] = [null];
await tap('#bagtop', 'bag_tap'); await page.waitForURL(/\/bag\//); await page.waitForLoadState('networkidle'); log('bag_loaded'); await sleep(2200);
const go = 'button.go[data-run]'; const has = await page.locator(go).count();
if (has) { await page.evaluate(s => { const e = document.querySelector(s); scrollTo(0, scrollY + e.getBoundingClientRect().top - innerHeight * 0.55) }, go); await sleep(1200);
  log('go_pulse', await box(go)); await page.locator(go).first().evaluate(e => e.classList.add('mvpulse')); await sleep(850);
  const pop = ctx.waitForEvent('page', { timeout: 8000 }).catch(() => null);
  await tap(go, 'go_tap'); const p2 = await pop; await page.bringToFront().catch(() => {}); for (let k = 0; k < 8; k++) { await sleep(1000); log('go_state', await box('.go'), { txt: await page.locator('.go').first().innerText().catch(() => '') }); }
  if (p2) { try { await p2.waitForLoadState('domcontentloaded', { timeout: 10000 }); await sleep(2500); await p2.screenshot({ path: `${OUT}/shop.jpg`, quality: 85 }); log('shop_url', null, { url: p2.url() }) } catch (e) { console.log('popup', e.message) } await p2.close(); }
}
await sleep(1500); log('end');
rec = false; await Promise.race([loop, new Promise(r => setTimeout(r, 5000))]);
dump();
await browser.close(); process.exit(0);
