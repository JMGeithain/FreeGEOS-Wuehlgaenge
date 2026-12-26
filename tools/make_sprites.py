#!/usr/bin/env python3
"""Zeichnet die Bilder von Wuehlgaenge (Erdstuecke, Tiere, Vorraete, Wiese)
und schreibt Wuehl/wgsprite.goh sowie die Liste der Bloecke in wuehl.gp.

Jedes Bild gibt es in vier Groessen (8/8, 11/8, 14/8, 18/8) und in zwei
Saetzen:
  A  GEOS-Farbpalette mit 256 Farben
  B  die 16 Standardfarben (fuer VGA), nur in den ersten beiden Groessen

Aufruf: python3 tools/make_sprites.py    (braucht numpy, pillow, cairocffi)
Copyright 2026 Johannes Moeller, Syhra - Apache License 2.0"""
from pathlib import Path
import math
import numpy as np
from PIL import Image
import cairocffi as cairo

EGA = [(0,0,0),(0,0,170),(0,170,0),(0,170,170),(170,0,0),(170,0,170),(170,85,0),(170,170,170),
       (85,85,85),(85,85,255),(85,255,85),(85,255,255),(255,85,85),(255,85,255),(255,255,85),(255,255,255)]
SCALES = (8, 11, 14, 18)
OUT = (.17, .08, .05)                     # Umriss, dunkles Braun

# ------------------------------------------------------------- Zeichenhilfe
class C:
    """Flaeche w x h Einheiten; (ax, ay) = Bezugspunkt fuer das Programm"""
    def __init__(s, w, h, ax, ay, z):
        s.z = z/8; s.w, s.h = math.ceil(w*s.z), math.ceil(h*s.z)
        s.ax, s.ay = round(ax*s.z), round(ay*s.z)
        s.sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.w*4, s.h*4)
        s.c = cairo.Context(s.sf); s.c.scale(4*s.z, 4*s.z)
        s.c.set_line_join(cairo.LINE_JOIN_ROUND); s.c.set_line_cap(cairo.LINE_CAP_ROUND)
        s.soft = .25                      # Anteil Rasterung
    def paint(s, fill, line=OUT, w=1.5):
        """den Pfad fuellen und umranden"""
        if line is not None:
            s.c.set_source_rgb(*line); s.c.set_line_width(2*w if fill is not None else w)
            s.c.stroke_preserve()
        if fill is not None: s.c.set_source_rgb(*fill); s.c.fill()
        else: s.c.new_path()
    def ell(s, x, y, rx, ry, fill, line=OUT, w=1.5, rot=0):
        s.c.new_path(); s.c.save(); s.c.translate(x, y); s.c.rotate(math.radians(rot)); s.c.scale(rx, ry); s.c.arc(0, 0, 1, 0, 7); s.c.restore(); s.paint(fill, line, w)
    def blob(s, pts, fill, line=OUT, w=1.5, closed=True):
        """glatte Kurve durch die Punkte (Catmull-Rom)"""
        n = len(pts); g = (lambda i: pts[i % n]) if closed else (lambda i: pts[max(0, min(n-1, i))])
        s.c.new_path(); s.c.move_to(*pts[0])
        for i in range(n if closed else n-1):
            a, b, c, d = g(i-1), g(i), g(i+1), g(i+2)
            s.c.curve_to(b[0]+(c[0]-a[0])/6, b[1]+(c[1]-a[1])/6, c[0]-(d[0]-b[0])/6, c[1]-(d[1]-b[1])/6, *c)
        if closed: s.c.close_path()
        s.paint(fill, line, w)
    def poly(s, pts, fill, line=OUT, w=1.5, closed=True):
        s.c.new_path()
        for p in pts: s.c.line_to(*p)
        if closed: s.c.close_path()
        s.paint(fill, line, w)
    def rgba(s):
        """auf Bildpunkte gemittelt: Farbe 0..255 und Deckung 0..1"""
        a = np.frombuffer(bytes(s.sf.get_data()), np.uint8).reshape(s.h*4, s.w*4, 4).astype(float)
        a = a.reshape(s.h, 4, s.w, 4, 4).mean((1, 3)); al = a[..., 3]/255
        return a[..., 2::-1]/np.maximum(al, 1e-6)[..., None], al

class R:
    """fertig gerechnetes Bild (Erdstuecke)"""
    def __init__(s, rgb, al, ax, ay): s._ = rgb, al; s.h, s.w = al.shape; s.ax, s.ay = ax, ay; s.soft = .9
    def rgba(s): return s._

def hexc(v):
    """Farbe, auf den Farbwuerfel 6 x 6 x 6 gerundet: bleibt ueberall glatt"""
    return tuple(round(int(v[i:i+2], 16)/51)/5 for i in (0, 2, 4))

# --------------------------------------------------------------- Erdstuecke
CELL = 46
def tile_pic(z, mask):
    """Ein Stueck Erde mit Gaengen. mask: 1 oben, 2 rechts, 4 unten, 8 links.
    Gerechnet: Abstand zum Gang -> Boden, Wand, Erde; Licht von links oben."""
    n = int(CELL*z/8); u = 3; N = n*u
    g = (np.arange(N)+.5)/u/(z/8); X, Y = np.meshgrid(g, g); c = CELL/2; rad = 10.5
    rng = np.random.default_rng(100+mask); wob = lambda a, k: .55*np.sin(a*.42+k)+.4*np.sin(a*.83+2*k)
    fade = lambda v: np.clip(np.minimum(v, CELL-v)/7, 0, 1)      # an den Kanten passt alles zusammen
    ds = [np.hypot(X-c, Y-c)-rad-.8]
    if mask & 1: ds.append(np.where(Y <= c, np.abs(X-c+wob(Y, 1)*fade(Y))-rad, 99))
    if mask & 4: ds.append(np.where(Y >= c, np.abs(X-c+wob(Y, 3)*fade(Y))-rad, 99))
    if mask & 2: ds.append(np.where(X >= c, np.abs(Y-c+wob(X, 5)*fade(X))-rad, 99))
    if mask & 8: ds.append(np.where(X <= c, np.abs(Y-c+wob(X, 7)*fade(X))-rad, 99))
    # weich verschmelzen
    k = 2.2; d = -np.log(sum(np.exp(-np.minimum(v, 40)/k) for v in ds))*k+.7
    # Rauschen der Erde
    def noise(cells, seed):
        r = np.random.default_rng(seed+mask).uniform(-1, 1, (cells+1, cells+1)); p = np.linspace(0, cells, N, endpoint=False); i = p.astype(int); f = p-i; f = f*f*(3-2*f)
        a = r[np.ix_(i, i)]*(1-f)+r[np.ix_(i, i+1)]*f; b = r[np.ix_(i+1, i)]*(1-f)+r[np.ix_(i+1, i+1)]*f
        return a*(1-f[:, None])+b*f[:, None]
    ns = noise(9, 1)*.55+noise(21, 2)*.45
    soil = np.array([112, 68, 34.])[None, None]*(1+.22*ns[..., None])
    floor = np.array([232, 188, 122.])[None, None]*(1+.055*ns[..., None])
    # Boden: Schatten der Wand von links oben, heller Rand rechts unten
    gy, gx = np.gradient(d); gl = np.hypot(gx, gy)+1e-6; lit = (gx*-.62+gy*-.78)/gl          # >0: Wand liegt links oben
    sh = np.clip(1-(-d)/(3.6+2.2*np.clip(lit, 0, 1)), 0, 1)
    floor *= (1-(.42*np.clip(lit, 0, 1)+.14)*sh)[..., None]
    # Wand: Rand der Erde, aussen hell
    rim = np.clip(1-d/2.4, 0, 1); soil = soil*(1+(.75*np.clip(-lit, 0, 1)-.25)*rim)[..., None]
    rgb = np.where((d > 0)[..., None], soil, floor)
    ln = np.exp(-(d/.75)**2); rgb = rgb*(1-.72*ln)[..., None]+np.array([44, 22, 10])*(.72*ln)[..., None]
    # Kieselsteine und Wurzeln, nur in der Erde
    for _ in range(26):
        px, py, r = rng.uniform(3, 43), rng.uniform(3, 43), rng.uniform(1, 2.5); i, j = int(py*z/8*u), int(px*z/8*u)
        if d[min(i, N-1), min(j, N-1)] < r+2.2: continue
        q = np.hypot((X-px)/1.25, Y-py)/r; col = np.array([(158, 146, 132), (140, 104, 70), (184, 170, 150)][rng.integers(3)], float)
        li = 1.05-.4*((X-px)+(Y-py))/(2*r); rgb = np.where((q < 1)[..., None], col*li[..., None], rgb); rgb = np.where(((q >= 1) & (q < 1.35))[..., None], rgb*.55, rgb)
    # Kruemel auf dem Boden
    for _ in range(9):
        px, py = rng.uniform(2, 44, 2); r = rng.uniform(.5, .95); i, j = int(py*z/8*u), int(px*z/8*u)
        if d[i, j] < -3.4: rgb = np.where((np.hypot(X-px, Y-py) < r)[..., None], rgb*.74, rgb)
    # Kante des Stuecks
    w = 1.0; rgb = np.where(((X < w) | (Y < w))[..., None], rgb*1.16+8, rgb); rgb = np.where(((X > CELL-w) | (Y > CELL-w))[..., None], rgb*.62, rgb)
    rgb = np.clip(rgb.reshape(n, u, n, u, 3).mean((1, 3)), 0, 255); o = R(rgb, np.ones((n, n)), n//2, n//2); o.soft = .85; return o

def tile16(z, mask):
    """dasselbe fuer 16 Farben: glatte Flaechen statt Rauschen"""
    n = int(CELL*z/8); g = C(CELL, CELL, CELL/2, CELL/2, z); c = CELL/2; r = 10.5
    g.poly([(-2,-2),(48,-2),(48,48),(-2,48)], hexc('aa5500'), None)
    rng = np.random.default_rng(mask)
    def way(rr, col):
        g.ell(c, c, rr, rr, col, None)
        for b, p in ((1, [(c-rr,-2),(c+rr,-2),(c+rr,c),(c-rr,c)]), (4, [(c-rr,c),(c+rr,c),(c+rr,48),(c-rr,48)]), (2, [(c,c-rr),(48,c-rr),(48,c+rr),(c,c+rr)]), (8, [(-2,c-rr),(c,c-rr),(c,c+rr),(-2,c+rr)])):
            if mask & b: g.poly(p, col, None)
    for sx, sy in ((5,5),(41,5),(5,41),(41,41)):
        g.ell(sx, sy, 2.4, 1.9, hexc('aaaaaa'), (0,0,0), .8)
    way(r+1.5, (0,0,0)); way(r, hexc('ffff55'))
    g.poly([(0,45.5),(45.5,45.5),(45.5,0)], None, (0,0,0), 1, False)
    g.w = g.h = n; g.sf2 = g.sf
    a = np.frombuffer(bytes(g.sf.get_data()), np.uint8).reshape(g.sf.get_height(), g.sf.get_width(), 4).astype(float)[:n*4, :n*4]
    a = a.reshape(n, 4, n, 4, 4).mean((1, 3)); o = R(a[..., 2::-1], np.ones((n, n)), n//2, n//2); return o

# ------------------------------------------------------- Die vier Sammler
MOLE, MOLEL, PINK, PINKD = hexc('333366'), hexc('666699'), hexc('ff9999'), hexc('cc6666')
HAM, HAMD, CREME = hexc('ff9933'), hexc('cc6633'), hexc('ffeec4')
RAB, RABD = hexc('d9d4cc'), hexc('a69c91')
BAD, BADD, BLK = hexc('999999'), hexc('666666'), hexc('2b2622')
SCARF = [hexc('3366cc'), hexc('cc3333'), hexc('339933'), hexc('9933cc')]
def scarf(g, cx, y, w, col):
    g.blob([(cx-w,y-4),(cx,y+1),(cx+w,y-4),(cx+w-1,y+2),(cx,y+8),(cx-w+1,y+2)], col, OUT, 1.2)
    g.poly([(cx+3,y+5),(cx+12,y+4),(cx+10,y+14)], col, OUT, 1.2)

def bust(z, a, up=False):
    """Brustbild, 72 x 70; Bezugspunkt unten Mitte. Augenmitte bei y = 36"""
    g = C(76, 72, 38, 70, z); cx = 38
    if a == 0:                                      # Maulwurf mit Grubenlampe
        g.blob([(cx,14),(cx+17,20),(cx+24,38),(cx+27,58),(cx+24,71),(cx-24,71),(cx-27,58),(cx-24,38),(cx-17,20)], MOLE)
        g.ell(cx, 64, 14, 9, MOLEL, None)
        g.ell(cx, 46, 13, 8.5, MOLEL, None)
        g.blob([(cx-17,24),(cx-14,11),(cx,5),(cx+14,11),(cx+17,24),(cx,20.5)], hexc('ffcc33'))
        g.blob([(cx-22,25.5),(cx-12,22),(cx,20.5),(cx+12,22),(cx+22,25.5),(cx+12,26.5),(cx,25),(cx-12,26.5)], hexc('e6a817'), OUT, 1.2)
        g.ell(cx, 14, 5, 5, hexc('999999'), OUT, 1.2); g.ell(cx, 14, 3.2, 3.2, hexc('ffffcc'), None)
        g.ell(cx, 43.6, 6.4, 4.8, PINK, OUT, 1.2); g.ell(cx-2, 42, 1.8, 1.1, (1,1,1), None)
        for s in (-1, 1): g.poly([(cx+s*12,46),(cx+s*20,44.5)], None, hexc('26263d'), .8, False); g.poly([(cx+s*12,48),(cx+s*20,49)], None, hexc('26263d'), .8, False)
    elif a == 1:                                    # Hamster mit dicken Backen
        for s in (-1, 1): g.ell(cx+s*18, 14, 8, 8, HAM); g.ell(cx+s*18, 15, 4.4, 4.6, PINK, None)
        g.blob([(cx,44),(cx+22,50),(cx+27,62),(cx+24,71),(cx-24,71),(cx-27,62),(cx-22,50)], HAM)
        g.ell(cx, 65, 15, 10, CREME, None)
        g.blob([(cx,9),(cx+18,14),(cx+26,29),(cx+31,42),(cx+25,54),(cx+10,57),(cx-10,57),(cx-25,54),(cx-31,42),(cx-26,29),(cx-18,14)], HAM)
        for s in (-1, 1): g.ell(cx+s*18, 45, 11.5, 9.5, CREME, None); g.ell(cx+s*22, 44, 4.6, 3.2, PINK, None)
        g.ell(cx, 48, 9, 7, CREME, None)
        g.blob([(cx-4,10),(cx+4,10),(cx+3,22),(cx,28),(cx-3,22)], HAMD, None)
        g.ell(cx, 42.6, 3.8, 2.9, hexc('663333'), None); g.ell(cx-1.2, 41.7, 1.1, .8, (1,1,1), None)
    elif a == 2:                                    # Kaninchen, ein Ohr geknickt
        g.blob([(cx-14,24),(cx-19,10),(cx-16,1.6),(cx-9,3),(cx-5,16),(cx-6,24)], RAB); g.blob([(cx-13,20),(cx-15.4,10),(cx-13.6,5),(cx-10,8),(cx-8.4,20)], PINK, None)
        g.blob([(cx+6,24),(cx+6,12),(cx+12,3),(cx+20,3),(cx+29,11),(cx+30,20),(cx+24,20),(cx+18,13),(cx+15,24)], RAB); g.blob([(cx+20,6),(cx+26,11),(cx+27.6,17.6),(cx+22,13)], PINK, None)
        g.blob([(cx,46),(cx+20,52),(cx+25,63),(cx+23,71),(cx-23,71),(cx-25,63),(cx-20,52)], RAB)
        g.ell(cx, 66, 13, 9, (1,1,1), None)
        g.blob([(cx,17),(cx+16,20),(cx+24,32),(cx+25,45),(cx+15,55),(cx,57),(cx-15,55),(cx-25,45),(cx-24,32),(cx-16,20)], RAB)
        for s in (-1, 1): g.ell(cx+s*6, 48.6, 7.4, 6, (1,1,1), None); g.ell(cx+s*18, 46.4, 4, 2.8, PINK, None)
        g.poly([(cx-3.4,41.8),(cx+3.4,41.8),(cx,45.6)], PINKD, OUT, .9)
    else:                                           # Dachs
        for s in (-1, 1): g.ell(cx+s*20, 17, 6.8, 6.8, BADD); g.ell(cx+s*20, 18, 3.6, 3.6, (1,1,1), None)
        g.blob([(cx,46),(cx+24,50),(cx+30,62),(cx+27,71),(cx-27,71),(cx-30,62),(cx-24,50)], BAD)
        g.ell(cx, 67, 14, 8, BLK, None)
        g.blob([(cx,10),(cx+16,14),(cx+26,29),(cx+25,44),(cx+13,55),(cx,58),(cx-13,55),(cx-25,44),(cx-26,29),(cx-16,14)], (1,1,1))
        for s in (-1, 1): g.blob([(cx+s*7,11.6),(cx+s*15,14.4),(cx+s*21,29),(cx+s*19,44),(cx+s*12,51),(cx+s*5.4,46),(cx+s*4,34),(cx+s*4.4,20)], BLK, None)
        g.ell(cx, 43.6, 5.4, 4, BLK, None); g.ell(cx-1.6, 42.3, 1.5, 1, (1,1,1), None)
    scarf(g, cx, 57, 18, SCARF[a])
    fur = (PINK, HAM, RAB, BADD)[a]
    for s in (-1, 1):
        x = (cx+s*30, 40) if up else (cx+s*22, 65)
        g.ell(x[0], x[1], 6.6, 6, fur, OUT, 1.3)
        for k in (-1, 0, 1): g.poly([(x[0]+k*2.6, x[1]-6 if up else x[1]+5.4), (x[0]+k*2.2, x[1]-2.6 if up else x[1]+2.2)], None, OUT, .8, False)
    return g

def figur(z, a, left, f):
    """Spielfigur im Gang, 30 x 34; Bezugspunkt zwischen den Fuessen.
    f = 0 steht, 1 und 2 laeuft"""
    g = C(34, 38, 17, 35, z); cx = 17
    if left: g.c.translate(34, 0); g.c.scale(-1, 1)
    body, foot = (MOLE, HAM, RAB, BAD)[a], (PINK, PINK, (1,1,1), BLK)[a]; q = {0: 0, 1: 1, 2: -1}[f]
    if a == 1 or a == 3: g.ell(5.6, 28, 3.2, 2.6, body, OUT, 1)
    if a == 2: g.ell(6, 28, 3.6, 3.4, (1,1,1), OUT, 1)
    g.ell(cx-4.5+q*2.2, 34-max(q, 0)*2.4, 4.4, 2.3, foot, OUT, 1); g.ell(cx+4.5+q*2.2, 34-max(-q, 0)*2.4, 4.4, 2.3, foot, OUT, 1)
    if a == 2:
        g.blob([(13,13),(10,5),(12,1.4),(15,3.4),(16,12)], RAB, OUT, 1); g.blob([(18,12),(18.4,4),(21,1.4),(23.4,4.4),(21,13)], RAB, OUT, 1)
    if a in (1, 3):
        for x in (9, 24): g.ell(x, 9.6, 3.2, 3.2, body if a == 1 else BADD, OUT, 1)
    g.blob([(cx,17),(cx+9,21),(cx+10,29),(cx+6,33.4),(cx-6,33.4),(cx-10,29),(cx-9,21)], body, OUT, 1.1)
    g.ell(cx+1.6, 28.6, 5, 4.4, (MOLEL, CREME, (1,1,1), BADD)[a], None)
    g.blob([(cx,6),(cx+9,8.6),(cx+12,15.4),(cx+8,22.4),(cx,24),(cx-8,22.4),(cx-11,15.4),(cx-8,8.6)], (1,1,1) if a == 3 else body, OUT, 1.1)
    if a == 1: g.ell(cx+7, 18.6, 5, 4, CREME, None); g.ell(cx-4, 19, 4, 3.6, CREME, None)
    if a == 3:
        g.blob([(cx-4,7.4),(cx,7.6),(cx+1,15),(cx-1,22),(cx-6,20),(cx-7.4,13)], BLK, None); g.blob([(cx+5,7.6),(cx+8.6,9.4),(cx+11,15),(cx+9,20.6),(cx+6,19),(cx+4.6,13)], BLK, None)
    if a == 0:
        g.blob([(cx-9,11),(cx-6,5),(cx,2.6),(cx+6,5),(cx+9.6,11),(cx,9.4)], hexc('ffcc33'), OUT, 1.1); g.ell(cx+3, 6.6, 2.3, 2.3, hexc('ffffcc'), OUT, .8)
    for x in (cx-2, cx+7.4): g.ell(x, 14.4, 2.5, 3, (1,1,1), hexc('330000'), .6); g.ell(x+.7, 14.8, 1.4, 1.9, hexc('330000'), None)
    n = (cx+3.4, 18.8); r = 2.9 if a == 0 else 1.7; g.ell(n[0], n[1], r, r*.8, PINK if a in (0, 2) else BLK, OUT, .7)
    g.blob([(cx-7.6,22),(cx,24.6),(cx+7.6,22),(cx+7,25),(cx,27.4),(cx-7,25)], SCARF[a], OUT, .8)
    if a == 0:
        for x in (cx-9.4, cx+10): g.ell(x, 27.4+(q if x < cx else -q), 3.4, 2.8, PINK, OUT, .9)
    return g

# ------------------------------------------------------------- Die Vorraete
def vorrat(z, k):
    """24 x 26, Bezugspunkt Mitte"""
    g = C(26, 28, 13, 14, z); leaf, leafd = hexc('4db34d'), hexc('1f6b2e')
    if k == 0:                                      # Moehre
        for a in (-26, 0, 26): g.ell(15.5+a*.13, 5.6, 2, 4.6, leaf, leafd, .8, a)
        g.blob([(11,10),(16,8.6),(20,11),(19,16),(12,25),(9.6,26),(9.6,22)], hexc('ff8026'), OUT, 1.1)
        for p in ([(11.6,14),(14.6,14.8)], [(15,18.6),(12.4,18)], [(17.6,12.8),(15.4,12)]): g.poly(p, None, hexc('cc4d00'), .9, False)
    elif k == 1:                                    # Radieschen
        for a in (-24, 6, 32): g.ell(13+a*.14, 6, 2.6, 5, leaf, leafd, .8, a)
        g.blob([(13,24),(12,27.4),(13.6,24)], None, hexc('ffffff'), 1.2, False); g.ell(13, 17, 7.4, 7, hexc('e6336b'), OUT, 1.1)
        g.blob([(8,21),(13,23.8),(18,21),(13,22)], (1,1,1), None); g.ell(10.4, 14, 1.8, 1.4, hexc('ffb3cc'), None)
    elif k == 2:                                    # Haselnuss
        g.blob([(13,3),(19,8),(21,15),(18,22),(13,25),(8,22),(5,15),(7,8)], hexc('bf7326'), OUT, 1.1)
        g.blob([(4,12),(6,5),(13,2),(20,5),(22,12),(18,10.6),(15.4,13),(13,10.6),(10.6,13),(8,10.6)], leaf, leafd, 1)
        g.ell(9.6, 17, 1.6, 3, hexc('e6b36b'), None, rot=14)
    elif k == 3:                                    # Eichel
        g.blob([(6.4,11),(19.6,11),(19,18),(13,26),(7,18)], hexc('d9a63d'), OUT, 1.1); g.ell(10, 16, 1.4, 3, hexc('ffe08a'), None)
        g.blob([(4.4,11),(6,6),(13,3.4),(20,6),(21.6,11),(13,13)], hexc('7a4a1f'), OUT, 1.1); g.poly([(13,4),(14,1)], None, OUT, 1.8, False)
        for x, y in ((9,8.4),(13,7),(17,8.4),(11,10.6),(15,10.6)): g.ell(x, y, .9, .7, hexc('b38050'), None)
    elif k == 4:                                    # Steinpilz
        g.blob([(9.6,13),(16.4,13),(18,22),(13,25.4),(8,22)], hexc('fff0cc'), OUT, 1.1)
        g.blob([(2.4,13.6),(5,6),(13,2.6),(21,6),(23.6,13.6),(13,15.6)], hexc('8c4a1f'), OUT, 1.1); g.ell(9, 7.6, 3, 1.8, hexc('c98a55'), None, rot=-24)
    elif k == 5:                                    # Heidelbeeren
        g.ell(18.4, 6.4, 4.6, 2.2, leaf, leafd, .9, -28); g.ell(9.6, 5.6, 4.6, 2.2, leaf, leafd, .9, 24)
        for x, y in ((8.4,13.6),(17.6,13.6),(13,20)): g.ell(x, y, 5.2, 5.2, hexc('3d57c2'), OUT, 1); g.ell(x-1.6, y-1.8, 1.5, 1.2, hexc('a8b8ff'), None); g.ell(x+1, y+.6, 1.3, 1.1, hexc('1f2b73'), None)
    elif k == 6:                                    # Erbsenschote
        g.blob([(3,8),(8,17),(16,22.6),(24,21),(18,25.4),(9,23),(3.4,16)], hexc('2e8c3d'), OUT, 1.1)
        for x, y in ((7.4,12.4),(11.8,16.8),(17.4,19.4)): g.ell(x, y, 3.5, 3.5, hexc('99e65c'), OUT, .9); g.ell(x-1, y-1.1, 1, .8, (1,1,1), None)
        g.blob([(3,8),(2.6,4),(5,2)], None, leafd, 1.5, False)
    else:                                           # die goldene Nuss, zaehlt 3
        for i in range(8): a = math.pi*i/4; g.poly([(13+10.6*math.cos(a), 14+10.6*math.sin(a)), (13+12.6*math.cos(a), 14+12.6*math.sin(a))], None, hexc('ffcc00'), 1.4, False)
        g.blob([(13,4),(18.6,8.6),(20.4,15),(17.6,21.4),(13,24),(8.4,21.4),(5.6,15),(7.4,8.6)], hexc('ffcc33'), OUT, 1.2)
        g.blob([(13,4.6),(11.4,14),(13,23.4)], None, hexc('b37700'), 1.1, False); g.ell(9.6, 12, 1.6, 3.4, hexc('ffff99'), None, rot=12)
        g.blob([(16.4,9),(15.6,14),(16.6,19)], None, hexc('b37700'), .9, False)
    return g

def wurm(z, k):
    """Regenwurm guckt aus der Erde, k = wie weit; Bezugspunkt: Loch"""
    g = C(30, 36, 13, 31, z); h = (7, 15, 23)[k]; col, dk = hexc('e68a8a'), hexc('a64d4d')
    g.ell(13, 31, 10, 3.6, hexc('331a0d'), None)
    y = 31-h
    pts = [(13,31),(12-k,31-h*.45),(15,y)]
    for w, c in ((9.4, OUT), (7, col)):
        g.c.new_path(); g.c.move_to(*pts[0]); g.c.curve_to(pts[1][0]-3, pts[1][1]+3, pts[1][0]+1, pts[1][1]-4, *pts[2]); g.c.set_source_rgb(*c); g.c.set_line_width(w); g.c.stroke()
    if k: g.poly([(8.6,31-h*.34),(15,31-h*.4)], None, dk, 1.1, False)
    if k > 1: g.poly([(8.6,31-h*.6),(15,31-h*.62)], None, dk, 1.1, False)
    g.ell(15.4, y, 5.4, 4.8, col, OUT, 1.1)
    for x in (13.6, 18.4): g.ell(x, y-1.6, 2, 2.4, (1,1,1), OUT, .6); g.ell(x+.4, y-1.2, 1, 1.3, OUT, None)
    g.blob([(14,y+2),(16.4,y+3),(18.6,y+1.8)], None, OUT, .9, False)
    g.blob([(5,31.6),(8,33.4),(13,34.4),(18,33.4),(21,31.6),(18,35),(8,35)], hexc('8c5426'), OUT, .9)
    return g

def pfeil(z, d, k):
    """Schild am Rand: d = 0 nach unten, 1 nach oben, 2 rechts, 3 links;
    k = 0 normal, 1 unter dem Zeiger, 2 gesperrt"""
    g = C(20, 20, 10, 10, z); g.c.translate(10, 10); g.c.rotate(math.radians((90, -90, 0, 180)[d]))
    if k == 2:
        g.ell(0, 0, 6.6, 6, hexc('999999'), OUT, 1.1); g.ell(-1.6, -2, 2.6, 1.8, hexc('cccccc'), None); return g
    col, hi = (hexc('e6b35c'), hexc('ffe0a3')) if not k else (hexc('ffdd33'), hexc('ffffcc'))
    g.poly([(-6.4,-3.4),(0,-3.4),(0,-7.4),(7.6,0),(0,7.4),(0,3.4),(-6.4,3.4)], col, OUT, 1.2)
    g.poly([(-5.4,-1.6),(1.6,-1.6),(1.6,-4.2)], None, hi, 1, False); return g

# ------------------------------------------- Augen und Maeuler, fuer alle vier
def eyes(z, kind):
    """Bezugspunkt: Mitte zwischen den Augen"""
    g = C(44, 20, 22, 10, z); d = 10; dark = hexc('330000')
    for sx in (-1, 1):
        x = 22+sx*d
        if kind in 'LMRD':
            g.ell(x, 10, 5.6, 6.8, (1,1,1), dark, 1.1)
            px = x+{'L':-2.1,'R':2.1}.get(kind, 0); py = 10+(2.2 if kind == 'D' else .4)
            g.ell(px, py, 3.4, 4.2, dark, None); g.ell(px-1.1, py-1.6, 1.3, 1.3, (1,1,1), None)
        elif kind == 'B':                           # zu
            g.blob([(x-5.5,10),(x-2.5,12.6),(x+2.5,12.6),(x+5.5,10)], None, dark, 2, False)
        elif kind == 'H':                           # lacht
            g.blob([(x-5.5,12.5),(x-2.8,8),(x+2.8,8),(x+5.5,12.5)], None, dark, 2.3, False)
        elif kind == 'S':                           # traurig
            g.ell(x, 11.5, 5, 5.8, (1,1,1), dark, 1.1); g.ell(x, 13.2, 3.2, 3.6, dark, None); g.ell(x-1, 12, 1.2, 1.2, (1,1,1), None)
            g.blob([(x+sx*6,5.6),(x,3.4),(x-sx*5,1.6)], None, dark, 1.8, False)
    return g

def mouth(z, who, kind):
    """Bezugspunkt: gleich unter der Nase"""
    g = C(24, 14, 12, 1, z); dark = hexc('330000')
    if kind == 'N': g.blob([(6,3),(9,5.4),(12,3.2),(15,5.4),(18,3)], None, dark, 1.5, False)
    elif kind == 'O':
        g.blob([(5,2.6),(12,4),(19,2.6),(17,9),(12,11.5),(7,9)], hexc('993333'), dark, 1)
        g.blob([(8,9.3),(12,7),(16,9.3),(12,11.4)], hexc('ff9999'), None)
    else: g.blob([(7,7.5),(10,4.6),(14,4.6),(17,7.5)], None, dark, 1.6, False)
    return g

GOLD = hexc('ffcc33')
def stern(z, r):
    g = C(16, 16, 8, 8, z); p = []
    for i in range(8): a = math.pi*i/4; q = r if not i & 1 else r*.3; p.append((8+q*math.sin(a), 8-q*math.cos(a)))
    g.poly(p, hexc('ffff99') if r < 7 else (1,1,1), GOLD, .7); return g
def falter(z, o):
    """Schmetterling, o = wie weit die Fluegel offen sind"""
    g = C(28, 24, 14, 12, z)
    for sx in (-1, 1):
        g.ell(14+sx*6.5*o, 8, 6*o, 6.4, hexc('6699ff'), hexc('333366'), .9, sx*-20); g.ell(14+sx*5*o, 16, 4.6*o, 4.8, hexc('99ccff'), hexc('333366'), .9)
        g.ell(14+sx*7*o, 7.5, 2*o, 2.4, (1,1,1), None)
        g.blob([(14,6),(14+sx*2,3),(14+sx*4,1.6)], None, hexc('333366'), .9, False)
    g.ell(14, 12, 1.5, 6.5, hexc('333366'), None); return g
def bluete(z, k):
    """Wiesenblumen, Bezugspunkt unten"""
    if k == 3:                                      # Pilz
        g = C(30, 30, 15, 28, z)
        g.blob([(11,16),(19,16),(20,26),(15,28),(10,26)], hexc('ffffcc'), OUT, 1.1)
        g.blob([(2,16),(5,7),(15,2),(25,7),(28,16),(15,19)], hexc('cc3333'), OUT, 1.2)
        for x, y, r in ((9,10,2),(16,6.5,2.3),(22,12,1.9),(14,14,1.6)): g.ell(x, y, r, r*.85, (1,1,1), None)
        return g
    if k == 4:                                      # Klee
        g = C(20, 20, 10, 18, z)
        for a in (0, 1, 2):
            w = math.radians(-90+120*a); g.ell(10+4.4*math.cos(w), 10+4*math.sin(w), 4.2, 3.8, hexc('339933'), hexc('006633'), .8)
            g.ell(10+4*math.cos(w), 10+3.6*math.sin(w), 1.8, 1.6, hexc('66cc66'), None)
        return g
    g = C(18, 22, 9, 20, z)
    g.blob([(9,8),(8.4,14),(9.4,20)], None, hexc('006633'), 1.5, False); g.ell(12, 16, 3.2, 1.5, hexc('339933'), hexc('006633'), .5, -25)
    col = ('ffffff', 'ffcc33', 'cc99ff')[k]
    for a in range(7): w = math.tau*a/7; g.ell(9+4.2*math.cos(w), 7.6+3.7*math.sin(w), 2.5, 2.3, hexc(col), hexc('336633'), .5)
    g.ell(9, 7.6, 2.2, 1.9, hexc('ffcc00' if k != 1 else '996600'), None); return g


def sprites(z, ega=False):
    S = {}
    for m in (3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15): S['TILE%d'%m] = (tile16 if ega else tile_pic)(z, m)
    for i in range(4):
        for d in range(2):
            for f in range(3): S['FIG%d%d%d'%(i, d, f)] = figur(z, i, d, f)
    for i in range(4): S['BUST%d'%i] = bust(z, i); S['BUSTUP%d'%i] = bust(z, i, True)
    for k in 'LMRDBHS': S['EYE_%s'%k] = eyes(z, k)
    for k in 'NOS': S['MOUTH_%s'%k] = mouth(z, 0, k)
    for k in range(8): S['ITEM%d'%k] = vorrat(z, k)
    for k in range(3): S['WORM%d'%k] = wurm(z, k)
    for d in range(4):
        for k in range(3): S['ARROW%d%d'%(d, k)] = pfeil(z, d, k)
    for i, r in enumerate((3, 5, 7.4)): S['STAR%d'%i] = stern(z, r)
    for i, o in enumerate((1, .62, .25)): S['FLY%d'%i] = falter(z, o)
    for k in range(5): S['DECO%d'%k] = bluete(z, k)
    return S

# ------------------------------------------------------- Farben der Palette
BAYER = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])
def tile(h, w): return np.tile(BAYER, (h//4+1, w//4+1))[:h, :w]
def to8(rgb, soft):
    """auf den Farbwuerfel 6 x 6 x 6; soft = Anteil der Rasterung"""
    h, w = rgb.shape[:2]; b = (tile(h, w)[..., None]+.5)/16
    q = np.clip(np.floor(rgb/51+.5+(b-.5)*soft), 0, 5).astype(int); n = 40+36*q[..., 0]+6*q[..., 1]+q[..., 2]
    return np.where(n == 255, 31, np.where(n == 40, 16, n))
_E = np.array(EGA, float); _PA = [(i, j) for i in range(16) for j in range(i, 16)]
_PM = np.array([(_E[i]+_E[j])/2 for i, j in _PA]); _PP = np.array([((_E[i]-_E[j])**2).sum() for i, j in _PA])
def to16(rgb):
    """16 Farben: bestes Paar, schachbrettartig gemischt"""
    rgb = np.where((np.abs(rgb-[255, 204, 153]).max(2) < 12)[..., None], [255, 255, 170], rgb)   # Haut heller
    rgb = np.where((np.abs(rgb-[51, 153, 51]).max(2) < 12)[..., None], [0, 85, 0], rgb)       # Blaetter dunkler
    rgb = np.where((np.abs(rgb-[102, 204, 102]).max(2) < 12)[..., None], [85, 255, 85], rgb)
    rgb = np.where((np.abs(rgb-[255, 204, 51]).max(2) < 12)[..., None], [255, 255, 85], rgb)      # Gold
    h, w = rgb.shape[:2]; v = rgb.reshape(-1, 3); wt = np.array([.9, 1.2, .7])
    d = (((v[:, None]-_PM[None])*wt)**2).sum(2)+_PP*.055; k = d.argmin(1).reshape(h, w)
    pa = np.array(_PA)[k]; c = (np.add.outer(np.arange(h), np.arange(w)) & 1)[..., None]
    return np.take_along_axis(pa, c, 2)[..., 0]

# ------------------------------------------------------------ Lauflaengen
def row_code(r):
    """eine Zeile: 1..63 = so viele Punkte frei, 64..127 = n-63 mal die
    folgende Farbe, 128..255 = n-127 einzelne Farben folgen, 0 = Ende"""
    r = [int(v) for v in r]; out, i, n = [], 0, len(r)
    while n and r[n-1] < 0: n -= 1
    def run(i):
        j = i
        while j < n and r[j] == r[i]: j += 1
        return j-i
    while i < n:
        k = run(i)
        if r[i] < 0: k = min(k, 63); out.append(k); i += k; continue
        if k >= 3: k = min(k, 64); out += [63+k, r[i]]; i += k; continue
        j = i
        while j < n and j-i < 128 and r[j] >= 0 and run(j) < 3: j += 1
        out += [127+j-i]+r[i:j]; i = j
    return out+[0]
def packed(pix):
    """-> Tabelle der Zeilenanfaenge (je 2 Byte, ab Chunkanfang), dann die
    Zeilen; gleiche Zeilen nur einmal"""
    h = pix.shape[0]; tab, dat, seen = [], [], {}
    for r in pix:
        c = tuple(row_code(r))
        if c not in seen: seen[c] = 2*h+len(dat); dat += c
        o = seen[c]; tab += [o & 255, o >> 8]
    return tab+dat

# -------------------------------------------------- Maserung und Gras, 128 x 64
def grain():
    """Holz: Stufen 0..15, setzt sich an allen Raendern nahtlos fort"""
    rng = np.random.default_rng(7); f = np.zeros((64, 128)); y, x = np.mgrid[0:64, 0:128]
    warp = 2.2*np.sin(math.tau*(x/128+.1))+1.3*np.sin(math.tau*(2*x/128+.6))+.9*np.sin(math.tau*(x/128+2*y/64))
    for k, a in ((3, 1.), (7, .8), (13, .6), (21, .45)): f += a*np.sin(math.tau*(k*(y+warp)/64)+rng.uniform(0, 6)+.8*np.sin(math.tau*x/128+k))
    for _ in range(230):                          # Poren
        px, py, l = rng.integers(128), rng.integers(64), rng.integers(4, 15)
        f[py, (px+np.arange(l)) % 128] -= rng.uniform(.4, 1.6)
    f = (f-f.mean())/f.std(); return np.clip(np.round(8.5+3.1*f), 0, 15).astype(int)
def grass():
    rng = np.random.default_rng(3); y, x = np.mgrid[0:64, 0:128]
    f = 6.2+1.1*np.sin(math.tau*(x/128+2*y/64))+1.0*np.sin(math.tau*(3*x/128-y/64+.3))+rng.normal(0, .45, (64, 128))
    for _ in range(330):                          # Halme: unten dunkel, oben hell
        px, py, l, s = rng.integers(128), rng.integers(64), rng.integers(4, 9), rng.uniform(-.45, .45); hi = rng.uniform(2, 6.5)
        for i in range(l): f[(py-i) % 64, int(px+s*i) % 128] = 4+hi*(i+1)/l+1.2; f[(py-i) % 64, int(px+s*i+1) % 128] -= .8
    return np.clip(np.round(f), 0, 15).astype(int)

HEAD = """/***********************************************************************
 *
 *  PROJEKT:   Wuehlgaenge 1.0 fuer FreeGEOS
 *  DATEI:     wgsprite.goh  -  alle Bilder
 *
 *  ERZEUGT von tools/make_sprites.py - nicht von Hand aendern.
 *
 *  Jeder Chunk beginnt mit der Lage seiner Zeilen (je ein Wort), dann
 *  folgen die Zeilen als Lauflaengen; Aufbau siehe DrawRuns in wgmal.goh.
 *  Der Name sagt, zu welchem Satz ein Bild gehoert:
 *  A = 256 und mehr Farben, B = 16 Farben; 0 .. 3 = Groesse (wie die
 *  Variable szi im Programm).
 *
 *  TexWood und TexGrass sind Maserung und Gras: 128 x 64 Punkte, je zwei
 *  Helligkeiten 0 .. 15 in einem Byte. Gefaerbt werden sie in wgbild.goh.
 *
 ***********************************************************************/

"""
def lut():
    pal = {16+i: (17*i,)*3 for i in range(16)}; pal.update({40+36*r+6*g+b: (51*r, 51*g, 51*b) for r in range(6) for g in range(6) for b in range(6)})
    pal.update({i: c for i, c in enumerate(EGA)}); return np.array([pal.get(i, (0, 0, 0)) for i in range(256)], np.uint8)
def sheet(sets, prev, keys, path, width=1100):
    L = lut(); im = np.full((4000, width, 3), (70, 140, 70), np.uint8); y = m = 0
    for tag, i in keys:
        x = 0; y += m+6; m = 0
        for n in sets[i]:
            p = prev[tag, i, n]; h, w = p.shape
            if x+w > width: x = 0; y += m+2; m = 0
            t = im[y:y+h, x:x+w]; t[:] = np.where(p[..., None] < 0, t, L[np.maximum(p, 0)]); x += w+3; m = max(m, h)
    Image.fromarray(im[:y+m+4]).save(path)

def main():
    root = Path(__file__).resolve().parent.parent
    sets = [sprites(z) for z in SCALES]; ega = [sprites(z, True) for z in SCALES[:2]]; names = list(sets[0])
    out = [HEAD, '/* Nummern der Bilder (Index in sprTab und sprSize) */\n']
    out += ['#define SP_%-10s %d\n'%(n, i) for i, n in enumerate(names)]
    out.append('#define SP_NUM        %d\n\n'%len(names))
    res = []; prev = {}; total = 0
    arr = lambda d: ',\n'.join('    '+','.join(map(str, d[i:i+20])) for i in range(0, len(d), 20))
    for tag, cnt in (('A', 4), ('B', 2)):
        for i in range(cnt):
            blk, size, body = 0, 0, []
            def flush():
                nonlocal blk, size, body
                if not body: return
                nm = 'Spr%s%d%d'%(tag, i, blk); res.append(nm)
                out.append('@start %s, data;\n\n'%nm+''.join(body)+'@end %s;\n\n'%nm); blk += 1; size = 0; body = []
            for n in names:
                c = (sets if tag == 'A' else ega)[i][n]; rgb, al = c.rgba()
                pix = np.where(al >= .5, to8(rgb, c.soft) if tag == 'A' else to16(rgb), -1); prev[tag, i, n] = pix; d = packed(pix); total += len(d)
                if size+len(d) > 8000: flush()      # GEOS mag kleine Bloecke: leichter auszulagern
                body.append('@chunk byte %s%d_%s[] = {\n%s\n};\n\n'%(tag, i, n, arr(d))); size += len(d)
            flush()
    for nm, f in (('TexWood', grain), ('TexGrass', grass)):
        v = f().reshape(-1); res.append('Spr'+nm)
        out.append('@start Spr%s, data;\n\n@chunk byte %s[] = {\n%s\n};\n\n@end Spr%s;\n\n'%(nm, nm, arr([int(a)<<4 | int(b) for a, b in zip(v[::2], v[1::2])]), nm)); total += 4096
    out.append('/* Verweise auf die Bilder: [0] = 16 Farben, [1] = mehr; [szi] */\nstatic const optr sprTab[2][4][SP_NUM] = {\n')
    for tag in 'BA':
        out.append('  {\n')
        for i in range(4): j = min(i, 1) if tag == 'B' else i; out.append('   {\n'+',\n'.join('    '+', '.join('@%s%d_%s'%(tag, j, n) for n in names[k:k+5]) for k in range(0, len(names), 5))+'\n   },\n')
        out.append('  },\n')
    out.append('};\n\n/* Breite, Hoehe und Bezugspunkt, damit zum Rechnen kein Bild geladen\n * werden muss */\nstatic const byte sprSize[4][SP_NUM][4] = {\n')
    for i in range(4): out.append('  {\n'+',\n'.join('    '+', '.join('{%d,%d,%d,%d}'%(sets[i][n].w, sets[i][n].h, sets[i][n].ax, sets[i][n].ay) for n in names[k:k+5]) for k in range(0, len(names), 5))+'\n  },\n')
    out.append('};\n')
    (root/'Wuehl/wgsprite.goh').write_text(''.join(out), newline='\n')
    gp = root/'Wuehl/wuehl.gp'
    if gp.exists():
        a, rest = gp.read_text().split('# >>> Bilder\n'); _, e = rest.split('# <<< Bilder\n')
        gp.write_text(a+'# >>> Bilder\n'+''.join('resource %-12s lmem read-only shared\n'%r for r in res)+'# <<< Bilder\n'+e, newline='\n')
    print(len(names), 'Bilder,', len(res), 'Bloecke,', total, 'Bytes')
    sheet(sets, prev, (('A', 2), ('B', 0)), root/'bilder/figuren.png')
if __name__ == '__main__': main()
