// Beat reel, design 4 (user 19.12.26): the animation grows out of the cover.
// The reel opens on the cover; then its own elements take over: rows slide, the picture repeats and mirrors, a single
// line of the cover is drawn out into stripes, the field turns. Flat areas and lines in the cover's own colours only
// (posterised to its palette), patterns that repeat like the music, transitions that morph instead of cutting.
// Everything moves in steps on the beat and flows from one configuration into the next. Gentle build-up, no ending
// highlight. Text (artist, title, label) small and secondary, bottom left.
// Rendered with a WebGL fragment shader (headless Chromium, software GL), text on a 2D canvas on top.
// Usage: node render.js <workdir> <fontsdir> <out.mp4>; <workdir> holds cover.png and meta.json (prepare.py).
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

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  await page.setContent('<canvas id="g" width="1080" height="1920"></canvas><canvas id="c" width="1080" height="1920"></canvas>');
  await page.evaluate(async (a) => {
    const add = async (fam, data, desc) => { const f = new FontFace(fam, Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer, desc); await f.load(); document.fonts.add(f); };
    await add('Archivo', a.archivo, {});
    await add('Libre', a.libre, { style: 'italic' });
    await add('HankenB', a.hb, {});
    const img = new Image(); img.src = 'data:image/png;base64,' + a.cover; await img.decode();
    const M = a.meta, DUR = M.duration, W = 1080, H = 1920;
    const hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
    const SRC = (M.pal && M.pal.length >= 2 ? M.pal : [M.bg, M.fg]).slice(0, 4);
    const NPAL = SRC.length;
    const PAL = SRC.map(hex);
    while (PAL.length < 4) PAL.push(PAL[PAL.length - 1]);
    // background (outside the cover at the start) = the largest palette colour that is not near-white (never white)
    const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    const BGI = (() => { for (let i = 0; i < NPAL; i++) if (lum(PAL[i]) < 0.85) return i; return 0; })();
    const css = (c) => 'rgb(' + c.map(v => Math.round(v * 255)).join(',') + ')';

    // ---- WebGL ------------------------------------------------------------------------------------------------
    const gc = document.getElementById('g');
    const gl = gc.getContext('webgl', { preserveDrawingBuffer: true, antialias: false });
    const vs = 'attribute vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }';
    const fsrc = `
      precision highp float;
      uniform sampler2D tex; uniform vec3 pal[4]; uniform int npal; uniform vec3 bgc;
      uniform vec2 c; uniform float size, zoom, R, A, N, q, ang, frame, shear, rowS, panX, panY;
      float tri(float u){ return 1.0 - abs(mod(u, 2.0) - 1.0); }
      vec3 shade(vec2 px){
        vec2 p = vec2(px.x / 1080.0, (1920.0 - px.y) / 1080.0) - c;
        float s = sin(-ang), co = cos(-ang);
        p = vec2(co * p.x - s * p.y, s * p.x + co * p.y);
        vec2 uv = p / (size * zoom) + 0.5;   // zoom > 1: into the cover, its elements grow
        float row = floor(uv.y * N);
        uv.x += A * sin(row * 1.7 + shear);
        uv.y = mix(uv.y, rowS, q);
        uv += vec2(panX, panY);
        bool inside = uv.x >= 0.0 && uv.x <= 1.0 && uv.y >= 0.0 && uv.y <= 1.0;
        if (!inside && frame > 0.5) return bgc;
        vec2 t = vec2(tri(uv.x * R), tri(uv.y * R));
        vec3 col = texture2D(tex, vec2(t.x, t.y)).rgb;
        float bd = 1e9; vec3 best = pal[0];
        for (int i = 0; i < 4; i++) { if (i >= npal) break; float d = dot(col - pal[i], col - pal[i]); if (d < bd) { bd = d; best = pal[i]; } }
        return best;
      }
      void main(){
        vec2 f = gl_FragCoord.xy;
        vec3 s = shade(f + vec2(-0.25, -0.25)) + shade(f + vec2(0.25, -0.25)) + shade(f + vec2(-0.25, 0.25)) + shade(f + vec2(0.25, 0.25));
        gl_FragColor = vec4(s * 0.25, 1.0);
      }`;
    const sh = (type, src) => { const o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fsrc)); gl.linkProgram(prog); gl.useProgram(prog);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    // texture: power-of-two copy of the cover (top row first), linear filtering, posterised in the shader
    const tc = document.createElement('canvas'); tc.width = tc.height = 1024;
    const tctx = tc.getContext('2d'); tctx.drawImage(img, 0, 0, 1024, 1024);   // row 0 = top of the cover, as uv
    const tx = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tx);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, tc);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const U = (n) => gl.getUniformLocation(prog, n);
    gl.uniform3fv(U('pal'), new Float32Array(PAL.flat())); gl.uniform1i(U('npal'), NPAL);
    gl.uniform3fv(U('bgc'), new Float32Array(PAL[BGI]));
    gl.uniform1i(U('tex'), 0);

    // ---- music clock: beat position, stepped (snap on the beat, then hold) -----------------------------------
    const BT = M.slots.map(s => s[0]);
    const per = BT.length > 2 ? (BT[BT.length - 1] - BT[0]) / (BT.length - 1) : 0.5;
    const ease = (x) => { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
    const beatPos = (t) => {
      if (t < BT[0]) return { b: 0, s: 0 };
      let i = 0; for (let k = 0; k < BT.length; k++) if (t >= BT[k]) i = k;
      const nxt = i + 1 < BT.length ? BT[i + 1] : BT[i] + per;
      const u = (t - BT[i]) / Math.max(0.05, nxt - BT[i]);
      return { b: i + u, s: i + ease(u / 0.4) };
    };

    // ---- configurations: each one a way of reading the cover; the reel flows from one into the next ----------
    // zoom: into the cover's elements; R: repeats (mirrored); A/N: rows sliding; q: one line drawn out; ang: turn
    const CFG = [
      { zoom: 1.0, R: 1, A: 0.00, N: 6, q: 0.0, ang: 0, frame: 1 },     // the cover
      { zoom: 1.6, R: 1, A: 0.15, N: 6, q: 0.0, ang: 0, frame: 0 },     // rows begin to slide
      { zoom: 2.2, R: 2, A: 0.08, N: 8, q: 0.0, ang: 0, frame: 0 },     // elements repeat and mirror
      { zoom: 2.8, R: 1, A: 0.00, N: 6, q: 0.9, ang: 0, frame: 0 },     // one line of the cover becomes stripes
      { zoom: 2.0, R: 2, A: 0.12, N: 10, q: 0.0, ang: 45, frame: 0 },   // the field turns
      { zoom: 3.5, R: 1, A: 0.00, N: 6, q: 0.0, ang: 90, frame: 0 },    // big planes from a detail
      { zoom: 1.8, R: 2, A: 0.10, N: 8, q: 0.5, ang: 45, frame: 0 },    // lines and planes
      { zoom: 1.5, R: 2, A: 0.25, N: 6, q: 0.0, ang: 0, frame: 0 },     // rows again, wider
    ];
    const PHR = 8, MORPH = 2;                       // a new reading every 8 beats, morphing over 2 beats
    const seq = (k) => k === 0 ? 0 : 1 + ((k - 1) % (CFG.length - 1));
    const lerpC = (a, b, x) => { const o = {}; for (const k in a) o[k] = a[k] + (b[k] - a[k]) * x; return o; };
    const params = (bp) => {
      const k = Math.floor(bp.b / PHR), into = bp.b - k * PHR;
      let cfg = CFG[seq(k)];
      if (into > PHR - MORPH) cfg = lerpC(cfg, CFG[seq(k + 1)], ease((into - (PHR - MORPH)) / MORPH));
      return cfg;
    };

    // ---- text: small, bottom left, no background -------------------------------------------------------------
    const ctx = document.getElementById('c').getContext('2d');
    const TX = 120, TY = 1600;
    ctx.font = '56px Archivo';
    const words = M.artistFull.split(' '); const AL = []; let l = '';
    for (const w of words) { const t2 = l ? l + ' ' + w : w; if (ctx.measureText(t2).width > 840 && l) { AL.push(l); l = w; } else l = t2; }
    if (l) AL.push(l);
    const ty0 = TY - (AL.length - 1) * 64;
    const TL = [];
    AL.forEach((ln, k) => TL.push(['56px Archivo', ln, TX, ty0 + k * 64]));
    TL.push(['italic 46px Libre', M.title, TX, TY + 70]);
    TL.push(['28px HankenB', M.label, TX, TY + 138]);
    const HOLES = TL.map(([f, t2, x, y], k) => { ctx.font = f; const h = [58, 60, 32][Math.min(2, k - AL.length + 1 < 0 ? 0 : k - AL.length + 1)]; return [x - 16, y - 12, ctx.measureText(t2).width + 32, h + 22]; });
    for (let k = 0; k + 1 < HOLES.length; k++) HOLES[k][3] = Math.max(HOLES[k][3], HOLES[k + 1][1] - HOLES[k][1]);
    let TCOL = null, TBEAT = -1;

    window.drawFrame = (t) => {
      const bp = beatPos(t), P = params(bp);
      const build = Math.min(1, t / (0.6 * DUR));                 // gentle growth, plateau from 60 %
      const amp = 0.5 + 0.5 * build;
      const moving = 1 - P.frame;                                 // the cover itself stands still at the start
      gl.viewport(0, 0, W, H);
      gl.uniform2f(U('c'), 0.5, 0.74);
      gl.uniform1f(U('size'), 0.9);
      gl.uniform1f(U('zoom'), P.zoom);
      gl.uniform1f(U('R'), P.R);
      gl.uniform1f(U('A'), P.A * amp);
      gl.uniform1f(U('N'), Math.max(1, Math.round(P.N)));
      gl.uniform1f(U('q'), P.q);
      gl.uniform1f(U('ang'), P.ang * Math.PI / 180);
      gl.uniform1f(U('frame'), P.frame);
      gl.uniform1f(U('shear'), bp.s * Math.PI / 2);                 // rows change place on every beat, a 4-beat cycle
      gl.uniform1f(U('rowS'), 0.5 + 0.4 * Math.sin(Math.floor(bp.s / 2) * 1.3));
      gl.uniform1f(U('panX'), moving * 0.125 * bp.s * amp);         // the pattern travels one eighth per beat
      gl.uniform1f(U('panY'), moving * 0.0625 * bp.s);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      ctx.clearRect(0, 0, W, H);
      ctx.drawImage(gc, 0, 0);
      if (!TCOL) { let best = 0, bd = -1; for (let i = 0; i < NPAL; i++) { const x = Math.abs(lum(PAL[i]) - lum(PAL[BGI])); if (x > bd) { bd = x; best = i; } } TCOL = css(PAL[best]); }
      ctx.fillStyle = TCOL;
      ctx.textBaseline = 'top';
      ctx.save(); ctx.fillStyle = css(PAL[BGI]);                     // the pattern leaves a tight margin around each line
      HOLES.forEach(([x, y, w, h]) => ctx.fillRect(x, y, w, h)); ctx.restore();
      TL.forEach(([f, t2, x, y]) => { ctx.font = f; ctx.fillText(t2, x, y); });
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
