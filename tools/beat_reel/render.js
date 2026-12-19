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
    // design 3 (user 19.12.26): radical, fast, geometric, linear; the cover carries it (size, rotation); patterns, contrast,
    // short fast cuts every 2 beats. Depth stack removed («gefällt mir nicht, raus»).
    const ORDER = ['giant', 'tile45', 'spin', 'droste', 'checker', 'rays', 'bars', 'diamond'], SCENE_BEATS = 2;
    const scenes = []; let inSeg = 0;
    SL.forEach((s, i) => {
      const segStart = s[1] === 'disc+hero';
      if (i === 0 || segStart || inSeg >= SCENE_BEATS) { scenes.push({ t: s[0], b: i, kind: ORDER[(scenes.length * 3) % ORDER.length] }); inSeg = 0; }
      inSeg++;
    });
    const clock = (t) => {
      let i = 0; for (let k = 0; k < BT.length; k++) if (t >= BT[k]) i = k;
      const nxt = i + 1 < BT.length ? BT[i + 1] : BT[i] + per;
      const u = (t - BT[i]) / Math.max(0.05, nxt - BT[i]);
      let si = 0; for (let k = 0; k < scenes.length; k++) if (t >= scenes[k].t) si = k;
      const sc = scenes[si];
      return { sc, si, beat: i - sc.b, e: ease(u / 0.3), local: (i - sc.b) + ease(u / 0.3) };   // snap on the beat, then hold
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
      ctx.fillStyle = FG; ctx.textBaseline = 'top';
      TL.forEach(([f, t2, x, y]) => { ctx.font = f; ctx.fillText(t2, x, y); });
    };
    const ROWS = 12;    // the graphics' cover positions stay above the text (rows 0..11 of 16)
    const FILL_MAX = 12 * U;   // solid fills stop above the text, only thin lines run on to the bottom edge
    const fillTop = (fn) => { ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, FILL_MAX); ctx.clip(); fn(); ctx.restore(); };

    // ---- scenes -----------------------------------------------------------------------------------------------
    let BG = K, FG = Y;          // swapped on every third cut: contrast
    const rot = (cx, cy, a, fn) => { ctx.save(); ctx.translate(cx, cy); ctx.rotate(a); fn(); ctx.restore(); };
    const coverAt = (cx, cy, size, a) => rot(cx, cy, a || 0, () => ctx.drawImage(img, -size / 2, -size / 2, size, size));
    const deg = Math.PI / 180;
    const S = {
      giant(st, p, si) {          // diagonal stripes racing, the cover larger than the screen, turning step by step
        rot(W / 2, H / 2, 45 * deg, () => {
          const off = (st.local * 2 * U) % (2 * U), lw = 30 + 40 * p;
          for (let x = -2 * H + off; x < 2 * H; x += 2 * U) ctx.fillRect(x, -2 * H, lw, 4 * H);
        });
        coverAt(W / 2, 760, 1250 + 120 * st.e, (si % 2 ? -1 : 1) * (st.local * 9) * deg);
      },
      tile45(st, p, si) {         // the whole field of covers turned 45 degrees, sliding one cover per beat
        rot(W / 2, H / 2, (si % 2 ? 45 : -45) * deg, () => {
          const s2 = 300, g = 40, step = s2 + g, off = (st.local * step) % step;
          for (let r = -6; r <= 6; r++) for (let c = -6; c <= 6; c++) {
            const dx = (r % 2 ? off : -off);
            ctx.drawImage(img, c * step + dx - s2 / 2, r * step - s2 / 2, s2, s2);
          }
        });
      },
      spin(st, p) {               // dense horizontal lines; the cover snaps a quarter turn per beat, size jumps
        const gap = 28 - 10 * p;
        for (let y = (st.local * 40) % gap; y < H; y += gap) ctx.fillRect(0, y, W, 5);
        const sz = st.beat % 2 ? 640 : 820;
        coverAt(W / 2, 760, sz, st.local * 90 * deg);
      },
      droste(st, p, si) {         // the cover inside itself, each copy turned a little further
        const a = (12 + st.local * 7) * deg * (si % 2 ? -1 : 1);
        for (let k = 0; k < 9; k++) {
          const sz = 1400 * Math.pow(0.7, k);
          if (sz < 30) break;
          coverAt(W / 2, 760, sz, a * k);
        }
      },
      checker(st, p, si) {        // checkerboard shifting one cell per beat; three covers in a falling line
        const c = 180, off = (st.local * c) % (2 * c);
        for (let y = -2 * c; y < H + 2 * c; y += c) for (let x = -2 * c; x < W + 2 * c; x += c) {
          if ((((x + y) / c) % 2 + 2) % 2 === 0) ctx.fillRect(x + off, y, c, c);
        }
        for (let k = 0; k < 3; k++) coverAt(200 + k * 340, 300 + k * 420 + st.e * 0, 420, ((k % 2 ? 1 : -1) * 15 + st.local * 15) * deg);
      },
      rays(st, p) {               // straight rays from the cover, turning by a step per beat; the cover grows
        const n = 36 + Math.round(24 * p), a0 = st.local * 5 * deg;
        rot(W / 2, 760, a0, () => { for (let i = 0; i < n; i++) { ctx.rotate(TAU / n); ctx.beginPath(); ctx.moveTo(0, -6); ctx.lineTo(2400, -26); ctx.lineTo(2400, 26); ctx.lineTo(0, 6); ctx.fill(); } });
        coverAt(W / 2, 760, 420 + 200 * (st.local / 2), 0);
      },
      bars(st, p, si) {           // bars of different widths running sideways; two covers, one upright, one turned
        const r = rng(3 + si), ws = []; let x = 0;
        while (x < 3 * W) { const w = [20, 40, 80, 160][Math.floor(r() * 4)]; ws.push([x, w]); x += w + [20, 40, 80][Math.floor(r() * 3)]; }
        const off = -((st.local * 3 * U) % W);
        ws.forEach(([x0, w]) => ctx.fillRect(x0 + off, 0, w, H));
        coverAt(360, 520, 560, 0);
        coverAt(700, 1100, 560, 90 * deg * Math.round(st.local) + 0);
      },
      diamond(st, p) {            // square outlines turned 45 degrees stepping outward; the cover as a diamond
        const f = st.local % 1;
        ctx.lineWidth = 14;
        rot(W / 2, 760, 45 * deg, () => { for (let s2 = 500 + f * 160; s2 < 4000; s2 += 160) ctx.strokeRect(-s2 / 2, -s2 / 2, s2, s2); });
        coverAt(W / 2, 760, 520 + 60 * st.e, 45 * deg);
      },
    };

    window.drawFrame = (t) => {
      const st = clock(t), { sc, si } = st, p = build(t);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      const inv = si % 3 === 2; BG = inv ? Y : K; FG = inv ? K : Y;
      ctx.fillStyle = BG; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = FG; ctx.strokeStyle = FG;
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
