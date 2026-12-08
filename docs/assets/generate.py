#!/usr/bin/env python3
"""Generates the REMELEC visual identity PNGs from the palette of `visual-identity.png`.

Usage, from the repository root:  python3 docs/assets/generate.py
Requires `rsvg-convert` (librsvg) and the Avenir Next font. Standard library only.
"""
import math
import random
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
NAVY, BLUE, TEAL, ORANGE, ICE = "#0B2D52", "#007ACC", "#00BFA6", "#F57C00", "#E6EEF6"
NIGHT, AMBER, SKY = "#071B33", "#FBA919", "#8CC4EE"
FONT = "font-family=\"Avenir Next, Avenir, Helvetica Neue, Arial, sans-serif\""

# Identity texts, as in visual-identity.png
NAME = "REMELEC"
SUBTITLE = "Remote Electronics Laboratory"
MOTTO = "Learn · Experiment · Share"


# --- Parts ----------------------------------------------------------------

def ellipse_point(cx, cy, rx, ry, rot, t):
    """Point of an ellipse rotated `rot` degrees, at parameter `t` (degrees)."""
    t, r = math.radians(t), math.radians(rot)
    x, y = rx * math.cos(t), ry * math.sin(t)
    return cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)


def orbit(t0, t1, cx=105, cy=104, rx=104, ry=36, rot=-26):
    pts = [ellipse_point(cx, cy, rx, ry, rot, t0 + (t1 - t0) * i / 60) for i in range(61)]
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts), pts[-1]


def mark(x=0, y=0, scale=1.0, dark=False, uid="m"):
    """Logo mark (210x200 box): chip with pins, mortarboard and orbit. `dark` is the variant for dark backgrounds."""
    line = "#fff" if dark else NAVY
    fill = NAVY if dark else "#fff"
    c, h = 105, 43                         # chip centre and half side
    cy = c - 5
    pin_svg = ""
    for o in (-24, 0, 24):
        ln = 30 if o == 0 else 20
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            # pin from the edge of the chip outwards, ending in a node
            ax, ay = (c + o, cy + dy * h) if dx == 0 else (c + dx * h, cy + o)
            px, py = ax + dx * ln, ay + dy * ln
            pin_svg += (f'<path d="M{ax},{ay} L{px},{py}"/>'
                        f'<circle cx="{px + dx * 7}" cy="{py + dy * 7}" r="7" fill="{fill}"/>')
    back, _ = orbit(185, 335)
    front, (ex, ey) = orbit(-25, 185)
    return f"""<g transform="translate({x},{y}) scale({scale})" stroke-linecap="round" stroke-linejoin="round">
  <defs>
    <linearGradient id="{uid}o" gradientUnits="userSpaceOnUse" x1="10" y1="170" x2="200" y2="40">
      <stop offset="0" stop-color="{ORANGE}"/><stop offset=".7" stop-color="{ORANGE}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>
  </defs>
  <path d="{back}" fill="none" stroke="url(#{uid}o)" stroke-width="7" stroke-opacity=".55"/>
  <g fill="none" stroke="{line}" stroke-width="6">{pin_svg}</g>
  <rect x="{c - h}" y="{cy - h}" width="{2 * h}" height="{2 * h}" rx="11" fill="{fill}" stroke="{line}" stroke-width="8"/>
  <g fill="{line}" stroke="{line}" stroke-width="3">
    <path d="M105,78 L140,93 L105,108 L70,93 Z"/>
    <path d="M86,102 V116 C96,124 114,124 124,116 V102 L105,110 Z"/>
  </g>
  <path d="M105,93 L132,100 V117" fill="none" stroke="{ORANGE}" stroke-width="4"/>
  <circle cx="132" cy="120" r="4" fill="{ORANGE}"/>
  <path d="{front}" fill="none" stroke="url(#{uid}o)" stroke-width="9"/>
  <circle cx="{ex:.1f}" cy="{ey:.1f}" r="7" fill="{AMBER}"/>
</g>"""


ICONS = {
    "remote": '<circle cx="48" cy="48" r="36"/><ellipse cx="48" cy="48" rx="15" ry="36"/>'
              '<path d="M12,48 H84 M18,30 H78 M18,66 H78"/>',
    "modular": '<rect x="26" y="26" width="44" height="44" rx="6"/><rect x="40" y="40" width="16" height="16" rx="2"/>'
               + "".join(f'<path d="M{p},12 V26 M{p},70 V84 M12,{p} H26 M70,{p} H84"/>' for p in (36, 48, 60)),
    "education": '<path d="M48,20 L88,38 L48,56 L8,38 Z"/><path d="M24,46 V64 C34,74 62,74 72,64 V46"/>'
                 '<path d="M84,40 V64"/><path d="M84,70 V71"/>',
    "open": '<path d="M{0} A36,36 0 1 1 {1} L{2} A14,14 0 1 0 {3} Z"/>'.format(
        *(f"{48 + r * math.cos(math.radians(a)):.1f},{48 + r * math.sin(math.radians(a)):.1f}"
          for r, a in ((36, 112), (36, 68), (14, 68), (14, 112)))),
}
LABELS = {"remote": "Remote Access", "modular": "Modular Hardware", "education": "Open Education", "open": "Open Source"}
ICON_BOX = {"remote": NAVY, "modular": BLUE, "education": TEAL, "open": ORANGE}

# Work package icons
WP_ICONS = {
    "wp0": '<path d="M48,14 L84,32 L48,50 L12,32 Z"/><path d="M12,48 L48,66 L84,48"/><path d="M12,64 L48,82 L84,64"/>',
    "wp1": '<circle cx="40" cy="40" r="24"/><path d="M58,58 L82,82"/>',
    "wp2": '<rect x="14" y="14" width="68" height="68" rx="6"/><path d="M14,37 H82 M14,59 H82 M37,14 V82 M59,14 V82"/>'
           '<circle cx="37" cy="37" r="5"/><circle cx="59" cy="59" r="5"/><circle cx="59" cy="37" r="5"/>',
    "wp3": '<path d="M14,66 A34,34 0 1 1 82,66"/><path d="M48,62 L66,38"/><circle cx="48" cy="64" r="5"/>'
           '<path d="M24,40 L29,43 M48,30 V36 M72,40 L67,43"/>',
    "wp4": '<rect x="18" y="20" width="60" height="42" rx="4"/><path d="M8,74 H88 L82,80 H14 Z"/>'
           '<path d="M40,34 L32,41 L40,48 M56,34 L64,41 L56,48 M51,32 L45,50"/>',
    "wp5": '<path d="M14,82 H82"/><path d="M22,82 V62 M38,82 V50 M54,82 V56 M70,82 V36"/><path d="M18,46 L38,30 L54,38 L80,16 M68,16 H80 V28"/>',
    "wp6": '<path d="M16,40 H32 L66,20 V76 L32,56 H16 Z"/><path d="M32,56 L38,78 H48 L44,58"/>'
           '<path d="M76,36 C82,42 82,54 76,60 M84,30 C94,40 94,56 84,66"/>',
}
WP_LABELS = [("WP0", "Management"), ("WP1", "State of the Art", "&amp; Requirements"), ("WP2", "Switching Matrix", "&amp; Bus"),
             ("WP3", "Instrumentation"), ("WP4", "Firmware, Server", "&amp; Interface"), ("WP5", "Teaching", "Evaluation"),
             ("WP6", "Open Hardware", "&amp; Dissemination")]
WP_COLORS = [NAVY, "#0A5CA8", "#0C93B8", TEAL, AMBER, ORANGE, NAVY]


def icon(name, x=0, y=0, size=96, color=NAVY, width=5, table=None):
    body = (table or ICONS)[name]
    return (f'<g transform="translate({x},{y}) scale({size / 96})" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{body}</g>')


def text(x, y, s, size, weight=500, color="#fff", extra=""):
    return f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>{s}</text>'


def tagline(x, y, size, color="#fff"):
    """"A remote electronics laboratory to learn, experiment and share." with the verbs in orange."""
    o = f'<tspan fill="{ORANGE}" font-weight="700">'
    return (text(x, y, "A remote electronics ", size, 500, color).replace("</text>", f'<tspan fill="{SKY}">laboratory</tspan></text>')
            + text(x, y + size * 1.3, "to ", size, 500, color)
            .replace("</text>", f'{o}learn</tspan>, {o}experiment</tspan> and {o}share</tspan>.</text>'))


def icon_row(x, y, step, size=34, font_size=17, color="#fff"):
    out = []
    for i, n in enumerate(ICONS):
        xi = x + i * step
        out.append(icon(n, xi, y, size, color, 6))
        out.append(text(xi + size + 12, y + size / 2 + font_size * 0.35, LABELS[n], font_size, 500, color))
        if i:
            out.append(f'<path d="M{xi - 18},{y - 2} V{y + size + 2}" stroke="{ORANGE}" stroke-opacity=".55" stroke-width="1.5"/>')
    return "".join(out)


def deco_traces(w, h, n, seed, color=BLUE, opacity=0.5, side="right", y0=0):
    """Decorative circuit traces that enter from one side and end in a node."""
    rnd = random.Random(seed)
    s = -1 if side == "right" else 1
    x0 = w if side == "right" else 0
    out = []
    for i in range(n):
        y = y0 + h * (i + 0.5) / n + rnd.uniform(-0.3, 0.3) * h / n
        l1, d, l2 = rnd.uniform(0.04, 0.16) * w, rnd.choice((-1, 1)) * rnd.uniform(0.03, 0.09) * h, rnd.uniform(0.02, 0.10) * w
        x1, x2, y2 = x0 + s * l1, x0 + s * (l1 + abs(d)), y + d
        x3 = x2 + s * l2
        out.append(f'<path d="M{x0},{y:.0f} H{x1:.0f} L{x2:.0f},{y2:.0f} H{x3:.0f}"/>'
                   f'<circle cx="{x3 + s * 6:.0f}" cy="{y2:.0f}" r="6"/>')
    return (f'<g fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="2.5" '
            f'stroke-linecap="round" stroke-linejoin="round">{"".join(out)}</g>')


def corner_traces(x, y, scale=1.0, opacity=0.9):
    """Orange and blue traces rising diagonally from a corner, as in the identity."""
    paths = [(ORANGE, "M0,60 H90 L150,0 H260", (266, 0)), (BLUE, "M0,90 H120 L180,30 H300", (306, 30)),
             (TEAL, "M0,120 H170 L210,80 H280", (286, 80)), (BLUE, "M0,150 H220 L250,120 H330", (336, 120))]
    out = "".join(f'<path d="{d}" stroke="{c}"/><circle cx="{cx}" cy="{cy}" r="6" stroke="{c}"/>' for c, d, (cx, cy) in paths)
    return (f'<g transform="translate({x},{y}) scale({scale})" fill="none" stroke-width="3" stroke-opacity="{opacity}" '
            f'stroke-linecap="round" stroke-linejoin="round">{out}</g>')


def wave(x0, x1, base, amp, cycles, color, opacity, width=2.5, phase=0.0, decay=0.0):
    """Sine signal (damped if `decay` > 0), like an oscilloscope screen."""
    pts = []
    for i in range(241):
        t = i / 240
        v = math.sin(2 * math.pi * cycles * t + phase) * math.exp(-decay * t)
        pts.append(f"{x0 + t * (x1 - x0):.1f},{base - v * amp:.1f}")
    return (f'<path d="M{" L".join(pts)}" fill="none" stroke="{color}" stroke-opacity="{opacity}" '
            f'stroke-width="{width}" stroke-linejoin="round"/>')


def iso(cx, cy, s, x, y, z):
    """Isometric projection of (x, y, z) in board units."""
    return cx + (x - y) * 0.866 * s, cy + (x + y) * 0.5 * s - z * s


def poly(pts, fill, stroke="none", sw=0, opacity=1.0, extra=""):
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polygon points="{d}" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def box(cx, cy, s, x, y, z, w, d, h, top, side):
    """Component as an isometric box."""
    P = lambda a, b, c: iso(cx, cy, s, a, b, c)
    return (poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], side)
            + poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], side, extra='filter="url(#dk)"')
            + poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], top))


def board_stack(cx, cy, s, n=4, gap=0.34):
    """Stack of 100 x 100 mm boards with standoffs, relays and connectors: the central motif of REMELEC."""
    P = lambda a, b, c: iso(cx, cy, s, a, b, c)
    out = ['<defs><filter id="dk"><feColorMatrix type="matrix" values=".7 0 0 0 0 0 .7 0 0 0 0 0 .7 0 0 0 0 0 1 0"/></filter>'
           f'<radialGradient id="glow"><stop offset="0" stop-color="{AMBER}"/><stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></radialGradient></defs>']
    t = 0.03
    for k in range(n):
        z = k * gap
        # standoffs up to the next board
        if k < n - 1:
            for a, b in ((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)):
                (x1, y1), (x2, y2) = P(a, b, z), P(a, b, z + gap)
                out.append(f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" stroke="#B9C7D6" stroke-width="{s * .018:.1f}"/>')
        out.append(poly([P(1, 0, z - t), P(1, 1, z - t), P(1, 1, z), P(1, 0, z)], "#0A3A6B"))
        out.append(poly([P(0, 1, z - t), P(1, 1, z - t), P(1, 1, z), P(0, 1, z)], "#072A4F"))
        out.append(poly([P(0, 0, z), P(1, 0, z), P(1, 1, z), P(0, 1, z)], "#0E4C8C", BLUE, 1.5))
        # traces on the board
        rnd = random.Random(k)
        tr = []
        for _ in range(7):
            a = rnd.uniform(0.15, 0.85)
            b0, b1 = sorted((rnd.uniform(0.1, 0.9), rnd.uniform(0.1, 0.9)))
            (x1, y1), (x2, y2) = (P(a, b0, z), P(a, b1, z)) if rnd.random() < .5 else (P(b0, a, z), P(b1, a, z))
            tr.append(f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}")
        out.append(f'<path d="{" ".join(tr)}" stroke="{SKY}" stroke-opacity=".35" stroke-width="1.4"/>')
        # front connector (edge y = 1)
        for i in range(10):
            out.append(box(cx, cy, s, 0.12 + i * 0.075, 0.9, z, 0.04, 0.06, 0.035, "#F2C14E", "#B8862B"))
        if k == 0:  # ACQ: microcontroller
            out.append(box(cx, cy, s, 0.3, 0.25, z, 0.3, 0.3, 0.03, "#16263A", "#0B1522"))
        elif k == 1:  # GEN: RJ45 and capacitors
            out.append(box(cx, cy, s, 0.6, 0.12, z, 0.25, 0.22, 0.12, "#C9D3DE", "#8D9AA8"))
            out.append(box(cx, cy, s, 0.2, 0.3, z, 0.1, 0.1, 0.1, "#2F7FD0", "#1D5A99"))
        else:  # C10: relay matrix
            for i in range(4):
                for j in range(3):
                    out.append(box(cx, cy, s, 0.14 + i * 0.19, 0.12 + j * 0.24, z, 0.12, 0.17, 0.07, "#1A2E47", "#0E1C2E"))
        lx, ly = P(0.88, 0.1, z)
        out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{s * .05:.1f}" fill="url(#glow)"/>'
                   f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{s * .012:.1f}" fill="{AMBER}"/>')
    return "".join(out)


def dark_background(w, h, uid="f", focus=(0.8, 0.45)):
    return f"""<defs>
  <linearGradient id="{uid}l" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{NIGHT}"/><stop offset=".55" stop-color="{NAVY}"/><stop offset="1" stop-color="#0D4A86"/></linearGradient>
  <radialGradient id="{uid}r" cx="{focus[0]}" cy="{focus[1]}" r=".55">
    <stop offset="0" stop-color="{BLUE}" stop-opacity=".35"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
  <pattern id="{uid}p" width="32" height="32" patternUnits="userSpaceOnUse">
    <circle cx="16" cy="16" r="1.2" fill="{SKY}" fill-opacity=".14"/></pattern>
</defs>
<rect width="{w}" height="{h}" fill="url(#{uid}l)"/><rect width="{w}" height="{h}" fill="url(#{uid}p)"/>
<rect width="{w}" height="{h}" fill="url(#{uid}r)"/>"""


def underline(x, y, length, width=4):
    return f'<path d="M{x},{y} h{length}" stroke="{ORANGE}" stroke-width="{width}" stroke-linecap="round"/>'


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'


# --- Compositions -------------------------------------------------------

def logo(dark):
    c = "#fff" if dark else NAVY
    return svg(760, 240, mark(12, 20, 1.0, dark)
               + text(244, 116, NAME, 92, 800, c, 'letter-spacing="1"')
               + text(248, 158, SUBTITLE, 29, 500, c)
               + underline(250, 176, 64, 4)
               + text(248, 214, MOTTO, 23, 500, SKY if dark else BLUE))


def banner_github():
    w, h = 1280, 400
    return svg(w, h, dark_background(w, h)
               + wave(900, w, 330, 30, 2, TEAL, 0.35) + wave(900, w, 330, 20, 4, BLUE, 0.35, phase=1)
               + corner_traces(880, 230, 0.8, 0.7)
               + board_stack(1060, 200, 160, 3)
               + mark(42, 36, 0.66, True)
               + text(200, 112, NAME, 78, 800, "#fff", 'letter-spacing="1"')
               + text(203, 150, SUBTITLE, 25, 500)
               + tagline(60, 222, 23)
               + underline(60, 284, 48)
               + icon_row(60, 320, 212, 32, 16))


def banner_social():
    w, h = 1280, 640
    return svg(w, h, dark_background(w, h, focus=(0.78, 0.5))
               + wave(860, w, 560, 40, 2, TEAL, 0.35) + wave(860, w, 560, 26, 4, BLUE, 0.35, phase=1)
               + corner_traces(820, 420, 1.0, 0.6)
               + board_stack(1050, 250, 200, 4)
               + mark(64, 92, 0.86, True)
               + text(264, 196, NAME, 100, 800, "#fff", 'letter-spacing="1"')
               + text(268, 240, SUBTITLE, 30, 500)
               + tagline(70, 350, 30)
               + underline(70, 440, 56)
               + icon_row(70, 510, 205, 30, 15))


def banner_square():
    w = h = 1080
    return svg(w, h, dark_background(w, h, focus=(0.7, 0.75))
               + wave(0, w, 960, 60, 3, TEAL, 0.3) + wave(0, w, 960, 36, 6, BLUE, 0.3, phase=1)
               + corner_traces(0, 880, 1.1, 0.5)
               + board_stack(830, 640, 190, 4)
               + mark(72, 84, 1.0, True)
               + text(300, 210, NAME, 118, 800, "#fff", 'letter-spacing="1"')
               + text(304, 262, SUBTITLE, 34, 500)
               + tagline(80, 400, 42)
               + underline(80, 520, 64, 5)
               + text(80, 590, MOTTO, 30, 500, SKY)
               + "".join(icon(n, 80 + i * 100, 640, 56, "#fff", 6) for i, n in enumerate(ICONS)))


def wp_strip():
    """Work packages strip with chevrons, as in the identity."""
    w, h, n = 1960, 220, 7
    step, tip = w / n, 34
    out = []
    for i, (code, *lines) in enumerate(WP_LABELS):
        x0 = i * step
        pts = ([(x0, 0), (x0 + step, 0), (x0 + step + tip, h / 2), (x0 + step, h), (x0, h)]
               + ([(x0 + tip, h / 2)] if i else []))
        if i == n - 1:
            pts = [(x0, 0), (w - tip, 0), (w, h / 2), (w - tip, h), (x0, h), (x0 + tip, h / 2)]
        out.append(poly(pts, WP_COLORS[i], "#fff", 4 if i else 0))
        cx = x0 + step / 2 + (tip / 2 if i else 0)
        out.append(icon(f"wp{i}", cx - 28, 22, 56, "#fff", 6, WP_ICONS))
        out.append(text(cx, 118, code, 34, 800, "#fff", 'text-anchor="middle"'))
        for j, ln in enumerate(lines):
            out.append(text(cx, 154 + j * 26, ln, 21, 500, "#fff", 'text-anchor="middle"'))
    return svg(w, h, "".join(out))


def background(light):
    w, h = 1920, 1080
    if light:
        base = (f'<rect width="{w}" height="{h}" fill="#F6FAFD"/>'
                + wave(0, w, h - 150, 70, 3, BLUE, 0.10, 3) + wave(0, w, h - 150, 45, 6, TEAL, 0.10, 3, 1)
                + deco_traces(w, h, 9, 5, BLUE, 0.20) + deco_traces(w, h, 9, 9, ORANGE, 0.20, "left"))
    else:
        base = (dark_background(w, h, focus=(0.5, 0.6))
                + wave(0, w, h - 150, 70, 3, TEAL, 0.25, 3) + wave(0, w, h - 150, 45, 6, BLUE, 0.3, 3, 1)
                + deco_traces(w, h, 9, 5, BLUE, 0.35) + deco_traces(w, h, 9, 9, ORANGE, 0.30, "left"))
    return svg(w, h, base)


def divider():
    w, h = 1280, 48
    pts = " L".join(f"{560 + i * 1.6:.1f},{24 - 16 * math.sin(2 * math.pi * 2 * i / 100):.1f}" for i in range(101))
    return svg(w, h, f"""<defs><linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="{ORANGE}" stop-opacity="0"/>
  <stop offset=".35" stop-color="{ORANGE}"/><stop offset=".65" stop-color="{BLUE}"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient></defs>
<path d="M0,24 H560 L{pts} H1280" fill="none" stroke="url(#s)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>""")


def outputs():
    yield "logo/remelec-logo.png", logo(False), 2
    yield "logo/remelec-logo-dark.png", logo(True), 2
    yield "logo/remelec-mark.png", svg(210, 200, mark()), 4
    yield "logo/remelec-mark-dark.png", svg(210, 200, mark(dark=True)), 4
    fav = f'<rect width="256" height="256" rx="56" fill="{NAVY}"/>' + mark(18, 24, 1.05, True)
    yield "logo/remelec-favicon.png", svg(256, 256, fav), 2
    yield "banners/remelec-banner-github.png", banner_github(), 2
    yield "banners/remelec-banner-social.png", banner_social(), 1
    yield "banners/remelec-banner-square.png", banner_square(), 1
    yield "banners/remelec-work-packages.png", wp_strip(), 1
    yield "backgrounds/remelec-background-dark.png", background(False), 1
    yield "backgrounds/remelec-background-light.png", background(True), 1
    yield "backgrounds/remelec-divider.png", divider(), 2
    for n in ICONS:
        yield f"icons/{n}.png", svg(96, 96, icon(n)), 4
        yield f"icons/{n}-white.png", svg(96, 96, icon(n, color="#fff")), 4
        yield f"icons/{n}-box.png", svg(128, 128, f'<rect width="128" height="128" rx="14" fill="{ICON_BOX[n]}"/>'
                                         + icon(n, 24, 24, 80, "#fff")), 4
    for i, n in enumerate(WP_ICONS):
        yield f"icons/{n}.png", svg(96, 96, icon(n, table=WP_ICONS)), 4
        yield f"icons/{n}-white.png", svg(96, 96, icon(n, color="#fff", table=WP_ICONS)), 4
        yield f"icons/{n}-box.png", svg(128, 128, f'<rect width="128" height="128" rx="14" fill="{WP_COLORS[i]}"/>'
                                         + icon(n, 24, 24, 80, "#fff", table=WP_ICONS)), 4


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for path, content, zoom in outputs():
            target = HERE / path
            target.parent.mkdir(exist_ok=True)
            source = Path(tmp) / (target.stem + ".svg")
            source.write_text(content, encoding="utf-8")
            subprocess.run(["rsvg-convert", "-z", str(zoom), "-o", str(target), str(source)], check=True)
            print(path)
