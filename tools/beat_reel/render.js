// Beat reel, design 5 (user 19.12.26): the cover decides, the music moves it.
// prepare.py + analyze.py read the cover (letters, words, shapes, planes, photo tiles; typographic / graphic / photo)
// and the track (feel: step, bounce, sway, float; kick strength and envelope) and write a plan: a sequence of scenes,
// each a way of playing with the cover's own elements. Every reel gets its own sequence and parameters.
// This file only plays the plan: each scene places instances of the cover's sprites (the cover's own pixels, or
// a flat colour from the cover's palette); scenes flow into each other (morph), never a hard cut.
// The stronger the kick, the more movement. Text (artist, title, label) small and secondary, bottom left.
// Usage: node render.js <workdir> <fontsdir> <out.mp4>; <workdir> holds cover.png, sprites/, meta.json.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const dir = process.argv[2];
const fonts = process.argv[3];
const out = process.argv[4];
const meta = JSON.parse(fs.readFileSync(path.join(dir, 'meta.json'), 'utf8'));
const FPS = 30, DUR = meta.duration, W = 1080, H = 1920;
const b64 = (f) => fs.readFileSync(path.join(dir, f)).toString('base64');
const f64 = (f) => fs.readFileSync(path.join(fonts, f)).toString('base64');
const sprites = meta.cover_info.elements.map((e) => b64(path.join('sprites', e.f)));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  await page.setContent('<canvas id="c" width="1080" height="1920"></canvas>');
  await page.evaluate(async (a) => {
    const add = async (fam, data, desc) => { const f = new FontFace(fam, Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer, desc); await f.load(); document.fonts.add(f); };
    await add('Archivo', a.archivo, {});
    await add('Libre', a.libre, { style: 'italic' });
    await add('HankenB', a.hb, {});
    const load = async (d) => { const im = new Image(); im.src = 'data:image/png;base64,' + d; await im.decode(); return im; };
    const M = a.meta, CV = M.cover_info, MU = M.music, W = 1080, H = 1920;
    const COVER_IMG = await load(a.cover);
    const IMG = await Promise.all(a.sprites.map(load));
    const E = CV.elements;
    const COVER = { id: 'c', cx: 0.5, cy: 0.5, w: 1, h: 1, kind: 'cover' };
    const img = (e) => e.id === 'c' ? COVER_IMG : IMG[e.id];
    const byId = (id) => id === 'c' ? COVER : E[id];

    // ---- colours ------------------------------------------------------------------------------------------------
    const hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
    const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    const PAL = M.pal.map(hex);
    let NW = PAL.filter(c => lum(c) < 0.85);                         // backgrounds: never white
    if (!NW.length) NW = [PAL[0].map(v => v * 0.3)];
    const BG0 = (() => { const c = hex(CV.bg); return lum(c) < 0.85 ? c : NW[0]; })();
    const dist = (x, y) => Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]);
    const contrast = (bg) => { const l = PAL.filter(c => dist(c, bg) > 0.3); return (l.length ? l : [lum(bg) > 0.5 ? [0.06, 0.06, 0.06] : [0.96, 0.96, 0.92]]).sort((p, q) => Math.abs(lum(q) - lum(bg)) - Math.abs(lum(p) - lum(bg))); };
    const css = (c) => 'rgb(' + c.map(v => Math.round(v * 255)).join(',') + ')';
    const mixc = (p, q, x) => p.map((v, i) => v + (q[i] - v) * x);

    // ---- stage ----------------------------------------------------------------------------------------------
    const CX = 540, CY = 960, CS = 900;
    const FG = E.filter(e => e.kind === 'shape' || e.kind === 'letter').sort((p, q) => (p.kind === 'letter') - (q.kind === 'letter') || (q.area || 0) - (p.area || 0));
    const ROWS = E.filter(e => e.kind === 'row');
    const LET = E.filter(e => e.kind === 'letter').sort((p, q) => p.row - q.row || p.pos - q.pos);
    const SHP = E.filter(e => e.kind === 'shape');
    const TILES = E.filter(e => e.kind === 'tile');
    const SLICES = E.filter(e => e.kind === 'slice');
    const SPOTS = CV.spots.length ? CV.spots : [[0.5, 0.5]];
    const T = (e, o) => Object.assign({ e: e.id, x: CX, y: CY, s: 1, sx: 1, sy: 1, r: 0, a: 1, col: null, tint: 0, z: 0 }, o);
    const home = (e, z = 1, f = [0.5, 0.5]) => ({ x: CX + (f[0] - 0.5) * CS + (e.cx - f[0]) * CS * z, y: CY + (f[1] - 0.5) * CS + (e.cy - f[1]) * CS * z, s: z });
    const rot = (x, y, ang) => { const c = Math.cos(ang), s = Math.sin(ang); return [CX + (x - CX) * c - (y - CY) * s, CY + (x - CX) * s + (y - CY) * c]; };
    const easeIO = (x) => { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
    const mod = (x, n) => ((x % n) + n) % n;
    const lerp = (p, q, x) => p + (q - p) * x;
    const mulberry = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    // stepped lerp between discrete states k and k+1 (the clock decides how it moves between them)
    const stepL = (bs, f) => { const i = Math.floor(bs), fr = bs - i; const p = f(i), q = f(i + 1); return [lerp(p[0], q[0], easeIO(fr)), lerp(p[1], q[1], easeIO(fr))]; };
    const fgOrCover = () => FG.length ? FG : [COVER];

    // ---- moves: init(P, rnd) -> state; at(S, bs, A) -> list of instances; A = amplitude (feel x kick) -----------
    const MV = {
      hold: { init: () => ({}), at: () => [T(COVER, home(COVER))] },
      zoom_detail: {
        init: (P, rnd) => ({ sp: SPOTS.slice().sort(() => rnd() - 0.5) }),
        at: (S, bs, A, P) => {
          const k = bs / P.every, i = Math.floor(k), fr = easeIO(k - i), n = S.sp.length;
          const p = S.sp[mod(i, n)], q = S.sp[mod(i + 1, n)];
          const f = [lerp(p[0], q[0], fr), lerp(p[1], q[1], fr)];
          const z = P.z * (1 + 0.05 * A * Math.sin(Math.PI * bs / 2));
          const h = { x: CX + (0.5 - f[0]) * CS * z, y: CY + (0.5 - f[1]) * CS * z, s: z };   // the detail comes to the centre
          return [T(COVER, h)];
        } },
      rotate_field: {
        init: () => ({}),
        at: (S, bs, A, P) => {
          const ang = P.dir * P.step * Math.PI / 180 * bs / P.every * Math.min(1, 0.4 + A);
          return fgOrCover().map(e => { const h = home(e, P.z); const [x, y] = rot(h.x, h.y, ang); return T(e, { x, y, s: h.s, r: ang, z: 1 }); });
        } },
      rows_slide: {
        init: (P, rnd) => ({ d: ROWS.map((_, i) => (i % 2 ? 1 : -1) * P.flip * (0.7 + 0.6 * rnd())) }),
        at: (S, bs, A, P) => {
          const out = SHP.map(e => T(e, home(e)));
          ROWS.forEach((e, i) => {
            const h = home(e), wpx = e.w * CS;
            if (P.mode === 'swing') {
              out.push(T(e, { x: h.x + S.d[i] * P.amp * CS * A * Math.sin(Math.PI * bs / P.per), y: h.y, z: 2 }));
            } else {
              const span = W + wpx, x0 = h.x + S.d[i] * P.speed * CS * A * bs;
              const x = mod(x0 + wpx / 2, span) - wpx / 2;
              out.push(T(e, { x, y: h.y, z: 2 }), T(e, { x: x - span, y: h.y, z: 2 }));
              out[out.length - 1].k = 1;
            }
          });
          return out;
        } },
      letters_grid: {
        init: (P) => {
          const n = LET.length, C = P.cols, R = Math.ceil(n / C);
          let cell = 960 / C; if (R * cell > 1250) cell = 1250 / R;
          const x0 = CX - C * cell / 2, y0 = 160 + (1250 - R * cell) / 2;
          return { n, pos: (j) => [x0 + (j % C + 0.5) * cell, y0 + (Math.floor(j / C) + 0.5) * cell], cell };
        },
        at: (S, bs, A, P, bg) => {
          const cc = contrast(bg);
          return LET.map((e, j) => {
            const [x, y] = stepL(bs * Math.min(1, 0.3 + A), (k) => S.pos(mod(j + k * P.shift, S.n)));
            const s = 0.72 * S.cell / (Math.max(e.w, e.h) * CS);
            const k = Math.floor(bs);
            return T(e, { x, y, s, col: P.colorize ? cc[mod(j + k, cc.length)] : null, tint: P.colorize ? 1 : 0, z: 2 });
          });
        } },
      word_stack: {
        init: (P) => { const rs = ROWS.slice().sort((p, q) => q.w - p.w); const e = rs[Math.min(P.pick, rs.length - 1)]; const s = 0.9 * W / (e.w * CS); return { e, s, hp: e.h * CS * s * P.gap }; },
        at: (S, bs, A, P, bg) => {
          const cc = contrast(bg), N = Math.ceil(1600 / S.hp) + 2, out = [];
          for (let k = 0; k < N; k++) {
            const y = 60 + mod(k * S.hp - bs * P.speed * S.hp * A, N * S.hp) - S.hp / 2;
            const o = T(S.e, { x: CX, y, s: S.s, sx: P.mirror && k % 2 ? -1 : 1, col: cc[k % cc.length], tint: k % 3 === 0 ? 0 : 1, z: 2 });
            o.k = k; out.push(o);
          }
          return out;
        } },
      letter_pop: {
        init: () => ({}),
        at: (S, bs, A, P, bg) => {
          const cc = contrast(bg), i = Math.floor(bs), fr = bs - i;
          return SHP.map(e => T(e, home(e, P.z))).concat(LET.map((e, j) => {
            const on = mod(j, P.m) === mod(i, P.m), pulse = on ? 1 - easeIO(fr) * 0.85 : 0;
            const h = home(e, P.z);
            return T(e, { x: h.x, y: h.y, s: h.s * (1 + P.pop * A * pulse), col: cc[0], tint: pulse, z: on ? 3 : 2 });
          }));
        } },
      color_cycle: {
        init: () => ({}),
        bg: (S, bs, P) => { const i = Math.floor(bs), fr = easeIO(bs - i); return mixc(NW[mod(P.bg + i, NW.length)], NW[mod(P.bg + i + 1, NW.length)], fr); },
        at: (S, bs, A, P, bg) => {
          const i = Math.floor(bs), cc = contrast(bg);
          return fgOrCover().map((e, j) => T(e, Object.assign(home(e, P.z, [P.fx, P.fy]), { col: cc[mod((e.ci || 0) + i + j % 2, cc.length)], tint: e.kind === 'cover' ? 0 : 1, z: 1 })));
        } },
      explode: {
        init: (P, rnd) => ({ v: fgOrCover().map(e => { let dx = e.cx - 0.5, dy = e.cy - 0.5; const l = Math.hypot(dx, dy); if (l < 0.05) { const a = rnd() * 6.283; dx = Math.cos(a); dy = Math.sin(a); } else { dx /= l; dy /= l; } return [dx, dy, 0.6 + 0.8 * rnd(), rnd() * 2 - 1]; }) }),
        at: (S, bs, A, P) => {
          const amt = A * P.amp * 0.5 * (1 - Math.cos(2 * Math.PI * bs / P.cyc));
          return fgOrCover().map((e, j) => { const h = home(e), v = S.v[j]; return T(e, { x: h.x + v[0] * amt * CS * v[2], y: h.y + v[1] * amt * CS * v[2], s: 1, r: v[3] * P.spin * Math.PI / 180 * amt / Math.max(0.01, P.amp), z: 1 }); });
        } },
      tile: {
        init: (P) => { let c = SHP.filter(e => e.area > 0.004 && e.area < 0.5 && e.cls !== 'free'); if (!c.length) c = SHP.filter(e => e.area > 0.002 && e.area < 0.5); const e = c[P.pick % c.length]; const cell = W / P.cols; return { e, cell, R: Math.ceil(1600 / cell) + 1, round: e.cls === 'circle' }; },
        at: (S, bs, A, P, bg) => {
          const cc = contrast(bg), out = [], s = 0.8 * S.cell / (Math.max(S.e.w, S.e.h) * CS);
          for (let r = 0; r < S.R; r++) for (let q = 0; q < P.cols; q++) {
            const sg = (q + r) % 2 ? 1 : -1;
            const o = T(S.e, { x: (q + 0.5) * S.cell, y: 60 + (r + 0.5) * S.cell, s: s * (S.round ? 1 + 0.18 * A * Math.sin(Math.PI * bs / 2 + q + r) : 1),
              r: S.round ? 0 : sg * P.rot * Math.PI / 180 * bs / 2 * Math.min(1, 0.3 + A), col: cc[(q + r) % Math.min(2, cc.length)], tint: (q + r) % 3 === 2 ? 0 : 1, z: 1 });
            o.k = r * 16 + q; out.push(o);
          }
          return out;
        } },
      orbit: {
        init: (P, rnd) => ({ v: fgOrCover().map(() => rnd() * 2 - 1) }),
        at: (S, bs, A, P) => {
          const ang = P.dir * P.step * Math.PI / 180 * bs * Math.min(1, 0.3 + A);
          return fgOrCover().map((e, j) => { const h = home(e); const f = 1 + P.spread * S.v[j] * Math.sin(Math.PI * bs / 4) * A; const [x, y] = rot(CX + (h.x - CX) * f, CY + (h.y - CY) * f, ang); return T(e, { x, y, r: ang, z: 1 }); });
        } },
      scale_seq: {
        init: (P) => ({ L: SHP.slice(0, P.n) }),
        at: (S, bs, A, P) => {
          const i = Math.floor(bs), fr = bs - i, n = S.L.length;
          return FG.map(e => { const j = S.L.indexOf(e); const on = j >= 0 && mod(i, n) === j; const p = on ? 1 - easeIO(fr) * 0.7 : 0; const h = home(e); return T(e, { x: h.x, y: h.y, s: 1 + (P.grow - 1) * A * p, z: on ? 3 : 1 }); });
        } },
      echo: {
        init: () => ({}),
        at: (S, bs, A, P, bg) => {
          const cc = contrast(bg), out = [], a = P.ang * Math.PI / 180, sp = P.step * CS * (0.4 + 0.6 * A * (0.5 - 0.5 * Math.cos(Math.PI * bs / 2)));
          fgOrCover().forEach(e => {
            const h = home(e);
            for (let k = P.n; k >= 0; k--) { const o = T(e, { x: h.x + Math.cos(a) * sp * k, y: h.y + Math.sin(a) * sp * k, col: k ? cc[k % cc.length] : null, tint: k ? 1 : 0, z: -k }); o.k = k; out.push(o); }
          });
          return out;
        } },
      mirror: {
        init: () => ({}),
        at: (S, bs, A, P) => {
          const d = P.s * CS / 2, ang = P.step * Math.PI / 180 * bs / 4 * Math.min(1, 0.3 + A), out = [];
          [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([u, v], k) => { const [x, y] = rot(CX + u * d, CY + v * d, ang); const o = T(COVER, { x, y, s: P.s, sx: u, sy: v, r: ang, z: 1 }); o.k = k; out.push(o); });
          return out;
        } },
      tile_shuffle: {
        init: (P, rnd) => { const perms = [TILES.map((_, i) => i)]; for (let k = 1; k < 80; k++) { const p = perms[k - 1].slice(); for (let s = 0; s < 3; s++) { const i = Math.floor(rnd() * p.length), j = Math.floor(rnd() * p.length); [p[i], p[j]] = [p[j], p[i]]; } perms.push(p); } return { perms }; },
        at: (S, bs, A) => TILES.map((e, j) => { const [x, y] = stepL(bs * Math.min(1, 0.3 + A), (k) => { const t = TILES[S.perms[Math.max(0, Math.min(79, k))][j]]; const h = home(t); return [h.x, h.y]; }); return T(e, { x, y, z: 1 }); }) },
      slices: {
        init: () => ({}),
        at: (S, bs, A, P) => SLICES.map((e, i) => { const h = home(e); return T(e, { x: h.x + (i % 2 ? 1 : -1) * P.amp * CS * A * Math.sin(Math.PI * bs / P.per + i * P.ph), y: h.y, z: 1 }); }) },
      mosaic: {
        init: () => ({}),
        at: (S, bs, A, P) => {
          const g = 1 + P.gap * (0.5 - 0.5 * Math.cos(Math.PI * bs / 2)) * A;
          return TILES.map((e) => { const h = home(e); return T(e, { x: CX + (h.x - CX) * g, y: CY + (h.y - CY) * g, s: 1 - P.gap * 0.5 * A, r: ((e.r + e.q) % 2 ? 1 : -1) * P.rot * Math.PI / 180 * bs / 4 * Math.min(1, 0.3 + A), z: 1 }); });
        } },
    };

    // ---- music clock ------------------------------------------------------------------------------------------------
    const BT = M.slots.map(s => s[0]);
    const per = BT.length > 2 ? (BT[BT.length - 1] - BT[0]) / (BT.length - 1) : 0.5;
    const ease3 = (x) => { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
    const beatAt = (t) => {
      if (t < BT[0]) return (t - BT[0]) / per;
      let i = 0; for (let k = 0; k < BT.length; k++) if (t >= BT[k]) i = k;
      const nxt = i + 1 < BT.length ? BT[i + 1] : BT[i] + per;
      return i + Math.min(1, (t - BT[i]) / Math.max(0.05, nxt - BT[i]));
    };
    // feel (user 19.12.26): step = snap on the beat; bounce = rocking, still on the beat; sway = half time, gliding;
    // float = no steps at all, slow drift
    const CLOCK = {
      step: (b) => { const i = Math.floor(b); return i + ease3((b - i) / 0.4); },
      bounce: (b) => { const i = Math.floor(b); return i + 0.5 - 0.5 * Math.cos(Math.PI * (b - i)); },
      sway: (b) => { const c = b / 2, i = Math.floor(c); return 2 * (i + 0.5 - 0.5 * Math.cos(Math.PI * (c - i))); },
      float: (b) => b * 0.5,
    };
    const FEELAMP = { float: 0.45, sway: 0.7, bounce: 0.9, step: 1.0 };
    const KICK = MU.kick, KENV = MU.kenv;

    // ---- scenes ---------------------------------------------------------------------------------------------------
    let sb = 0;
    const SC = M.plan.map((p) => {
      const P = Object.assign({}, p.P), mv = MV[p.move] || MV.hold;
      const S = mv.init(P, mulberry(P.seed || 1));
      const o = { mv, P, S, sb, L: p.beats, feel: p.feel || MU.feel };
      sb += p.beats; return o;
    });
    const sceneBg = (sc, bs) => sc.mv.bg ? sc.mv.bg(sc.S, bs, sc.P) : (sc.mv === MV.hold ? BG0 : NW[mod(sc.P.bg || 0, NW.length)]);
    const evalScene = (sc, b, frozen) => {
      const C = CLOCK[sc.feel] || CLOCK.bounce;
      const bs = frozen ? 0 : C(b) - C(sc.sb);
      const A = FEELAMP[sc.feel] * (0.55 + 0.45 * KICK);
      const bg = sceneBg(sc, bs);
      const I = new Map();
      const cc = contrast(bg);
      sc.mv.at(sc.S, bs, A, sc.P, bg).forEach(o => {
        // an element in its own colour must never vanish in the background: then it takes a contrasting cover colour
        const e = byId(o.e);
        if (e.ci !== undefined && o.tint < 1 && dist(PAL[e.ci] || [0, 0, 0], bg) < 0.3) { o.col = cc[0]; o.tint = 1; }
        I.set(o.e + ':' + (o.k || 0), o);
      });
      return { bg, I };
    };
    const lerpT = (p, q, x) => {
      const o = {};
      for (const k of ['x', 'y', 's', 'sx', 'sy', 'r', 'a', 'tint']) o[k] = lerp(p[k], q[k], x);
      o.e = p.e; o.z = x < 0.5 ? p.z : q.z;
      o.col = p.col && q.col ? mixc(p.col, q.col, x) : (p.col || q.col);
      if (!p.col) o.tint = q.tint * x; else if (!q.col) o.tint = p.tint * (1 - x);
      return o;
    };
    const frameState = (t) => {
      const b = beatAt(t);
      let k = 0; for (let i = 0; i < SC.length; i++) if (b >= SC[i].sb) k = i;
      const sc = SC[k], lb = b - sc.sb;
      const A = evalScene(sc, b, false);
      const mw = Math.min(sc.L / 2, (sc.feel === 'float' || sc.feel === 'sway') ? 4 : 2);
      if (k + 1 < SC.length && lb > sc.L - mw) {
        const x = easeIO((lb - (sc.L - mw)) / mw), B = evalScene(SC[k + 1], b, true);
        const I = new Map();
        for (const [key, p] of A.I) I.set(key, lerpT(p, B.I.get(key) || Object.assign({}, p, { a: 0 }), x));
        for (const [key, q] of B.I) if (!A.I.has(key)) I.set(key, lerpT(Object.assign({}, q, { a: 0 }), q, x));
        return { bg: mixc(A.bg, B.bg, x), I, feel: sc.feel };
      }
      return { bg: A.bg, I: A.I, feel: sc.feel };
    };

    // ---- drawing ----------------------------------------------------------------------------------------------------
    const cv = document.getElementById('c'), ctx = cv.getContext('2d');
    ctx.imageSmoothingQuality = 'high';
    const scratch = document.createElement('canvas'), sctx = scratch.getContext('2d');
    const drawInst = (o) => {
      if (o.a <= 0.003) return;
      const e = byId(o.e), im = img(e);
      const w = e.w * CS * o.s, h = e.h * CS * o.s;
      ctx.save();
      ctx.translate(o.x, o.y); ctx.rotate(o.r); ctx.scale(o.sx, o.sy);
      ctx.globalAlpha = Math.max(0, Math.min(1, o.a));
      if (o.tint < 0.999) ctx.drawImage(im, -w / 2, -h / 2, w, h);
      if (o.col && o.tint > 0.001) {
        const sw = Math.max(2, Math.ceil(Math.abs(w))), shh = Math.max(2, Math.ceil(Math.abs(h)));
        if (scratch.width < sw || scratch.height < shh) { scratch.width = Math.max(scratch.width, sw); scratch.height = Math.max(scratch.height, shh); }
        sctx.globalCompositeOperation = 'source-over'; sctx.clearRect(0, 0, scratch.width, scratch.height);
        sctx.drawImage(im, 0, 0, sw, shh);
        sctx.globalCompositeOperation = 'source-in'; sctx.fillStyle = css(o.col); sctx.fillRect(0, 0, sw, shh);
        ctx.globalAlpha = Math.max(0, Math.min(1, o.a * o.tint));
        ctx.drawImage(scratch, 0, 0, sw, shh, -w / 2, -h / 2, w, h);
      }
      ctx.restore();
    };

    // ---- text: small, bottom left ---------------------------------------------------------------------------------
    const TX = 120, TY = 1600;
    ctx.font = '56px Archivo';
    const words = M.artistFull.split(' '); const AL = []; let l = '';
    for (const w of words) { const t2 = l ? l + ' ' + w : w; if (ctx.measureText(t2).width > 840 && l) { AL.push(l); l = w; } else l = t2; }
    if (l) AL.push(l);
    const ty0 = TY - (AL.length - 1) * 64;
    const TL = [];
    AL.forEach((ln, k) => TL.push(['56px Archivo', ln, TX, ty0 + k * 64]));
    // long titles shrink to fit the 840 px text column (22.12.26: «… (Wipe The Needle Remixes)» ran off the frame)
    let tsz = 46; ctx.font = 'italic 46px Libre';
    while (tsz > 28 && ctx.measureText(M.title).width > 840) { tsz -= 2; ctx.font = 'italic ' + tsz + 'px Libre'; }
    TL.push(['italic ' + tsz + 'px Libre', M.title, TX, TY + 70 + (46 - tsz) / 2]);
    TL.push(['28px HankenB', M.label, TX, TY + 138]);
    const HOLES = TL.map(([f, t2, x, y], k) => { ctx.font = f; const h = [58, 60, 32][Math.min(2, k - AL.length + 1 < 0 ? 0 : k - AL.length + 1)]; return [x - 16, y - 12, ctx.measureText(t2).width + 32, h + 22]; });
    for (let k = 0; k + 1 < HOLES.length; k++) HOLES[k][3] = Math.max(HOLES[k][3], HOLES[k + 1][1] - HOLES[k][1]);

    window.drawFrame = (t) => {
      const F = frameState(t);
      const ke = KENV[Math.min(KENV.length - 1, Math.round(t * 30))] || 0;
      const punch = (F.feel === 'step' || F.feel === 'bounce') ? KICK * ke : 0;      // the kick pushes the picture
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.fillStyle = css(F.bg); ctx.fillRect(0, 0, W, H);
      const sc = 1 + 0.035 * punch;
      ctx.setTransform(sc, 0, 0, sc, CX * (1 - sc), CY * (1 - sc) - (F.feel === 'bounce' ? 14 * punch : 0));
      [...F.I.values()].sort((p, q) => p.z - q.z).forEach(drawInst);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.fillStyle = css(F.bg);
      HOLES.forEach(([x, y, w, h]) => ctx.fillRect(x, y, w, h));
      const tc = contrast(F.bg)[0];
      ctx.fillStyle = css(tc); ctx.textBaseline = 'top';
      TL.forEach(([f, t2, x, y]) => { ctx.font = f; ctx.fillText(t2, x, y); });
      return cv.toDataURL('image/png');
    };
  }, { archivo: f64('ArchivoBlack-Regular.ttf'), libre: f64('LibreBaskerville-Italic.ttf'), hb: f64('HankenGrotesk-Bold.ttf'), cover: b64('cover.png'), sprites, meta });

  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N = Math.round(FPS * DUR);
  for (let f = 0; f < N; f++) {
    const url = await page.evaluate((t) => window.drawFrame(t), f / FPS);
    const ok = ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'));
    if (!ok) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await browser.close();
})();
