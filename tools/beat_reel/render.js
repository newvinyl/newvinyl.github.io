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
    const CS = 720, LEFT = 180, TOP = 360, CX = LEFT + CS / 2, CY = TOP + CS / 2;   // cover on the module grid

    // ---- beat clock -------------------------------------------------------------------------------------------
    const SL = M.slots, BT = SL.map(s => s[0]);
    const per = BT.length > 2 ? (BT[BT.length - 1] - BT[0]) / (BT.length - 1) : 0.5;
    const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
    // scenes: new scene at every track start and after 16 beats inside a track
    const ORDER = ['grid', 'tunnel', 'stack', 'bands'];
    const scenes = []; let inSeg = 0;
    SL.forEach((s, i) => {
      const segStart = s[1] === 'disc+hero';
      if (i === 0 || segStart || inSeg >= 16) { scenes.push({ t: s[0], b: i, kind: ORDER[scenes.length % ORDER.length] }); inSeg = 0; }
      inSeg++;
    });
    const clock = (t) => {
      let i = 0; for (let k = 0; k < BT.length; k++) if (t >= BT[k]) i = k;
      const nxt = i + 1 < BT.length ? BT[i + 1] : BT[i] + per;
      const u = (t - BT[i]) / Math.max(0.05, nxt - BT[i]);
      let si = 0; for (let k = 0; k < scenes.length; k++) if (t >= scenes[k].t) si = k;
      const sc = scenes[si];
      return { sc, si, local: (i - sc.b) + ease(u / 0.45) };   // moves in the first 45 % of the beat, then rests
    };
    const build = (t) => 0.35 + 0.65 * Math.min(1, t / (0.6 * DUR));   // gentle build-up, plateau from 60 %

    const rng = (seed) => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; };
    const plate = (x, y, s, pad) => { ctx.fillStyle = K; ctx.fillRect(x - pad, y - pad, s + 2 * pad, s + 2 * pad); ctx.drawImage(img, x, y, s, s); };
    const line = (x1, y1, x2, y2) => { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); };

    // text block: fixed on the grid, bottom left; measured once
    const TX = U, TY = 1560;
    ctx.font = '60px Archivo';
    const words = M.artistFull.split(' '); const AL = []; let l = '';
    for (const w of words) { const t2 = l ? l + ' ' + w : w; if (ctx.measureText(t2).width > 840 && l) { AL.push(l); l = w; } else l = t2; }
    if (l) AL.push(l);
    const tw = Math.max(...AL.map(x => ctx.measureText(x).width),
      (ctx.font = 'italic 50px Libre', ctx.measureText(M.title).width),
      (ctx.font = '30px HankenB', ctx.measureText(M.label).width));
    const ty0 = TY - (AL.length - 1) * 70;
    const TB = { x: 0, y: ty0 - U / 2, w: Math.min(W, Math.ceil((TX + tw + 48) / U) * U), h: 0 };
    TB.h = Math.ceil((TY + 70 + 64 + 54 + U / 2 - TB.y) / U) * U;
    const text = () => {
      ctx.fillStyle = K; ctx.fillRect(TB.x, TB.y, TB.w, TB.h);
      ctx.fillStyle = Y; ctx.fillRect(TX, TB.y + 24, U, 6);                 // small rule: ties the text to the grid
      ctx.textBaseline = 'top';
      ctx.font = '60px Archivo'; AL.forEach((ln, k) => ctx.fillText(ln, TX, ty0 + k * 70));
      ctx.font = 'italic 50px Libre'; ctx.fillText(M.title, TX, TY + 76);
      ctx.font = '30px HankenB'; ctx.fillText(M.label, TX, TY + 150);
    };

    // ---- scenes -----------------------------------------------------------------------------------------------
    const S = {
      grid(local, p, si) {        // module grid; a few solid cells drift one module per beat
        if (!ROUND) { ctx.lineWidth = 2; for (let x = 0; x <= W; x += U) line(x, 0, x, H); for (let y = 0; y <= H; y += U) line(0, y, W, y); }
        const r = rng(17 + si * 31), n = Math.round(6 + 12 * p), cells = [];
        while (cells.length < 18) { const c = Math.floor(r() * 9), rw = Math.floor(r() * 16); if (!cells.some(q => q[0] === c && q[1] === rw)) cells.push([c, rw, r() < 0.5 ? 1 : -1]); }
        cells.slice(0, n).forEach(([c, rw, d]) => {
          const x = ((((c + local * d) % 9) + 9) % 9) * U, y = rw * U;
          [x, x - W].forEach(xx => {
            if (ROUND) { ctx.beginPath(); ctx.arc(xx + U / 2, y + U / 2, U * 0.42, 0, TAU); ctx.fill(); }
            else ctx.fillRect(xx, y, U, U);
          });
        });
        plate(LEFT, TOP, CS, 20);
      },
      tunnel(local, p) {          // frames recede to the cover: depth, one step towards the viewer per beat
        const f = local % 1, q = 1.1, AR = H / W;
        ctx.lineWidth = 2;
        if (!ROUND) { const c = (CS + 80) / 2, D = 2000; [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sy]) => line(CX + sx * c, CY + sy * c, CX + sx * (c + D), CY + sy * (c + D * AR))); }   // rails through the frame corners
        for (let j = 0; j < 30; j++) {
          const s = (CS + 80) * Math.pow(q, j + f);
          if (s > 2.2 * W) break;
          ctx.lineWidth = 2 + 4 * (s / CS - 1) * (0.5 + 0.5 * p);
          if (ROUND) { ctx.beginPath(); ctx.arc(CX, CY, s / 2, 0, TAU); ctx.stroke(); }
          else { const h = CS + 80 + (s - CS - 80) * AR; ctx.strokeRect(CX - s / 2, CY - h / 2, s, h); }   // frames open to the 9:16 screen
        }
        plate(LEFT, TOP, CS, 20);
      },
      stack(local, p) {           // the cover repeated into depth towards a vanishing point, moving forward per beat
        const VP = { x: W + 500, y: -600 }, q = 0.8, f = local % 1;
        ctx.lineWidth = 2;
        for (let x = -W; x <= 2 * W; x += 2 * U) line(VP.x, VP.y, x, H);                              // rays to the vanishing point
        for (let j = 0; j < 24; j++) { const y = VP.y + (H - VP.y) * Math.pow(q, j - f); if (y > H || y < 0) continue; line(0, y, W, y); }
        const n = Math.round(3 + 3 * p);
        for (let k = n; k >= 1; k--) {
          const s = Math.pow(q, k - f), size = CS * s;
          const cx = VP.x + (CX - VP.x) * s, cy = VP.y + (CY - VP.y) * s;
          plate(cx - size / 2, cy - size / 2, size, 20 * s);
        }
        plate(LEFT, TOP, CS, 20);
      },
      bands(local, p, si) {       // vertical bands (round: rings) shifting one module per beat
        if (ROUND) {
          ctx.lineWidth = U * 0.3;
          const f = (local % 1) * U;
          for (let R = CS / 2 + 40 + f; R < 2 * H; R += U) { ctx.beginPath(); ctx.arc(CX, CY, R, 0, TAU); ctx.stroke(); }
        } else {
          const cols = p < 0.6 ? [1, 5] : [1, 3, 5, 7];
          cols.forEach((c, i) => {
            const d = i % 2 ? 1 : -1, off = ((local * 2 * U * d) % (6 * U) + 6 * U) % (6 * U);
            for (let y = off - 6 * U; y < H; y += 6 * U) ctx.fillRect(c * U, y, U, 4 * U);
          });
        }
        plate(LEFT, TOP, CS, 20);
      },
    };

    window.drawFrame = (t) => {
      const { sc, si, local } = clock(t), p = build(t);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.fillStyle = K; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = Y; ctx.strokeStyle = Y;
      S[sc.kind](local, p, si);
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
