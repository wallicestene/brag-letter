"""Clip-art in the style of a 1997 CD-ROM collection, drawn as SVG by hand.

Every piece is a fixed string or built from numbers in this file. Nothing a
sender writes ever reaches this module.
"""

from __future__ import annotations

import math

INK = "#1a1a1a"


def _defs(uid: str) -> str:
    return f"""<defs>
  <radialGradient id="berry{uid}" cx="35%" cy="30%" r="70%"><stop offset="0" stop-color="#ff8a8a"/><stop offset=".45" stop-color="#e3001b"/><stop offset="1" stop-color="#7a0010"/></radialGradient>
  <linearGradient id="leaf{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3fbf3f"/><stop offset="1" stop-color="#0b6b1e"/></linearGradient>
  <radialGradient id="gold{uid}" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#fff6a8"/><stop offset=".5" stop-color="#ffc400"/><stop offset="1" stop-color="#b37400"/></radialGradient>
  <radialGradient id="snow{uid}" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#bfe3ff"/></radialGradient>
  <radialGradient id="bauble{uid}" cx="30%" cy="28%" r="80%"><stop offset="0" stop-color="#9ef0ff"/><stop offset=".4" stop-color="#0a7cff"/><stop offset="1" stop-color="#00227a"/></radialGradient>
</defs>"""


def holly(uid: str, size: int = 90, rotate: int = 0) -> str:
    leaf = "M0 0 C 8 -10 14 -6 18 -14 C 22 -6 30 -10 34 -2 C 30 2 34 8 28 12 C 22 8 18 16 12 12 C 8 16 2 10 0 0 Z"
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="-10 -40 100 90" style="transform:rotate({rotate}deg)">{_defs(uid)}
<g stroke="{INK}" stroke-width="2.4" stroke-linejoin="round">
  <path d="{leaf}" fill="url(#leaf{uid})" transform="translate(40 0) rotate(-25) scale(1.25)"/>
  <path d="{leaf}" fill="url(#leaf{uid})" transform="translate(40 4) rotate(155) scale(1.25)"/>
  <path d="{leaf}" fill="url(#leaf{uid})" transform="translate(42 6) rotate(70) scale(1.05)"/>
  <circle cx="36" cy="2" r="8" fill="url(#berry{uid})"/><circle cx="48" cy="-2" r="8" fill="url(#berry{uid})"/><circle cx="44" cy="10" r="8" fill="url(#berry{uid})"/>
</g>
<g fill="#fff" opacity=".85"><circle cx="33" cy="-1" r="2.2"/><circle cx="45" cy="-5" r="2.2"/><circle cx="41" cy="7" r="2.2"/></g>
</svg>"""


def candy_cane(uid: str, size: int = 90, rotate: int = 0) -> str:
    path = "M30 95 L30 30 C30 8 62 8 62 30"
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 90 100" style="transform:rotate({rotate}deg)">
<path d="{path}" fill="none" stroke="{INK}" stroke-width="17" stroke-linecap="round"/>
<path d="{path}" fill="none" stroke="#ffffff" stroke-width="12" stroke-linecap="round"/>
<path d="{path}" fill="none" stroke="#e3001b" stroke-width="12" stroke-dasharray="7 7" stroke-linecap="butt"/>
<path d="M26 92 L26 32 C26 14 40 10 48 12" fill="none" stroke="#fff" stroke-width="2.5" opacity=".7"/>
</svg>"""


def star(uid: str, size: int = 70, rotate: int = 0, points: int = 5) -> str:
    pts = []
    for i in range(points * 2):
        r = 46 if i % 2 == 0 else 19
        a = math.pi * i / points - math.pi / 2
        pts.append(f"{50 + r * math.cos(a):.1f},{50 + r * math.sin(a):.1f}")
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 100 100" style="transform:rotate({rotate}deg)">{_defs(uid)}
<polygon points="{' '.join(pts)}" fill="url(#gold{uid})" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>
<path d="M44 26 L50 14 L54 26" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".8"/>
</svg>"""


def bell(uid: str, size: int = 80, rotate: int = 0) -> str:
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 100 100" style="transform:rotate({rotate}deg)">{_defs(uid)}
<g stroke="{INK}" stroke-width="3" stroke-linejoin="round">
  <path d="M50 22 C30 22 28 44 26 62 C24 72 16 76 16 80 L84 80 C84 76 76 72 74 62 C72 44 70 22 50 22 Z" fill="url(#gold{uid})"/>
  <circle cx="50" cy="84" r="7" fill="url(#gold{uid})"/>
  <path d="M50 22 C40 6 26 10 30 20 C34 28 46 22 50 22 C54 22 66 28 70 20 C74 10 60 6 50 22 Z" fill="#e3001b"/>
</g>
<path d="M36 36 C34 46 33 56 32 66" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" opacity=".75"/>
</svg>"""


def gift(uid: str, size: int = 80, rotate: int = 0, box: str = "#0a9a3c", ribbon: str = "#ffc400") -> str:
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 100 100" style="transform:rotate({rotate}deg)">
<g stroke="{INK}" stroke-width="3" stroke-linejoin="round">
  <rect x="14" y="40" width="72" height="52" fill="{box}"/>
  <rect x="10" y="30" width="80" height="16" fill="{box}"/>
  <rect x="44" y="30" width="12" height="62" fill="{ribbon}"/>
  <path d="M50 30 C36 8 18 16 26 26 C32 32 44 30 50 30 C56 30 68 32 74 26 C82 16 64 8 50 30 Z" fill="{ribbon}"/>
</g>
<path d="M20 50 L20 86" stroke="#fff" stroke-width="3" opacity=".5"/>
</svg>"""


def snowman(uid: str, size: int = 100, rotate: int = 0) -> str:
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 100 120" style="transform:rotate({rotate}deg)">{_defs(uid)}
<g stroke="{INK}" stroke-width="3">
  <circle cx="50" cy="90" r="26" fill="url(#snow{uid})"/>
  <circle cx="50" cy="52" r="19" fill="url(#snow{uid})"/>
  <rect x="34" y="14" width="32" height="22" fill="{INK}"/><rect x="28" y="34" width="44" height="6" fill="{INK}"/>
  <rect x="34" y="28" width="32" height="5" fill="#e3001b" stroke="none"/>
  <path d="M50 54 L70 58 L50 60 Z" fill="#ff7a00"/>
  <path d="M30 68 C40 74 60 74 70 68 L74 74 C60 80 40 80 26 74 Z" fill="#e3001b"/>
</g>
<g fill="{INK}"><circle cx="43" cy="47" r="2.6"/><circle cx="57" cy="47" r="2.6"/><circle cx="50" cy="84" r="3"/><circle cx="50" cy="96" r="3"/></g>
</svg>"""


def bauble(uid: str, size: int = 70, rotate: int = 0) -> str:
    return f"""<svg class="clip" width="{size}" height="{size}" viewBox="0 0 100 110" style="transform:rotate({rotate}deg)">{_defs(uid)}
<g stroke="{INK}" stroke-width="3">
  <rect x="40" y="10" width="20" height="14" fill="url(#gold{uid})"/>
  <circle cx="50" cy="64" r="38" fill="url(#bauble{uid})"/>
</g>
<path d="M18 60 C26 54 40 70 50 62 C60 54 74 70 82 62" fill="none" stroke="#ffc400" stroke-width="5"/>
<ellipse cx="36" cy="46" rx="9" ry="5" fill="#fff" opacity=".7" transform="rotate(-35 36 46)"/>
</svg>"""


def starburst(points: int = 18, w: int = 300, h: int = 300, fill: str = "#ffe600") -> str:
    pts = []
    for i in range(points * 2):
        r = 0.5 if i % 2 == 0 else 0.41
        a = math.pi * i / points
        pts.append(f"{w / 2 + r * w * math.cos(a):.1f},{h / 2 + r * h * math.sin(a):.1f}")
    return (
        f'<svg class="burst-bg" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
        f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/></svg>'
    )


PIECES = [holly, candy_cane, star, bell, gift, snowman, bauble]
