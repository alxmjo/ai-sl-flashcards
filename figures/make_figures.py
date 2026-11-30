#!/usr/bin/env python3
"""Generates the SVG figures in this folder. Run: python3 figures/make_figures.py
Lines and text use currentColor so figures follow Anki's day/night text colour.
Accent elements carry class "acc" (stroke) or "acct" (text); the card CSS lightens them in night mode."""
import html, math, os, re

ACC = "#1a5fb4"
HERE = os.path.dirname(os.path.abspath(__file__))


def P(x, y): return (float(x), float(y))
def add(p, q, k=1): return (p[0] + k * q[0], p[1] + k * q[1])
def unit(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy); return (dx / L, dy / L)
def f(v): return f"{v:.1f}".rstrip("0").rstrip(".")


def line(p, q, acc=False, dash=False, w=1.6):
    s = f'<line x1="{f(p[0])}" y1="{f(p[1])}" x2="{f(q[0])}" y2="{f(q[1])}" stroke="{ACC if acc else "currentColor"}" stroke-width="{w}"'
    if dash: s += ' stroke-dasharray="5 4"'
    if acc: s += ' class="acc"'
    return s + "/>"


def poly(pts, acc=False, closed=True, dash=False):
    d = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
    tag = "polygon" if closed else "polyline"
    s = f'<{tag} points="{d}" fill="none" stroke="{ACC if acc else "currentColor"}" stroke-width="1.6" stroke-linejoin="round"'
    if dash: s += ' stroke-dasharray="5 4"'
    if acc: s += ' class="acc"'
    return s + "/>"


def text(x, y, s, anchor="middle", italic=False, acc=False, size=14):
    st = ' font-style="italic"' if italic else ""
    cl = ' class="acct"' if acc else ""
    return f'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-size="{size}"{st} fill="{ACC if acc else "currentColor"}"{cl}>{s}</text>'


def right_angle(v, a, b, s=9):
    u1, u2 = unit(v, a), unit(v, b)
    p1 = add(v, u1, s); p2 = add(p1, u2, s); p3 = add(v, u2, s)
    return poly([p1, p2, p3], closed=False)


def arc(c, r, a1, a2, acc=False, w=1.4):
    """Arc counterclockwise (maths convention, y up) from angle a1 to a2 in degrees."""
    span = (a2 - a1) % 360
    x1, y1 = c[0] + r * math.cos(math.radians(a1)), c[1] - r * math.sin(math.radians(a1))
    x2, y2 = c[0] + r * math.cos(math.radians(a2)), c[1] - r * math.sin(math.radians(a2))
    large = 1 if span > 180 else 0
    s = f'<path d="M {f(x1)} {f(y1)} A {r} {r} 0 {large} 0 {f(x2)} {f(y2)}" fill="none" stroke="{ACC if acc else "currentColor"}" stroke-width="{w}"'
    if acc: s += ' class="acc"'
    return s + "/>"


def arc_tick(c, r, a, L=9):
    """A short radial tick crossing an angle arc at angle a, to mark equal angles."""
    u = (math.cos(math.radians(a)), -math.sin(math.radians(a)))
    return line(add(c, u, r - L / 2), add(c, u, r + L / 2), w=1.4)


def angle_label(c, r, a1, a2, s, **kw):
    """Label placed on the bisector of the angle from a1 to a2 (counterclockwise), at distance r from c."""
    m = math.radians(a1 + ((a2 - a1) % 360) / 2)
    return text(c[0] + r * math.cos(m), c[1] - r * math.sin(m) + 5, s, **kw)


def ang(p, q):
    """Direction of p->q in degrees, maths convention (y up)."""
    return math.degrees(math.atan2(-(q[1] - p[1]), q[0] - p[0]))


def ticks(p, q, n=1, L=7, gap=4):
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); u = unit(p, q); nrm = (-u[1], u[0]); out = []
    for i in range(n):
        c = add(m, u, (i - (n - 1) / 2) * gap)
        out.append(line(add(c, nrm, -L / 2), add(c, nrm, L / 2), w=1.4))
    return "".join(out)


def dot(p, r=2.5): return f'<circle cx="{f(p[0])}" cy="{f(p[1])}" r="{r}" fill="currentColor"/>'


def north(p, length=60):
    top = (p[0], p[1] - length)
    return (line(p, top, dash=True) + poly([(top[0], top[1] - 7), (top[0] - 4, top[1] + 1), (top[0] + 4, top[1] + 1)])
            + text(top[0], top[1] - 11, "N"))


def circle(c, r):
    return f'<circle cx="{f(c[0])}" cy="{f(c[1])}" r="{r}" fill="none" stroke="currentColor" stroke-width="1.6"/>'


def pt(c, r, a):
    """Point at angle a (degrees, anticlockwise from the positive x-axis) on the circle centre c, radius r."""
    return (c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a)))


def axes(c, r, extra=22):
    return (line((c[0] - r - extra, c[1]), (c[0] + r + extra, c[1]), w=1.2) + line((c[0], c[1] + r + extra), (c[0], c[1] - r - extra), w=1.2)
            + text(c[0] + r + extra + 4, c[1] + 5, "x", anchor="start", italic=True, size=13)
            + text(c[0] + 6, c[1] - r - extra + 4, "y", anchor="start", italic=True, size=13))


def unit_circle(c, r):
    return axes(c, r) + circle(c, r)


# Labels are sized with a generous width estimate so that wider phone fonts are not clipped.
# svg() grows the viewBox to contain every label plus a small margin; nothing else moves.
_TEXT_RE = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)" text-anchor="(\w+)" font-size="([\d.]+)"[^>]*>(.*?)</text>', re.S)
TEXT_PAD = 4


def text_em(s):
    """Generous width of s in ems: capitals and m/w are wide, i/l/1/punctuation narrow, the rest average."""
    return sum(0.82 if (ch.isupper() or ch in "mwMW") else 0.36 if ch in "il1.,:;'|()[] " else 0.64 for ch in s)


def text_bounds(body):
    """Estimated (x0, y0, x1, y1) of all labels in body, or None."""
    box = None
    for m in _TEXT_RE.finditer(body):
        x, y, anchor, size = float(m.group(1)), float(m.group(2)), m.group(3), float(m.group(4))
        s = html.unescape(re.sub(r"<[^>]+>", "", m.group(5)))
        wid = text_em(s) * size
        x0 = {"start": x, "middle": x - wid / 2, "end": x - wid}[anchor]
        b = (x0, y - 0.95 * size, x0 + wid, y + 0.25 * size)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box


def svg(w, h, body, top=0):
    # top: extra room above y = 0. The viewBox also grows to fit every label (see text_bounds).
    x0, y0, x1, y1 = 0, -top, w, h
    tb = text_bounds(body)
    if tb:
        x0, y0 = min(x0, tb[0] - TEXT_PAD), min(y0, tb[1] - TEXT_PAD)
        x1, y1 = max(x1, tb[2] + TEXT_PAD), max(y1, tb[3] + TEXT_PAD)
    x0, y0, x1, y1 = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" width="{x1 - x0}" height="{y1 - y0}" '
            f'font-family="sans-serif">{body}</svg>')



FIGS = {}

# ---------- helpers carried over from the AA HL deck ----------
def side_label(p, q, s, out=12):
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); u = unit(p, q); n = (u[1], -u[0])
    return text(m[0] + n[0] * out, m[1] + n[1] * out + 5, s, italic=True, acc=True)


def given_triangle(dx, sides, angles, q_side=None, q_angle=None, caption=""):
    V = [P(15 + dx, 108), P(135 + dx, 108), P(92 + dx, 22)]
    out = ""
    for i in range(3):
        a, b = V[i], V[(i + 1) % 3]
        out += line(a, b, acc=i in sides, w=3.2 if i in sides else 1.6)
    for i in angles + ([q_angle] if q_angle is not None else []):
        v, p1, p2 = V[i], V[(i + 1) % 3], V[(i + 2) % 3]
        a1, a2 = ang(v, p1), ang(v, p2)
        if (a2 - a1) % 360 > 180: a1, a2 = a2, a1
        out += arc(v, 20, a1, a2, acc=i in angles, w=2.2 if i in angles else 1.4)
        if i == q_angle: out += angle_label(v, 34, a1, a2, "?", size=13)
    if q_side is not None:
        a, b = V[q_side], V[(q_side + 1) % 3]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); u = unit(a, b); n = (u[1], -u[0])
        out += text(m[0] - n[0] * 13, m[1] - n[1] * 13 + 5, "?", size=13)
    return out + text(75 + dx, 132, caption, size=11)
def mk(ox, oy, s):
    """Maths coordinates -> SVG coordinates, origin (ox, oy), s pixels per unit."""
    return lambda x, y: (ox + s * x, oy - s * y)


def curve(M, fn, x0, x1, n=60, acc=True, w=2.0):
    pts = [M(x0 + (x1 - x0) * i / n, fn(x0 + (x1 - x0) * i / n)) for i in range(n + 1)]
    return poly(pts, acc=acc, closed=False).replace('stroke-width="1.6"', f'stroke-width="{w}"')


def xaxis(M, x0, x1, label=True):
    a, b = M(x0, 0), M(x1, 0)
    return line(a, b, w=1.2) + (text(b[0] + 4, b[1] + 5, "x", anchor="start", italic=True, size=13) if label else "")


def tick_label(M, x, s, below=True, acc=False, size=13):
    q = M(x, 0)
    return line((q[0], q[1] - 4), (q[0], q[1] + 4), w=1.2) + text(q[0], q[1] + (18 if below else -9), s, italic=True, acc=acc, size=size)


# ---------- helpers for the SL deck ----------
SHADE = 'fill="currentColor" fill-opacity="0.15" stroke="none"'


def mk2(ox, oy, sx, sy):
    """Maths coordinates -> SVG coordinates with separate x and y scales."""
    return lambda x, y: (ox + sx * x, oy - sy * y)


def yaxis(M, y0, y1, label=True):
    a, b = M(0, y0), M(0, y1)
    return line(a, b, w=1.2) + (text(b[0] + 6, b[1] + 4, "y", anchor="start", italic=True, size=13) if label else "")


def head(p, q, acc=False, s=7):
    """Arrowhead at q for a line from p to q."""
    u = unit(p, q); n = (-u[1], u[0])
    b = add(q, u, -s)
    pts = [q, add(b, n, s * 0.45), add(b, n, -s * 0.45)]
    d = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
    fill = ACC if acc else "currentColor"
    return f'<polygon points="{d}" fill="{fill}" stroke="none"' + (' class="acct"' if acc else "") + "/>"


def arrow(p, q, acc=False, both=False, w=1.4):
    return line(p, q, acc=acc, w=w) + head(p, q, acc) + (head(q, p, acc) if both else "")


def shade_under(M, fn, x0, x1, n=50):
    pts = [M(x0, 0)] + [M(x0 + (x1 - x0) * i / n, fn(x0 + (x1 - x0) * i / n)) for i in range(n + 1)] + [M(x1, 0)]
    return f'<polygon points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" {SHADE}/>'


def cross(p, s=5, acc=False):
    return line((p[0] - s, p[1] - s), (p[0] + s, p[1] + s), acc=acc, w=1.8) + line((p[0] - s, p[1] + s), (p[0] + s, p[1] - s), acc=acc, w=1.8)


def ellipse(c, rx, ry, acc=False, dash=False, half=None):
    """Full ellipse, or the front (half="front") or back (half="back") half."""
    stroke = f'stroke="{ACC if acc else "currentColor"}" stroke-width="1.6" fill="none"' + (' class="acc"' if acc else "") + (' stroke-dasharray="5 4"' if dash else "")
    if half is None:
        return f'<ellipse cx="{f(c[0])}" cy="{f(c[1])}" rx="{rx}" ry="{ry}" {stroke}/>'
    sweep = 0 if half == "front" else 1
    return f'<path d="M {f(c[0] - rx)} {f(c[1])} A {rx} {ry} 0 0 {sweep} {f(c[0] + rx)} {f(c[1])}" {stroke}/>'


def clip(poly_pts, a, b, c):
    """Keep the part of a polygon where a*x + b*y <= c (Sutherland-Hodgman, one half-plane)."""
    out = []
    for i in range(len(poly_pts)):
        p, q = poly_pts[i], poly_pts[(i + 1) % len(poly_pts)]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0: out.append(p)
        if fp * fq < 0:
            t = fp / (fp - fq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def voronoi_cells(sites, box):
    cells = []
    for i, s in enumerate(sites):
        cell = box
        for j, o in enumerate(sites):
            if i == j: continue
            # points closer to s than to o: (o - s).x <= (|o|^2 - |s|^2) / 2
            a, b = o[0] - s[0], o[1] - s[1]
            cell = clip(cell, a, b, (o[0] ** 2 + o[1] ** 2 - s[0] ** 2 - s[1] ** 2) / 2)
        cells.append(cell)
    return cells


def circumcentre(A, B, C):
    d = 2 * (A[0] * (B[1] - C[1]) + B[0] * (C[1] - A[1]) + C[0] * (A[1] - B[1]))
    ux = ((A[0] ** 2 + A[1] ** 2) * (B[1] - C[1]) + (B[0] ** 2 + B[1] ** 2) * (C[1] - A[1]) + (C[0] ** 2 + C[1] ** 2) * (A[1] - B[1])) / d
    uy = ((A[0] ** 2 + A[1] ** 2) * (C[0] - B[0]) + (B[0] ** 2 + B[1] ** 2) * (A[0] - C[0]) + (C[0] ** 2 + C[1] ** 2) * (B[0] - A[0])) / d
    return (ux, uy)


# ---------- Topic 2: Functions ----------
# 2.5-01: exponential model approaching its horizontal asymptote y = c
M = mk2(30, 130, 42, 24)
FIGS["2.5-01"] = svg(270, 150, xaxis(M, -0.3, 5.3) + yaxis(M, -0.4, 4.9)
    + line(M(-0.3, 1), M(5.3, 1), acc=True, dash=True) + text(M(4.7, 1)[0], M(4.7, 1)[1] + 17, "y = c", anchor="end", italic=True, acc=True, size=13)
    + curve(M, lambda x: 3 * 0.55 ** x + 1, 0, 5.2, acc=False) + dot(M(0, 4), 3) + text(M(0, 4)[0] + 8, M(0, 4)[1] - 2, "(0, k + c)", anchor="start", italic=True, size=12))

# Sinusoid used by 2.5-03 to 2.5-06: d = 2.2, a = 1.2, two periods drawn
SIN = lambda x: 1.2 * math.sin(x) + 2.2
pi = math.pi
M = mk2(45, 135, 18, 32)
XE = 14.2  # right end of the horizontal guide lines
def sin_base(axis_acc=False, axis_label=True, maxmin=False):
    out = xaxis(M, -0.3, XE + 0.3) + yaxis(M, -0.3, 3.9) + curve(M, SIN, 0, 4 * pi, n=120, acc=False)
    out += line(M(0, 2.2), M(XE, 2.2), acc=axis_acc, dash=True, w=1.2)
    if axis_label:
        out += text(M(XE, 2.2)[0] + 5, M(XE, 2.2)[1] + 5, "y = d", anchor="start", italic=True, acc=axis_acc, size=13)
    if maxmin:
        for v, s in ((3.4, "max"), (1.0, "min")):
            out += line(M(0, v), M(XE, v), dash=True, w=1.0) + text(M(0, v)[0] - 6, M(0, v)[1] + 4, s, anchor="end", size=12)
    return out
# 2.5-03: amplitude, from the principal axis to a maximum
FIGS["2.5-03"] = svg(375, 155, sin_base() + line(M(5 * pi / 2, 3.4), M(XE, 3.4), dash=True, w=1.0)
    + arrow(M(13.6, 2.2), M(13.6, 3.4), acc=True, both=True)
    + text(M(13.6, 2.8)[0] + 7, M(13.6, 2.8)[1] + 5, "|a|", anchor="start", italic=True, acc=True))
# 2.5-04: period, from one maximum to the next
FIGS["2.5-04"] = svg(375, 160, sin_base() + line(M(pi / 2, 3.4), M(pi / 2, 3.75), dash=True, w=1.0) + line(M(5 * pi / 2, 3.4), M(5 * pi / 2, 3.75), dash=True, w=1.0)
    + arrow(M(pi / 2, 3.75), M(5 * pi / 2, 3.75), acc=True, both=True)
    + text(M(3 * pi / 2, 3.75)[0], M(3 * pi / 2, 3.75)[1] - 7, "period = 360° ÷ b", acc=True, size=12), top=8)
# 2.5-05: principal axis, midway between the maximum and minimum
FIGS["2.5-05"] = svg(375, 155, sin_base(axis_acc=True, maxmin=True))
# 2.5-06: max - min is twice the amplitude
FIGS["2.5-06"] = svg(375, 155, sin_base(axis_label=False, maxmin=True)
    + arrow(M(13.6, 1.0), M(13.6, 3.4), acc=True, both=True)
    + text(M(13.6, 2.75)[0] + 7, M(13.6, 2.75)[1] + 5, "2a", anchor="start", italic=True, acc=True))

# Quadratic used by 2.5-08 and 2.5-09: h(t) = -5t^2 + 20t + 2
H = lambda t: -5 * t * t + 20 * t + 2
M = mk2(35, 140, 46, 5)
FIGS["2.5-08"] = svg(262, 160, xaxis(M, -0.3, 4.5) + yaxis(M, -1, 25) + curve(M, H, 0, 4.1, acc=False)
    + line(M(2, -1), M(2, 25), acc=True, dash=True) + text(M(2, 25)[0] + 6, M(2, 25)[1] + 10, "x = −b ÷ 2a", anchor="start", italic=True, acc=True, size=12))
FIGS["2.5-09"] = svg(262, 165, xaxis(M, -0.3, 4.5) + yaxis(M, -1, 26) + curve(M, H, 0, 4.1, acc=False)
    + line(M(0, 22), M(2, 22), dash=True, w=1.0) + line(M(2, 0), M(2, 22), dash=True, w=1.0) + dot(M(2, 22), 3.5)
    + text(M(2, 22)[0] + 8, M(2, 22)[1] - 6, "vertex", anchor="start", acc=True, size=12)
    + text(M(2, 0)[0], M(2, 0)[1] + 17, "time", acc=True, size=12)
    + text(M(0, 22)[0] - 5, M(0, 22)[1] + 4, "max", anchor="end", acc=True, size=12))
# 2.5-10: y = a/x, with the y-axis as a vertical asymptote
M = mk2(130, 85, 22, 22)
FIGS["2.5-10"] = svg(260, 170, xaxis(M, -5, 5) + line(M(0, -3.6), M(0, 3.6), acc=True, w=2.2)
    + text(M(0, 3.6)[0] - 6, M(0, 3.6)[1] + 10, "x = 0", anchor="end", italic=True, acc=True, size=13)
    + curve(M, lambda x: 1.5 / x, 0.42, 4.8, acc=False) + curve(M, lambda x: 1.5 / x, -4.8, -0.42, acc=False))

# ---------- Topic 3: Geometry and trigonometry ----------
# 3.1-03: angle between a line and a plane (as in the AA HL deck)
A, Pp, N = P(70, 118), P(170, 28), P(170, 106)
FIGS["3.1-03"] = svg(240, 145, poly([P(15, 132), P(170, 132), P(225, 82), P(70, 82)])
    + line(Pp, N, dash=True) + right_angle(N, A, Pp, 8) + line(A, N, acc=True, dash=True) + line(A, Pp, acc=True)
    + arc(A, 34, ang(A, N), ang(A, Pp), acc=True) + angle_label(A, 47, ang(A, N), ang(A, Pp), "θ", italic=True, acc=True)
    + dot(A) + dot(N) + text(Pp[0] + 6, Pp[1] + 4, "P", anchor="start") + text(N[0] + 7, N[1] + 12, "N", anchor="start")
    + text(132, 128, "projection", anchor="middle", size=11, acc=True))
# 3.1-04: cone on a cylinder; the joined face is not part of the surface
cx, top, bot, rx, ry = 95, 70, 140, 50, 12
FIGS["3.1-04"] = svg(250, 165, line(P(cx - rx, top), P(cx - rx, bot)) + line(P(cx + rx, top), P(cx + rx, bot))
    + ellipse(P(cx, bot), rx, ry, half="front") + ellipse(P(cx, bot), rx, ry, half="back", dash=True)
    + ellipse(P(cx, top), rx, ry, acc=True, dash=True)
    + line(P(cx - rx, top), P(cx, 12)) + line(P(cx + rx, top), P(cx, 12))
    + line(P(cx + rx + 6, top), P(165, top - 18), w=1.0) + text(168, top - 20, "joined face:", anchor="start", acc=True, size=12)
    + text(168, top - 5, "not included", anchor="start", acc=True, size=12))
# 3.1-05: solid hemisphere, curved surface 2 pi r^2 plus base pi r^2
c, r = P(110, 115), 80
FIGS["3.1-05"] = svg(240, 165, f'<path d="M {c[0] - r} {c[1]} A {r} {r} 0 0 1 {c[0] + r} {c[1]}" fill="none" stroke="currentColor" stroke-width="1.6"/>'
    + ellipse(c, r, 18, acc=True, half="front") + ellipse(c, r, 18, acc=True, dash=True, half="back")
    + line(c, P(c[0] + r, c[1]), dash=True, w=1.2) + dot(c) + text(c[0] + r / 2, c[1] - 3, "r", italic=True, size=12)
    + text(c[0], c[1] - 48, "curved: 2πr²", size=13) + text(c[0], c[1] + 34, "base: πr²", acc=True, size=13))
# 3.2-01: sine rule needs a side and its opposite angle
FIGS["3.2-01"] = svg(190, 142, given_triangle(20, [0], [2, 0], q_side=1, caption="a side and its opposite angle"))
# 3.2-02: cosine rule: three sides, or two sides and the included angle
FIGS["3.2-02"] = svg(340, 142, given_triangle(0, [0, 1, 2], [], q_angle=2, caption="three sides")
    + given_triangle(185, [0, 2], [0], q_side=1, caption="two sides, included angle"))
# 3.2-03: area from two sides and the included angle C (as in the AA HL deck)
C, A, B = P(40, 130), P(150, 35), P(215, 130)
FIGS["3.2-03"] = svg(245, 155, poly([A, B, C]) + arc(C, 28, 0, ang(C, A), acc=True) + angle_label(C, 42, 0, ang(C, A), "C", italic=True, acc=True)
    + text(C[0] - 8, C[1] + 5, "C", anchor="end") + text(A[0], A[1] - 8, "A") + text(B[0] + 8, B[1] + 5, "B", anchor="start")
    + side_label(C, B, "a", -14) + side_label(A, C, "b", -14))
# 3.3-01: angles of elevation and depression, both from the horizontal (as in the AA HL deck)
A, B = P(45, 40), P(205, 128)
FIGS["3.3-01"] = svg(250, 150, line(P(45, 40), P(45, 128)) + line(P(20, 128), P(235, 128))
    + line(A, P(215, 40), dash=True) + line(A, B, acc=True)
    + arc(A, 40, ang(A, B), 0) + text(100, 36, "depression", anchor="start", size=12)
    + arc(B, 40, ang(B, A), 180) + text(150, 142, "elevation", anchor="middle", size=12)
    + text(A[0] - 8, A[1] + 4, "A", anchor="end") + text(B[0] + 8, B[1] + 4, "B", anchor="start"))
# 3.3-02: a bearing, clockwise from north (as in the AA HL deck)
A = P(100, 105); Bd = 120; r = 85
B = (A[0] + r * math.sin(math.radians(Bd)), A[1] - r * math.cos(math.radians(Bd)))
FIGS["3.3-02"] = svg(240, 160, north(A, 70) + line(A, B, acc=True) + arc(A, 26, 90 - Bd, 90, acc=True)
    + text(140, 95, "120°", anchor="start", acc=True, size=13) + dot(A) + text(A[0] - 8, A[1] + 4, "A", anchor="end")
    + text(B[0] + 6, B[1] + 4, "B", anchor="start"))
# 3.4-01 / 3.4-02: arc and sector
O, r, a1, a2 = P(60, 130), 110, 10, 62
E1, E2 = pt(O, r, a1), pt(O, r, a2)
sector_path = f'M {f(O[0])} {f(O[1])} L {f(E1[0])} {f(E1[1])} A {r} {r} 0 0 0 {f(E2[0])} {f(E2[1])} Z'
FIGS["3.4-01"] = svg(220, 150, line(O, E1) + line(O, E2) + arc(O, r, a1, a2, acc=True, w=3.2)
    + arc(O, 24, a1, a2) + angle_label(O, 38, a1, a2, "θ", italic=True) + side_label(O, E1, "r", -14).replace(' class="acct"', "").replace(ACC, "currentColor")
    + text(pt(O, r + 14, (a1 + a2) / 2)[0], pt(O, r + 14, (a1 + a2) / 2)[1] + 5, "l", italic=True, acc=True))
FIGS["3.4-02"] = svg(220, 150, f'<path d="{sector_path}" {SHADE}/>' + line(O, E1, acc=True) + line(O, E2, acc=True) + arc(O, r, a1, a2, acc=True)
    + arc(O, 24, a1, a2) + angle_label(O, 38, a1, a2, "θ", italic=True) + side_label(O, E1, "r", -14).replace(' class="acct"', "").replace(ACC, "currentColor")
    + text(pt(O, 72, (a1 + a2) / 2)[0], pt(O, 72, (a1 + a2) / 2)[1] + 5, "A", italic=True, acc=True))
# 3.5-01: perpendicular bisector of AB
A, B = P(40, 120), P(200, 60)
Mid = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2); u = unit(A, B); n = (-u[1], u[0])
FIGS["3.5-01"] = svg(240, 165, line(A, B) + ticks(A, Mid) + ticks(Mid, B)
    + line(add(Mid, n, -75), add(Mid, n, 70), acc=True) + right_angle(Mid, B, add(Mid, n, -10), 8)
    + dot(A) + dot(B) + dot(Mid) + text(A[0] - 8, A[1] + 5, "A", anchor="end") + text(B[0] + 8, B[1] + 5, "B", anchor="start")
    + text(Mid[0] + 10, Mid[1] + 16, "M", anchor="start"))
# 3.6-01 / 3.6-02: a Voronoi diagram with five sites
box = [(10, 10), (250, 10), (250, 170), (10, 170)]
sites = [(55, 50), (165, 38), (215, 120), (115, 140), (110, 85)]
cells = voronoi_cells(sites, box)
def vor(shade=None):
    out = ""
    if shade is not None:
        out += f'<polygon points="{" ".join(f"{f(x)},{f(y)}" for x, y in cells[shade])}" {SHADE}/>'
    seen = set()
    for c in cells:
        for i in range(len(c)):
            p, q = c[i], c[(i + 1) % len(c)]
            on_box = (abs(p[0] - q[0]) < 1e-6 and p[0] in (10, 250)) or (abs(p[1] - q[1]) < 1e-6 and p[1] in (10, 170))
            key = tuple(sorted([(round(p[0], 1), round(p[1], 1)), (round(q[0], 1), round(q[1], 1))]))
            if not on_box and key not in seen:
                seen.add(key); out += line(p, q, w=1.4)
    out += poly(box, closed=True).replace('stroke-width="1.6"', 'stroke-width="1"')
    return out + "".join(dot(s, 3.5) for s in sites)
Q = (95, 105)
FIGS["3.6-01"] = svg(260, 180, vor(shade=4) + cross(Q, 4, acc=True) + line(Q, sites[4], acc=True, dash=True)
    + text(sites[4][0] + 7, sites[4][1] - 5, "site", anchor="start", size=12) + text(Q[0] + 8, Q[1] + 15, "point", anchor="start", acc=True, size=12))
V = circumcentre(sites[1], sites[2], sites[4]); R = math.dist(V, sites[1])
FIGS["3.6-02"] = svg(260, 180, vor() + f'<circle cx="{f(V[0])}" cy="{f(V[1])}" r="{f(R)}" fill="none" stroke="{ACC}" class="acc" stroke-width="1.2" stroke-dasharray="4 4"/>'
    + "".join(line(V, sites[i], acc=True, dash=True, w=1.2) for i in (1, 2, 4)) + dot(V, 4)
    + text(V[0] + 16, V[1] + 4, "vertex", anchor="start", acc=True, size=11))

# ---------- Topic 4: Statistics and probability ----------
def boxplot(M, y, lo, q1, med, q3, hi, h=11):
    a, b = M(q1, y), M(q3, y)
    return (line(M(lo, y), a) + line(b, M(hi, y)) + poly([(a[0], a[1] - h), (b[0], b[1] - h), (b[0], b[1] + h), (a[0], a[1] + h)])
            + line((M(med, y)[0], a[1] - h), (M(med, y)[0], a[1] + h)) + line((M(lo, y)[0], a[1] - 6), (M(lo, y)[0], a[1] + 6))
            + line((M(hi, y)[0], a[1] - 6), (M(hi, y)[0], a[1] + 6)))
def numberline(M, x0, x1, step, y=0):
    out = line(M(x0, y), M(x1, y), w=1.2)
    v = x0
    while v <= x1 + 1e-9:
        q = M(v, y); out += line((q[0], q[1] - 3), (q[0], q[1] + 3), w=1.0) + text(q[0], q[1] + 15, f(v), size=11); v += step
    return out
# 4.1-02: outlier beyond Q3 + 1.5 IQR
M = mk2(20, 0, 4, 1)
FIGS["4.1-02"] = svg(270, 120, numberline(M, 0, 60, 10, -95) + boxplot(M, -45, 12, 20, 24, 30, 40) + cross(M(52, -45), 5, acc=True)
    + line(M(45, -18), M(45, -78), acc=True, dash=True, w=1.2) + text(M(45, -18)[0], 14, "Q₃ + 1.5 × IQR", acc=True, size=12)
    + text(M(52, -45)[0], M(52, -45)[1] + 22, "outlier", acc=True, size=12))
# 4.2-01: a symmetric box plot (equal halves of the box, equal whiskers)
M = mk2(20, 0, 4, 1)
FIGS["4.2-01"] = svg(270, 100, numberline(M, 0, 60, 10, -75) + boxplot(M, -35, 10, 24, 30, 36, 50)
    + ticks(M(10, -35), M(24, -35)) + ticks(M(36, -35), M(50, -35))
    + ticks(M(24, -24), M(30, -24), 2) + ticks(M(30, -24), M(36, -24), 2))
# 4.4-06: a line of best fit through the mean point
pts = [(1, 2.1), (2, 2.6), (2.5, 3.6), (3.4, 3.4), (4, 4.6), (5, 4.9), (5.6, 6.0), (6.5, 6.1)]
mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
M = mk2(25, 150, 30, 20)
FIGS["4.4-06"] = svg(260, 170, xaxis(M, -0.2, 7.4) + yaxis(M, -0.3, 7)
    + "".join(dot(M(*p), 3) for p in pts) + line(M(0.4, my - 0.85 * (mx - 0.4)), M(7.2, my + 0.85 * (7.2 - mx)), acc=True)
    + line(M(mx, 0), M(mx, my), dash=True, w=1.0) + line(M(0, my), M(mx, my), dash=True, w=1.0)
    + f'<circle cx="{f(M(mx, my)[0])}" cy="{f(M(mx, my)[1])}" r="5" fill="none" stroke="{ACC}" class="acc" stroke-width="2"/>'
    + text(M(mx, 0)[0], M(mx, 0)[1] + 16, "x̄", italic=True, size=13) + text(M(0, my)[0] - 5, M(0, my)[1] + 5, "ȳ", anchor="end", italic=True, size=13)
    + text(M(mx, my)[0] + 10, M(mx, my)[1] + 16, "(x̄, ȳ)", anchor="start", italic=True, acc=True, size=13))
# 4.9-01 / 4.9-03: normal curves
phi = lambda z: math.exp(-z * z / 2)
M = mk2(150, 110, 36, 85)
def zlab(z, s):
    q = M(z, 0); return line((q[0], q[1] - 3), (q[0], q[1] + 3), w=1.0) + text(q[0], q[1] + 15, s, italic=True, size=11)
labels = {-3: "μ−3σ", -2: "μ−2σ", -1: "μ−σ", 0: "μ", 1: "μ+σ", 2: "μ+2σ", 3: "μ+3σ"}
FIGS["4.9-01"] = svg(300, 215, xaxis(M, -3.8, 3.8, label=False) + curve(M, phi, -3.8, 3.8, acc=False)
    + "".join(zlab(z, s) for z, s in labels.items())
    + "".join(line(M(z, 0), M(z, phi(z)), dash=True, w=1.0) for z in (-2, -1, 1, 2))
    + "".join(arrow((M(-k, 0)[0], 152 + 18 * (k - 1)), (M(k, 0)[0], 152 + 18 * (k - 1)), acc=True, both=True, w=1.2)
              + text(M(0, 0)[0], 152 + 18 * (k - 1) - 4, p, acc=True, size=11) for k, p in ((1, "68%"), (2, "95%"), (3, "99.7%"))))
FIGS["4.9-03"] = svg(300, 150, shade_under(M, phi, -3.8, 0.9) + xaxis(M, -3.8, 3.8, label=False) + curve(M, phi, -3.8, 3.8, acc=False)
    + line(M(0.9, 0), M(0.9, phi(0.9)), acc=True, w=2) + text(M(0.9, 0)[0], M(0.9, 0)[1] + 16, "value", acc=True, size=12)
    + text(M(-0.6, 0.35)[0], M(-0.6, 0.35)[1], "area", acc=True, size=13) + text(M(-0.6, 0.35)[0], M(-0.6, 0.35)[1] + 15, "to the left", acc=True, size=12))

# ---------- Topic 5: Calculus ----------
# 5.2-01: increasing where f' > 0, decreasing where f' < 0
g = lambda x: x ** 3 / 3 - x
M = mk2(135, 85, 40, 38)
FIGS["5.2-01"] = svg(270, 170, xaxis(M, -3, 3) + yaxis(M, -1.9, 1.9) + curve(M, g, -2.35, -1, acc=True) + curve(M, g, 1, 2.35, acc=True)
    + curve(M, g, -1, 1, acc=False, w=2.0) + dot(M(-1, g(-1)), 3) + dot(M(1, g(1)), 3)
    + text(M(-2.25, 1.3)[0], M(-2.25, 1.3)[1], "f′(x) &gt; 0", italic=True, acc=True, size=12)
    + text(M(2.25, -1.3)[0], M(2.25, -1.3)[1] + 6, "f′(x) &gt; 0", italic=True, acc=True, size=12)
    + text(M(0.55, 0.5)[0], M(0.55, 0.5)[1], "f′(x) &lt; 0", anchor="start", italic=True, size=12))
# 5.4-02: tangent and normal are perpendicular
k = lambda x: 0.35 * x * x
M = mk2(40, 150, 30, 30)
a = 2.2; Pt = M(a, k(a)); m = 0.7 * a
tu = unit(M(a - 1, k(a) - m), M(a + 1, k(a) + m)); nu = (tu[1], -tu[0])
FIGS["5.4-02"] = svg(260, 170, xaxis(M, -0.5, 6.8) + yaxis(M, -0.3, 4.6) + curve(M, k, -0.5, 3.6, acc=False)
    + line(add(Pt, tu, -85), add(Pt, tu, 45), acc=True) + line(add(Pt, nu, -60), add(Pt, nu, 55), dash=True)
    + right_angle(Pt, add(Pt, tu, 10), add(Pt, nu, -10), 8) + dot(Pt, 3)
    + text(add(Pt, tu, 45)[0] + 8, add(Pt, tu, 45)[1] + 6, "tangent", anchor="start", acc=True, size=12)
    + text(add(Pt, nu, -60)[0] + 6, add(Pt, nu, -60)[1] + 4, "normal", anchor="start", size=12))
# 5.5-02: area between a curve and the x-axis from a to b
h = lambda x: 0.12 * (x - 1) * (x - 4) * (x - 8) + 3.2
M = mk2(25, 140, 26, 22)
FIGS["5.5-02"] = svg(268, 165, shade_under(M, h, 1.5, 6.5) + xaxis(M, -0.3, 8.6) + yaxis(M, -0.3, 5.6) + curve(M, h, 0.2, 8.3, acc=False)
    + line(M(1.5, 0), M(1.5, h(1.5)), acc=True) + line(M(6.5, 0), M(6.5, h(6.5)), acc=True)
    + tick_label(M, 1.5, "a") + tick_label(M, 6.5, "b") + text(M(4, 1.1)[0], M(4, 1.1)[1], "∫ f(x) dx", italic=True, acc=True, size=13))
# 5.6-01: the greatest value on an interval can be at an endpoint
c3 = lambda x: x ** 3 - 3 * x
M = mk2(80, 125, 32, 15)
FIGS["5.6-01"] = svg(275, 160, xaxis(M, -2.4, 3.1) + yaxis(M, -2.6, 7.4) + curve(M, c3, -2, 2.4, acc=False)
    + dot(M(-2, c3(-2)), 3) + dot(M(-1, 2), 3.5) + dot(M(2.4, c3(2.4)), 4.5)
    + text(M(-1, 2)[0], M(-1, 2)[1] - 10, "local max", size=12)
    + text(M(2.4, c3(2.4))[0] + 9, M(2.4, c3(2.4))[1] + 5, "greatest value", anchor="start", acc=True, size=12)
    + line(M(2.4, c3(2.4)), M(2.4, 0), dash=True, w=1.0) + line(M(-2, 0), M(-2, c3(-2)), dash=True, w=1.0)
    + tick_label(M, -2, "a", below=False) + tick_label(M, 2.4, "b"))
# 5.8-01: four strips of width h from five x-values
s = lambda x: 0.05 * x ** 3 - 0.5 * x * x + 1.2 * x + 2.2
M = mk2(30, 130, 40, 22)
xs = [0.5, 1.5, 2.5, 3.5, 4.5]
FIGS["5.8-01"] = svg(260, 160, "".join(f'<polygon points="{f(M(x0, 0)[0])},{f(M(x0, 0)[1])} {f(M(x0, s(x0))[0])},{f(M(x0, s(x0))[1])} {f(M(x1, s(x1))[0])},{f(M(x1, s(x1))[1])} {f(M(x1, 0)[0])},{f(M(x1, 0)[1])}" {SHADE}/>' for x0, x1 in zip(xs, xs[1:]))
    + xaxis(M, -0.2, 5.4) + yaxis(M, -0.3, 4.6) + curve(M, s, 0.2, 4.9, acc=False)
    + "".join(line(M(x, 0), M(x, s(x)), w=1.2) for x in xs) + "".join(line(M(x0, s(x0)), M(x1, s(x1)), acc=True, w=1.4) for x0, x1 in zip(xs, xs[1:]))
    + "".join(text(M(x, 0)[0], M(x, 0)[1] + 16, f"x{'₀₁₂₃₄'[i]}", italic=True, size=12) for i, x in enumerate(xs))
    + arrow(M(1.5, -1.3), M(2.5, -1.3), both=True, w=1.0) + text(M(2, -1.3)[0], M(2, -1.3)[1] - 4, "h", italic=True, size=12))
# 5.8-02: on a curve that bends upwards, each trapezium top lies above the curve
u2 = lambda x: 0.18 * x * x + 0.4
M = mk2(30, 130, 40, 22)
xs = [0.5, 2.5, 4.5]
gap = "".join(f'<polygon points="{" ".join(f"{f(M(x, u2(x))[0])},{f(M(x, u2(x))[1])}" for x in [x0 + (x1 - x0) * i / 30 for i in range(31)])} {f(M(x1, u2(x1))[0])},{f(M(x1, u2(x1))[1])} {f(M(x0, u2(x0))[0])},{f(M(x0, u2(x0))[1])}" fill="{ACC}" fill-opacity="0.35" stroke="none"/>' for x0, x1 in zip(xs, xs[1:]))
FIGS["5.8-02"] = svg(260, 150, xaxis(M, -0.2, 5.4) + yaxis(M, -0.3, 5) + curve(M, u2, 0, 5, acc=False) + gap
    + "".join(line(M(x, 0), M(x, u2(x)), w=1.2) for x in xs) + "".join(line(M(x0, u2(x0)), M(x1, u2(x1)), acc=True, w=1.6) for x0, x1 in zip(xs, xs[1:]))
    + text(M(1.2, 3.6)[0], M(1.2, 3.6)[1], "overestimate", acc=True, size=12))


if __name__ == "__main__":
    for name, s in FIGS.items():
        open(os.path.join(HERE, f"{name}.svg"), "w").write(s + "\n")
    print(len(FIGS), "figures written")
