"""Lettering geometry for the top flange (shapely, mm), used by build_plate.py (the real cut-out)
and render_lettering_proposals.py (2D proposals). Needs FreeCAD's Python (matplotlib, shapely).

Rules for every opening (JLCCNC: holes >= 1 mm, hole to hole >= 1 mm):
- opened(): removes every part narrower than ~1 mm (shrink/grow by R_OPEN), rounds sharp tips;
- keep_gap(): trims the smaller of two pieces closer than MIN_WEB (seen: neighbouring letters
  0.83 mm apart).
Chosen style (Kiu, 2026-11-21): Bahnschrift stencil letters, the "I" a square-cut trident with
pointed prongs (shape="square", tip="point", neck=0.58), counters held by 2 mm bridges.
"""
from matplotlib.font_manager import FontProperties
from matplotlib.ft2font import FT2Font, LoadFlags
from matplotlib.textpath import TextPath
from shapely.affinity import scale as sh_scale, translate as sh_translate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

MIN_WEB, R_OPEN = 1.2, 0.45
BAHNSCHRIFT = r"C:\Windows\Fonts\bahnschrift.ttf"
TRIDENT_F3 = dict(width=0.72, neck=0.58, shape="square", tip="point", stroke_f=1.05)


def polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [p for x in getattr(g, "geoms", []) for p in polys(x)]


def opened(g):
    """Remove every part narrower than ~1 mm; round sharp tips."""
    return [p for p in polys(g.buffer(-R_OPEN, quad_segs=4).buffer(R_OPEN, quad_segs=4)) if p.area >= 1.5]


def keep_gap(pieces):
    """Trim the smaller of two pieces closer than MIN_WEB."""
    kept = []
    for p in sorted(pieces, key=lambda p: -p.area):
        near = [k for k in kept if p.distance(k) < MIN_WEB + 0.05]
        kept += opened(p.difference(unary_union([k.buffer(MIN_WEB + 0.05, quad_segs=4) for k in near]))) if near else [p]
    return kept


def glyph(ch, font, size=100.0):
    tp = TextPath((0, 0), ch, size=size, prop=FontProperties(fname=font))
    # nonzero winding: outer contours (one direction) are united, holes (other direction)
    # subtracted; some fonts (Bahnschrift) have overlapping outer contours
    rings = [r for r in tp.to_polygons(closed_only=True) if len(r) >= 3]
    if not rings:
        return None
    def signed(r):
        return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))) / 2
    outer_sign = 1 if signed(max(rings, key=lambda r: abs(signed(r)))) > 0 else -1
    outer = unary_union([Polygon(r).buffer(0) for r in rings if signed(r) * outer_sign > 0])
    holes = [Polygon(r).buffer(0) for r in rings if signed(r) * outer_sign < 0]
    return outer.difference(unary_union(holes)) if holes else outer


def advance(ch, font, size=100.0):
    ft = FT2Font(font)
    ft.set_size(size, 72)
    return ft.load_char(ord(ch), flags=LoadFlags.NO_HINTING).linearHoriAdvance / 65536.0


def trident(cap, stroke, width=0.95, neck=None, head=0.8, head_h=None, gap=0.04,
            shape="round", tip="arrow"):
    """Trident glyph, origin at the bottom left of its ink, height = cap height.

    width: overall width / cap (grows if the prongs and heads don't fit); neck: height of the
    bowl's bottom above the baseline / cap (None = short neck, as first drawn); head: how far a
    spear tip sticks out beside its prong / stroke; head_h: spear tip height / cap; gap: least
    room between neighbouring tips / cap.
    shape: "round" (U bowl) or "square" (straight crossbar, square corners).
    tip: "arrow" (triangle wider than the prong), "point" (prong cut to a 90 degree point, no
    overhang), "flat" (prongs end square).
    """
    s = stroke
    if tip != "arrow":
        head = 0.0
    w = max(width * cap, 3 * s + 2 * (2 * head * s + gap * cap))
    cx = w / 2
    if shape == "square":
        y0 = (neck if neck is not None else 0.30) * cap          # crossbar bottom
        bowl = box(0, y0, w, y0 + s)
        y_prong = y0
        shaft_top = y0 + 0.01
    else:
        r = w / 2
        yb = max(0.45 * cap, r + 0.06 * cap) if neck is None else neck * cap + r   # U bowl centre
        bowl = Point(cx, yb).buffer(r, quad_segs=24).difference(Point(cx, yb).buffer(r - s, quad_segs=24))
        bowl = bowl.intersection(box(-1, yb - r - 1, w + 1, yb))
        y_prong = yb - 0.01
        shaft_top = yb - r + s / 2
    if tip == "point":
        top = base = cap - s / 2                                 # 90 degree point on top
    elif head_h is None:
        top = max(0.76 * cap, y_prong + 0.12 * cap)
        base = top - 0.02 * cap
    else:
        top = base = cap - head_h * cap
    if tip == "flat":
        top = cap
    parts = [bowl,
             box(cx - s / 2, 0, cx + s / 2, shaft_top),               # shaft (neck)
             box(0, y_prong, s, top), box(w - s, y_prong, w, top),     # outer prongs
             box(cx - s / 2, shaft_top - 0.01, cx + s / 2, top)]       # middle prong
    if tip != "flat":
        hw = max(0.0, min(head * s, (w / 2 - 1.5 * s) / 2 - gap * cap / 2))
        for px in (s / 2, cx, w - s / 2):
            parts.append(Polygon([(px - hw - s / 2, base), (px + hw + s / 2, base), (px, cap)]))
    return unary_union(parts), w


def word(text, font, cap_h, trident_index=None, size=100.0, tkw=None, centre=(0.0, 0.0)):
    """Letters (shapely, mm) of `text`, cap height cap_h, centred on `centre`. The character at
    trident_index is replaced by trident(**tkw) (tkw may hold stroke_f: its stroke / the font's)."""
    cap_u = glyph("T", font, size).bounds[3]
    i_g = glyph("I", font, size)
    stroke_u = i_g.bounds[2] - i_g.bounds[0]
    sb = (advance("I", font, size) - stroke_u) / 2
    x, shapes = 0.0, []
    for i, ch in enumerate(text):
        if i == trident_index:
            kw = dict(tkw or {})
            t, w = trident(cap_u, stroke_u * kw.pop("stroke_f", 1.05), **kw)
            shapes.append(sh_translate(t, x + sb, 0))
            x += w + 2 * sb
        else:
            g = glyph(ch, font, size)
            if g is not None:
                shapes.append(sh_translate(g, x, 0))
            x += advance(ch, font, size)
    allg = unary_union(shapes)
    k = cap_h / cap_u
    allg = sh_scale(allg, k, k, origin=(0, 0))
    b = allg.bounds
    return sh_translate(allg, centre[0] - (b[0] + b[2]) / 2, centre[1] - (b[1] + b[3]) / 2)


def stripes(letters, strip=2.0, web=1.5):
    b = letters.bounds
    pieces, y = [], b[1] + web / 2
    while y < b[3]:
        band = box(b[0] - 1, y, b[2] + 1, y + strip)
        for p in polys(letters.intersection(band)):
            pieces += opened(p)
        y += strip + web
    return keep_gap(pieces)


def stencil(letters, bridge=2.0, at="centre"):
    """Whole letters as openings; counters (inside of R, D, ...) held by vertical bridges,
    in the middle of the counter or (at="stem") right next to the letter's stem."""
    pieces = []
    for p in polys(letters):
        for hole in p.interiors:
            hb = Polygon(hole).bounds
            cx = (hb[0] + hb[2]) / 2 if at == "centre" else hb[0] + bridge / 2 + 0.8
            p = p.difference(box(cx - bridge / 2, hb[1] - 8, cx + bridge / 2, hb[3] + 8))
        for q in polys(p):
            pieces += opened(q)
    return keep_gap(pieces)


def metrics(pieces):
    """Narrowest metal between text openings and the narrowest opening (~ 2 x inscribed radius)."""
    web = min((a.distance(b) for i, a in enumerate(pieces) for b in pieces[i + 1:]
               if a.distance(b) < 5), default=99.0)
    narrow = 99.0
    for p in pieces:
        lo, hi = 0.0, 10.0
        for _ in range(14):
            mid = (lo + hi) / 2
            if p.buffer(-mid).is_empty:
                hi = mid
            else:
                lo = mid
        narrow = min(narrow, 2 * lo)
    return web, narrow
