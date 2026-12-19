// Beat reel, design 2 (user 18.12.26): calm, harmonious, one system.
// - The shapes follow the cover: angular cover -> only angular graphics; round picture (record/label photo) -> round.
// - Few scenes (grid, tunnel, depth stack, bands), each held for 16 beats or until the next track, hard cut on the beat.
// - Inside a scene everything steps on the beat with a soft ease and then rests: air, no flicker, no effects.
// - Depth and perspective, but always flat and graphic (two colours from the cover, no shading, no blur).
// - Full screen, all positions on a 120 px module grid. The cover is always whole and unchanged.
// - Gentle build-up over the first 60 % of the reel, then a plateau: no highlight at the end, the reel simply stops.
// - Text (artist, title, label from the shop) is part of the grid, small and secondary, readable on its own block.
// Usage: node render.js <workdir> <fontsdir> <out.mp4>; <workdir> holds cover.png, meta.json, beats.json, bands.json.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const dir = process.argv[2];
const fonts = process.argv[3];
const out = process.argv[4];
const J = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const meta = J('meta.json');
const FPS = 30, DUR = meta.duration, W = 1080, H = 1920;
const b64 = (f) => fs.readFileSync(path.join(dir, f)).toString('base64');
const f64 = (f) => fs.readFileSync(path.join(fonts, f)).toString('base64');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  await page.setContent('<canvas id="c" width="1080" height="1920"></canvas>');
  await page.evaluate(async (a) => {
    const add = async (fam, data, desc) => { const f = new FontFace(fam, Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer, desc); await f.load(); document.fonts.add(f); };
    await add('Archivo', a.archivo, {});
    await add('Libre', a.libre, { style: 'italic' });
    await add('HankenB', a.hb, {});
    const img = new Image(); img.src = 'data:image/png;base64,' + a.cover; await img.decode();
    const M = a.meta, DUR = M.duration;
    const ctx = document.getElementById('c').getContext('2d');
    const Y = M.fg, K = M.bg, ROUND = M.shape === 'round';
    const W = 1080, H = 1920, U = 120, TAU = Math.PI * 2;
    
    // ---- beat clock -------------------------------------------------------------------------------------------
    const SL = M.slots, BT = SL.map(s => s[0]);
    const per = BT.length > 2 ? (BT[BT.length - 1] - BT[0]) / (BT.length - 1) : 0.5;
    const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
    // scenes: new scene at every track start and after 8 beats (user 18.12.26: change twice as fast)
    const ORDER = ['grid', 'tunnel', 'bands'], SCENE_BEATS = 8;   // depth stack removed (user 19.12.26: «gefällt mir nicht, raus»)
    const scenes = []; let inSeg = 0;
    SL.forEach((s, i) => {
      const segStart = s[1] === 'disc+hero';
      if (i === 0 || segStart || inSeg >= SCENE_BEATS) { scenes.push({ t: s[0], b: i, kind: ORDER[scenes.length % ORDER.length] }); inSeg = 0; }
      inSeg++;
    });
    const clock = (t) => {
      let i = 0; for (let k = 0; k < BT.length; k++) if (t >= BT[k]) i = k;
      const nxt = i + 1 < BT.length ? BT[i + 1] : BT[i] + per;
      const u = (t - BT[i]) / Math.max(0.05, nxt - BT[i]);
      let si = 0; for (let k = 0; k < scenes.length; k++) if (t >= scenes[k].t) si = k;
      const sc = scenes[si];
      return { sc, si, beat: i - sc.b, e: ease(u / 0.45), local: (i - sc.b) + ease(u / 0.45) };   // move, then rest
    };
    const build = (t) => 0.35 + 0.65 * Math.min(1, t / (0.6 * DUR));   // gentle build-up, plateau from 60 %

    const rng = (seed) => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; };
    // the cover is cut out of the shop picture (prepare.py) and drawn without any frame: whole and unchanged
    const cover = (x, y, s) => ctx.drawImage(img, x, y, s, s);
    const line = (x1, y1, x2, y2) => { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); };
    const lerp = (a, b, k) => a + (b - a) * k;

    // text: small, secondary, bottom left on the grid, no background (user 18.12.26). The graphics leave a tight
    // margin around each text line, so the text stays readable without a block.
    const TX = U, TY = 1580;
    ctx.font = '60px Archivo';
    const words = M.artistFull.split(' '); const AL = []; let l = '';
    for (const w of words) { const t2 = l ? l + ' ' + w : w; if (ctx.measureText(t2).width > 840 && l) { AL.push(l); l = w; } else l = t2; }
    if (l) AL.push(l);
    const ty0 = TY - (AL.length - 1) * 70;
    const TL = [];      // text lines: [font, text, x, y, h]
    AL.forEach((ln, k) => TL.push(['60px Archivo', ln, TX, ty0 + k * 70, 62]));
    TL.push(['italic 50px Libre', M.title, TX, TY + 76, 64]);
    TL.push(['30px HankenB', M.label, TX, TY + 150, 34]);
    const HOLES = TL.map(([f, t2, x, y, h]) => { ctx.font = f; return [x - 18, y - 14, ctx.measureText(t2).width + 36, h + 26]; });
    // close the gaps between the lines: no line fragments may slip between two text lines (user screenshot 19.12.26)
    for (let k = 0; k + 1 < HOLES.length; k++) HOLES[k][3] = Math.max(HOLES[k][3], HOLES[k + 1][1] - HOLES[k][1]);
    const keepClear = () => { ctx.beginPath(); ctx.rect(0, 0, W, H); HOLES.forEach(([x, y, w, h]) => ctx.rect(x + w, y, -w, h)); ctx.clip('evenodd'); };
    const text = () => {
      ctx.fillStyle = Y; ctx.textBaseline = 'top';
      TL.forEach(([f, t2, x, y]) => { ctx.font = f; ctx.fillText(t2, x, y); });
    };
    const ROWS = 12;    // the graphics' cover positions stay above the text (rows 0..11 of 16)
    const FILL_MAX = 12 * U;   // solid fills stop above the text, only thin lines run on to the bottom edge
    const fillTop = (fn) => { ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, FILL_MAX); ctx.clip(); fn(); ctx.restore(); };

    // ---- scenes -----------------------------------------------------------------------------------------------
    const S = {
      grid(st, p, si) {           // module grid; solid cells drift; the cover (4 x 4 modules) walks one module per beat
        const local = st.local;
        if (!ROUND) { ctx.lineWidth = 2; for (let x = 0; x <= W; x += U) line(x, 0, x, H); for (let y = 0; y <= H; y += U) line(0, y, W, y); }
        const r = rng(17 + si * 31), n = Math.round(8 + 14 * p), cells = [];
        while (cells.length < 22) { const c = Math.floor(r() * 9), rw = Math.floor(r() * 16); if (!cells.some(q => q[0] === c && q[1] === rw)) cells.push([c, rw, r() < 0.5 ? 1 : -1]); }
        fillTop(() => cells.slice(0, n).forEach(([c, rw, d]) => {
          const x = ((((c + local * d) % 9) + 9) % 9) * U, y = rw * U;
          [x, x - W].forEach(xx => {
            if (ROUND) { ctx.beginPath(); ctx.arc(xx + U / 2, y + U / 2, U * 0.42, 0, TAU); ctx.fill(); }
            else ctx.fillRect(xx, y, U, U);
          });
        }));
        // cover path: a walk on the grid, one module per beat, never into the text rows
        const pr = rng(5 + si * 7); const path = [[Math.floor(pr() * 6), Math.floor(pr() * (ROWS - 4))]];
        for (let k = 0; k < 12; k++) {
          const [c, rw] = path[path.length - 1]; let nc = c, nr = rw;
          if (pr() < 0.5) nc = Math.max(0, Math.min(5, c + (pr() < 0.5 ? -1 : 1))); else nr = Math.max(0, Math.min(ROWS - 4, rw + (pr() < 0.5 ? -1 : 1)));
          if (nc === c && nr === rw) nc = c > 2 ? c - 1 : c + 1;
          path.push([nc, nr]);
        }
        const a = path[Math.min(st.beat, 12)], b = path[Math.min(st.beat + 1, 12)];
        const k = st.beat >= 1 ? st.e : 0;
        const prev = path[Math.max(0, st.beat - 1)];
        const cx = st.beat >= 1 ? lerp(prev[0], a[0], k) : a[0], cy = st.beat >= 1 ? lerp(prev[1], a[1], k) : a[1];
        cover(cx * U, cy * U, 4 * U);
      },
      tunnel(st, p, si) {         // frames recede to the cover: depth, one step towards the viewer per beat
        const f = st.local % 1, q = 1.1, AR = H / W;
        const side = si % 2 ? 1 : -1;
        const TCX = W / 2 + side * 1.5 * U, TCY = 5 * U;                        // off-centre on the grid
        const C0 = 4 * U;
        ctx.lineWidth = 2;
        if (!ROUND) { const c = C0 / 2, D = 2400; [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sy]) => line(TCX + sx * c, TCY + sy * c, TCX + sx * (c + D), TCY + sy * (c + D * AR))); }
        for (let j = 0; j < 40; j++) {
          const s = C0 * Math.pow(q, j + f);
          if (s > 2.4 * W) break;
          ctx.lineWidth = 2 + 5 * (s / C0 - 1) * (0.5 + 0.5 * p) / 3;
          if (ROUND) { ctx.beginPath(); ctx.arc(TCX, TCY, s / 2, 0, TAU); ctx.stroke(); }
          else { const h = C0 + (s - C0) * AR; ctx.strokeRect(TCX - s / 2, TCY - h / 2, s, h); }
        }
        // the cover comes towards the viewer one frame per beat and goes back again
        const ph = ((st.local % 6) + 6) % 6, z = ph <= 3 ? ph : 6 - ph, size = C0 * Math.pow(1.18, z) * 0.85;   // in and out, 3 beats each
        cover(TCX - size / 2, TCY - size / 2, size);
      },
      stack(st, p, si) {          // the cover repeated into depth towards a vanishing point, moving forward per beat
        const side = si % 2 ? -1 : 1;
        const VP = { x: W / 2 + side * (W / 2 + 500), y: -600 }, q = 0.8, f = st.local % 1;
        ctx.lineWidth = 2;
        for (let x = -W; x <= 2 * W; x += 2 * U) line(VP.x, VP.y, x, H);
        for (let j = 0; j < 24; j++) { const y = VP.y + (H - VP.y) * Math.pow(q, j - f); if (y > H || y < 0) continue; line(0, y, W, y); }
        const CS2 = 5 * U, FX = side > 0 ? U : W - U - CS2, FY = 6 * U;
        const n = Math.round(3 + 4 * p);
        for (let k = n; k >= 1; k--) {     // the copies behind step forward; the front cover stays (never into the text)
          const s = Math.pow(q, k - f), size = CS2 * s;
          const cx = VP.x + (FX + CS2 / 2 - VP.x) * s, cy = VP.y + (FY + CS2 / 2 - VP.y) * s;
          cover(cx - size / 2, cy - size / 2, size);
        }
        cover(FX, FY, CS2);
      },
      bands(st, p, si) {          // vertical bands (round: rings) shifting per beat; covers ride in two bands
        const local = st.local;
        if (ROUND) {
          ctx.lineWidth = U * 0.3;
          const f = (local % 1) * U, cx = W / 2, cy = 5 * U;
          for (let R = 2 * U + f; R < 2 * H; R += U) { ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.stroke(); }
          cover(cx - 2 * U, cy - 2 * U, 4 * U);
          return;
        }
        const cols = p < 0.6 ? [0, 4, 8] : [0, 2, 4, 6, 8];
        ctx.lineWidth = 2;
        cols.forEach((c) => { line(c * U, 0, c * U, H); line((c + 1) * U, 0, (c + 1) * U, H); });   // lanes run on as lines
        fillTop(() => cols.forEach((c, i) => {
          const d = i % 2 ? 1 : -1, off = ((local * 2 * U * d) % (6 * U) + 6 * U) % (6 * U);
          for (let y = off - 6 * U; y < H; y += 6 * U) ctx.fillRect(c * U, y, U, 3 * U);
        }));
        // two covers (3 x 3 modules) travel in the free lanes, in opposite directions, one module per beat
        const lane = (x0, d, ph) => {
          const span = (ROWS - 3) * U, y = (((ph * U + local * U * d) % span) + span) % span;
          cover(x0, y, 3 * U); cover(x0, y - span, 3 * U);
        };
        lane(U, 1, si * 3);
        lane(5 * U, -1, si * 3 + 5);
      },
    };

    window.drawFrame = (t) => {
      const st = clock(t), { sc, si } = st, p = build(t);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.fillStyle = K; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = Y; ctx.strokeStyle = Y;
      ctx.save(); keepClear();
      S[sc.kind](st, p, si);
      ctx.restore();
      text();
      return document.getElementById('c').toDataURL('image/png');
    };
  }, { archivo: f64('ArchivoBlack-Regular.ttf'), libre: f64('LibreBaskerville-Italic.ttf'), hb: f64('HankenGrotesk-Bold.ttf'), cover: b64('cover.png'), meta });

  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < FPS * DUR; f++) {
    const url = await page.evaluate((t) => window.drawFrame(t), f / FPS);
    const ok = ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'));
    if (!ok) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
})();
