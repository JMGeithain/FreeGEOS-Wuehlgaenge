#!/usr/bin/env python3
"""Programmsymbol von Wuehlgaenge: der Maulwurf guckt aus einer Kreuzung.
 Benutzt die Zeichenfunktionen aus make_sprites.py.

Erzeugt Wuehl/wgicon.goh (64x40, 48x30, 32x20, 15x15 - 4 Bit mit Maske),
icon/wuehl-64x40.pcx zum Nachbearbeiten im Icon-Editor und icon/vorschau.png.
Aufruf: python3 tools/make_icon.py
Copyright 2026 Johannes Moeller, Syhra - Apache License 2.0"""
from pathlib import Path
import numpy as np
from PIL import Image
import make_sprites as m

E = [tuple(v/255 for v in c) for c in m.EGA]
BLACK, RED, LRED, BROWN, LGREY, DGREY, YEL, WHITE, LBLUE = (E[i] for i in (0, 4, 12, 6, 7, 8, 14, 15, 9))

PINK = tuple(v/255 for v in (255, 85, 85))
def kopf(g, x, y, s):
    """Maulwurfskopf mit Grubenlampe, s = halbe Breite"""
    g.blob([(x,y-s),(x+s*.8,y-s*.6),(x+s,y+s*.3),(x+s*.7,y+s),(x-s*.7,y+s),(x-s,y+s*.3),(x-s*.8,y-s*.6)], E[8], BLACK, 1.1)
    g.blob([(x-s*.9,y-s*.35),(x-s*.7,y-s*1.05),(x,y-s*1.35),(x+s*.7,y-s*1.05),(x+s*.9,y-s*.35),(x,y-s*.55)], YEL, BLACK, 1.1)
    g.ell(x, y-s*.92, s*.24, s*.24, WHITE, BLACK, .9)
    for k in (-1, 1): g.ell(x+k*s*.4, y-s*.02, s*.25, s*.3, WHITE, BLACK, .8); g.ell(x+k*s*.36, y+s*.04, s*.1, s*.14, BLACK, None)
    g.ell(x, y+s*.45, s*.34, s*.25, PINK, BLACK, .9)

def icon(w, h):
    if w == 15:                                     # Werkzeug: nur der Kopf
        g = m.C(15, 15, 0, 0, 8); kopf(g, 7.5, 8.4, 5.6)
    else:
        g = m.C(64, 40, 0, 0, h/5)
        g.poly([(4,2),(60,2),(60,38),(4,38)], BROWN, BLACK, 1.2)
        for p in ([(4.6,12),(59.4,12),(59.4,28),(4.6,28)], [(23,2.6),(41,2.6),(41,37.4),(23,37.4)]): g.poly(p, YEL, None)
        for a, b, c in (((4,12),(23,12),(23,2)), ((60,12),(41,12),(41,2)), ((4,28),(23,28),(23,38)), ((60,28),(41,28),(41,38))): g.poly([a, b, c], None, BLACK, 1.3, False)
        for x, y in ((11,7),(52,33),(53,7),(12,33)): g.ell(x, y, 2.4, 1.8, LGREY, BLACK, .8)
        kopf(g, 32, 22, 12)
        for k in (-1, 1): g.ell(32+k*13, 31, 4.4, 3.4, PINK, BLACK, 1)
        g.poly([(50,17),(54,15.6),(56,18),(51,25)], LRED, BLACK, .9); g.ell(55, 14, 2, 1.4, E[10], BLACK, .7)
    rgb, al = g.rgba(); d = ((rgb[..., None, :]-np.array(m.EGA, float)[None, None])**2).sum(3)
    return np.where(al >= .5, d.argmin(2), -1)

def raw(p):
    """unkomprimiertes 4-Bit-Bitmap mit Maske, je Zeile Maske und Punkte"""
    out = []; h, w = p.shape
    for r in p:
        out += [int(''.join('1' if v >= 0 else '0' for v in r[x:x+8]).ljust(8, '0'), 2) for x in range(0, w, 8)]
        v = [max(int(q), 0) for q in r]+[0]*(w & 1); out += [v[i] << 4 | v[i+1] for i in range(0, len(v), 2)]
    return out

root = Path(__file__).resolve().parent.parent
out = ['/* Erzeugt von tools/make_icon.py - Wuehlgaenge-Symbol (Maulwurf im Gang) */\n\n']; pics = []
for name, size, style, w, h in (('WGLargeIconMoniker', 'large', 'icon', 64, 40), ('WGSmallIconMoniker', 'standard', 'icon', 48, 30),
                                ('WGTinyIconMoniker', 'tiny', 'icon', 32, 20), ('WGMiniIconMoniker', 'tiny', 'tool', 15, 15)):
    p = icon(w, h); assert p.shape == (h, w), p.shape; pics.append(p); d = raw(p)
    out.append('@visMoniker %s = {\n    size = %s;\n    style = %s;\n    aspectRatio = normal;\n    color = color4;\n'
               '    cachedSize = %d, %d;\n    gstring {\n\tGSDrawBitmapAtCP(%d),\n\tBitmap(%d, %d, BMC_UNCOMPACTED, (BMF_4BIT | BMT_MASK)),\n'
               '%s,\n\tGSEndString()\n    }\n}\n\n' % (name, size, style, w, h, len(d)+6, w, h,
               ',\n'.join('\t\t'+', '.join('0x%02x' % v for v in d[i:i+16]) for i in range(0, len(d), 16))))
(root/'Wuehl/wgicon.goh').write_text(''.join(out), newline='\n')
im = Image.fromarray(np.where(pics[0] < 0, 15, pics[0]).astype(np.uint8), 'P'); im.putpalette(sum(map(list, m.EGA), [])+[0]*720)
im.save(root/'icon/wuehl-64x40.pcx')
sheet = Image.new('RGB', (840, 176), (170, 170, 170)); x = 8
for p in pics:
    a = np.array(m.EGA, np.uint8)[np.maximum(p, 0)]; a[p < 0] = 170
    i = Image.fromarray(a).resize((p.shape[1]*4, p.shape[0]*4), 0); sheet.paste(i, (x, 8)); x += i.width+20
sheet.crop((0, 0, x, 176)).save(root/'icon/vorschau.png')
