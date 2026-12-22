"""Animated ground for the record-of-the-day slides, style "flow" (user 22.12.26).

The cover lies flat on the ground: no shadow, no effect on the cover. Only the ground moves, slowly and barely
visibly, one full cycle per slide (seamless loop), no beat, no zoom, no fade in/out.
- Farbraster (flat graphic covers): the cover reduced to a few big colour fields, 28 % over the ground, the fields
  flow very slowly into each other.
- Licht und Korn (photos): fixed fine grain that drifts minimally, a very wide soft light wandering across.
- Both combined for covers between the two (gradients, airbrush).
Ground colour: dark cover -> its darkest colour; light cover -> the usual carousel colour (cover_palette), because the
lightest colour would break «type always yellow» and «never a white ground».
"""
import math

import numpy as np
from PIL import Image, ImageFilter

SW, SH = 270, 338


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = c
    return .2126 * ch(r) + .7152 * ch(g) + .0722 * ch(b)


def is_light(cov):
    return np.asarray(cov.convert("L").resize((128, 128)), np.float32).mean() / 255 > 0.5


def darkest(cov):
    q = cov.convert("RGB").resize((160, 160)).quantize(8)
    pal = q.getpalette()[:24]
    cols = [tuple(pal[i * 3:i * 3 + 3]) for n, i in q.getcolors() if n >= 0.03 * 160 * 160]
    return min(cols, key=lum)


def effect_for(cov):
    """'raster' for flat graphics (many hard edges), 'grain' for photos (soft, large calm areas), 'both' for
    gradients / airbrush (soft, but busy). Tested 22.12.26: KO YANG, Volkan Akin, Furz -> raster; D.O.D -> grain;
    Anah & Ginno -> both."""
    g = np.asarray(cov.convert("L").resize((256, 256)), np.float32)
    gx = np.abs(np.diff(g, axis=1))
    hard, calm = (gx > 40).mean(), (gx < 2).mean()
    if hard >= 0.04:
        return "raster"
    if calm > 0.5:
        return "grain"
    return "both"


def _up(a, W, H):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)


class Ground:
    def __init__(self, cov, BG, W, H, loop, effect=None, seed=7):
        self.W, self.H, self.loop = W, H, loop
        self.effect = effect or effect_for(cov)
        self.bg = np.array(BG, np.float32)
        yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
        self.g = np.asarray(cov.convert("RGB").resize((6, 7), Image.BOX), np.float32)
        self.u0, self.v0 = xx / SW * 6 - .5, yy / SH * 7 - .5
        rng = np.random.default_rng(seed)
        self.noise = np.asarray(Image.fromarray(np.clip(128 + rng.normal(0, 40, (H + 64, W + 64)), 0, 255).astype(np.uint8))
                                .filter(ImageFilter.GaussianBlur(.6)), np.float32) - 128
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.flat = np.ones((H, W, 3), np.float32) * self.bg

    def raster(self, t):
        ph = 2 * math.pi * t / self.loop
        u = np.clip(self.u0 + 0.45 * np.sin(ph + self.v0 * .7), 0, 5)
        v = np.clip(self.v0 + 0.35 * np.cos(ph + self.u0 * .6), 0, 6)
        i0 = np.floor(u).astype(int); j0 = np.floor(v).astype(int)
        i1 = np.minimum(i0 + 1, 5); j1 = np.minimum(j0 + 1, 6)
        fu = (u - i0)[..., None]; fv = (v - j0)[..., None]
        fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
        g = self.g
        c = (g[j0, i0] * (1 - fu) + g[j0, i1] * fu) * (1 - fv) + (g[j1, i0] * (1 - fu) + g[j1, i1] * fu) * fv
        a = self.bg * .72 + c * .28
        a = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32)
        return _up(a, self.W, self.H)

    def grain(self, t, base):
        ph = 2 * math.pi * t / self.loop
        cx = self.W / 2 + 420 * math.cos(ph); cy = 500 + 300 * math.sin(ph)
        light = np.exp(-(((self.xx - cx) / 700) ** 2 + ((self.yy - cy) / 700) ** 2))[..., None] * 0.09
        out = base + (255 - base) * light
        ox = int(32 + 31 * math.cos(ph)); oy = int(32 + 31 * math.sin(ph))
        return out + self.noise[oy:oy + self.H, ox:ox + self.W, None] * 0.14

    def frame(self, t):
        if self.effect == "raster":
            a = self.raster(t)
        elif self.effect == "grain":
            a = self.grain(t, self.flat)
        else:
            a = self.grain(t, self.raster(t))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
