// Beat reel (user 17.12.26): graphic only, cut hard on the beat of the preview. The cover is always drawn whole and
// unchanged; it may be repeated, lined up and moved (user 17.12.26). Text = only the shop data (artist, title, label line,
// shop), static, never invented copy (user 17.12.26). Later the same day: colours from the cover, text = artist, title, label only. Usage: node render.js <workdir> <fontsdir> <out.mp4>
// <workdir> holds cover.png, meta.json, beats.json, bands.json (written by prepare.py).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const dir = process.argv[2];
const fonts = process.argv[3];
const out = process.argv[4];
const J = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const meta = J('meta.json'), beats = J('beats.json'), bands = J('bands.json');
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
    await add('HankenR', a.hr, {});
    const img = new Image(); img.src = 'data:image/png;base64,' + a.cover; await img.decode();
    const M = a.meta, BEATS = a.beats.beats, B = a.bands;
    const ctx = document.getElementById('c').getContext('2d');
    const Y = M.fg, K = M.bg;   // colours taken from the cover (user 17.12.26: always match the cover)
    const W = 1080, H = 1920, TAU = Math.PI * 2;
    const CS = 760, CX = 540, CY = 720;           // cover: fixed, whole, unchanged
    const top = CY - CS / 2, bot = CY + CS / 2, left = CX - CS / 2, right = CX + CS / 2;
    const low = (e) => (e[0] + e[1] + e[2]) / 3;
    const G_ = {
      bars(e, bi) {            // spectrum as vertical blocks above and below the cover
        const n = 16, gap = 10, bw = (W + 200 - gap * (n - 1)) / n;
        for (let i = 0; i < n; i++) {
          const h = 120 + e[i] * (top + 120);
          const h2 = 200 + e[(i + 5) % 16] * (H - bot + 200);
          const x = -100 + i * (bw + gap);
          ctx.fillRect(x, top - 30 - h, bw, h);
          ctx.fillRect(x, bot + 30, bw, h2);
        }
      },
      rings(e) {               // grooves: concentric rings, width from the low end
        const L = low(e);
        for (let i = 0; i < 30; i++) {
          ctx.lineWidth = 6 + L * 26 * (1 - i / 30);
          ctx.beginPath(); ctx.arc(CX, CY, CS * 0.62 + i * 52 + L * 40, 0, TAU); ctx.stroke();
        }
      },
      grid(e, bi) {            // square field, cells lit by band energy
        const s = 90, cols = Math.ceil(W / s) + 1, rows = Math.ceil(H / s) + 1;
        for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
          const band = (c * 3 + r * 5 + bi) % 16;
          if (e[band] > 0.55) ctx.fillRect(c * s + 6, r * s + 6, s - 12, s - 12);
        }
      },
      stripes(e) {             // horizontal bands, thickness from 16 bands
        let y = 0; let i = 0;
        y = -20; while (y < H + 40) { const h = 10 + e[i % 16] * 60; ctx.fillRect(0, y, W, h); y += h + 28; i++; }
      },
      disc(e) {                // one solid circle behind the cover, size from the kick
        const r = CS * 0.72 + low(e) * 520;
        ctx.beginPath(); ctx.arc(CX, CY, r, 0, TAU); ctx.fill();
      },
      frame(e) {               // nested square frames, step from mids
        const m = (e[6] + e[7] + e[8]) / 3;
        for (let i = 1; i <= 26; i++) { const d = i * (28 + m * 34); ctx.lineWidth = 6; ctx.strokeRect(left - d, top - d, CS + 2 * d, CS + 2 * d); }
      },
    };
    const SL = M.slots;
    const snap = (u) => 1 - Math.pow(1 - Math.min(1, u), 3);   // quick start, soft landing (user 17.12.26: lively, not ecstatic)
    const plate = (x, y, s, pad) => { ctx.fillStyle = K; ctx.fillRect(x - pad, y - pad, s + 2 * pad, s + 2 * pad); ctx.drawImage(img, x, y, s, s); };
    // cover systems: the artwork is always drawn whole and unchanged, only repeated, lined up and moved
    const C_ = {
      none() {},
      hero(e) { const k = low(e) * 14; plate(left, top - k, CS, 14); },
      tile(e, bi, u, cols) {           // wall of covers, rows shift sideways in opposite directions
        const s = W / cols, gap = 10, rows = Math.ceil(H / s) + 2;
        for (let r = -1; r < rows; r++) {
          const dir = r % 2 ? 1 : -1, off = ((snap(u) * 0.8 + bi * 0.5) * s * dir) % s;
          for (let c = -1; c <= cols; c++) plate(c * s + off + gap / 2, r * s + gap / 2, s - gap, 0);
        }
      },
      row(e, bi, u) {                  // one band of covers running through the centre, beyond both edges
        const s = 520, gap = 24, step = s + gap, off = -((snap(u) * 1.0 + bi * 0.37) * step) % step;
        for (let x = off - step; x < W + step; x += step) plate(x, CY - s / 2, s, 12);
      },
      column(e, bi, u) {               // vertical stack running up through the screen
        const s = 640, gap = 24, step = s + gap, off = -((snap(u) * 1.0 + bi * 0.5) * step) % step;
        for (let y = off - step; y < H + step; y += step) plate(CX - s / 2, y, s, 12);
      },
      cross(e) {                       // centre plus four covers half outside the frame, size from the kick
        const L = low(e), s = 560 + L * 60;
        [[0.02, 0.08], [0.98, 0.08], [0.02, 0.86], [0.98, 0.86]].forEach(([fx, fy]) => plate(fx * W - s / 2, fy * H - s / 2, s, 12));
        plate(left, top, CS, 14);
      },
      strips(e, bi, u) {               // three bands of covers, each racing the other way
        const s = 400, gap = 20, step = s + gap;
        for (let r = 0; r < 4; r++) {
          const dir = r % 2 ? 1 : -1, y = -80 + r * (s + 60);
          const off = ((snap(u) * 1.0 + bi * 0.41 + r * 0.33) * step * dir) % step;
          for (let x = off - 2 * step; x < W + 2 * step; x += step) plate(x, y, s, 10);
        }
      },
      diag(e, bi, u) {                 // covers stepping diagonally across the screen
        const s = 460, step = 340, off = ((snap(u) * 0.8 + bi * 0.3) * step) % step;
        for (let k = -3; k < 9; k++) plate(-260 + k * step + off, -260 + k * step + off, s, 12);
      },
    };
    window.drawFrame = (t, fi) => {
      let si = 0; for (let i = 0; i < SL.length; i++) if (t >= SL[i][0]) si = i;
      const t1 = si + 1 < SL.length ? SL[si + 1][0] : SL[si][0] + 0.5;
      const u = (t - SL[si][0]) / Math.max(0.05, t1 - SL[si][0]);
      const e = B[Math.min(B.length - 1, fi)];
      const [gk, ck] = SL[si][1].split('+');
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      const flash = SL[si][2] && t - SL[si][0] < 1 / 30;       // one soft accent frame, only on the landing
      ctx.fillStyle = flash ? Y : K; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = flash ? K : Y; ctx.strokeStyle = flash ? K : Y;
      // whole graphic layer jolts on each cut, settles fast
      const jolt = 0;                                           // no jolt any more (user 17.12.26)
      ctx.translate(jolt, 0);
      if (gk !== 'none') G_[gk](e, si);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      C_[ck === 'tile5' ? 'tile' : ck](e, si, u, ck === 'tile5' ? 5 : 3);
      // shop data only: artist, title, label (user 17.12.26: no genre, no shop, no outline, larger).
      // Monochrome covers: the text inverts against the graphics underneath (difference), so it stays readable without an outline.
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      if (M.colors === 'main') {      // user 18.12.26: text always readable: calm panel in the background colour behind the text
        ctx.font = '80px Archivo';
        const nl = Math.max(1, Math.ceil(ctx.measureText(M.artistFull).width / 960));
        ctx.fillStyle = K; ctx.fillRect(0, 1450 - (nl - 1) * 98 - 50, W, H);
      }
      if (M.mono && M.colors !== 'main') { ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#FFFFFF'; } else ctx.fillStyle = Y;
      ctx.textBaseline = 'top'; ctx.font = '80px Archivo';
      const words = M.artistFull.split(' '); const lines = []; let l = '';
      for (const w of words) { const t2 = l ? l + ' ' + w : w; if (ctx.measureText(t2).width > 960 && l) { lines.push(l); l = w; } else l = t2; }
      if (l) lines.push(l);
      const y0 = 1450 - (lines.length - 1) * 98;
      lines.forEach((ln, k) => ctx.fillText(ln, 60, y0 + k * 98));
      const yy = y0 + lines.length * 98 + 6;
      ctx.font = 'italic 76px Libre'; ctx.fillText(M.title, 60, yy);
      ctx.font = '44px HankenB'; ctx.fillText(M.label, 60, yy + 120);
      ctx.globalCompositeOperation = 'source-over';
      return document.getElementById('c').toDataURL('image/png');
    };
  }, { archivo: f64('ArchivoBlack-Regular.ttf'), libre: f64('LibreBaskerville-Italic.ttf'), hb: f64('HankenGrotesk-Bold.ttf'), hr: f64('HankenGrotesk-Regular.ttf'), cover: b64('cover.png'), meta, beats, bands });

  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < FPS * DUR; f++) {
    const url = await page.evaluate(([t, fi]) => window.drawFrame(t, fi), [f / FPS, f]);
    const ok = ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'));
    if (!ok) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
})();
