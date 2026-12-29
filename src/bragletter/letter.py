"""The letter: its fields, their limits, and the gloriously tacky page they go into.

Everything a sender or a model writes reaches the page through `esc`, as text.
The template, the clip-art and the fonts are fixed. The page's only script is the
one below, which shrinks the type until each page fits; it reads no field.
"""

from __future__ import annotations

import base64
import html
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import clipart

FONTS = Path(__file__).parent / "fonts"

LIMITS = {
    "family": 40, "greeting": 120, "opener": 600, "heading": 60, "body": 700,
    "figure": 12, "label": 64, "pet_name": 30, "pet_text": 360, "ahead": 450,
    "ps": 240, "sign_off": 80, "signature": 90, "caption": 60,
}
MAX_SECTIONS, MIN_SECTIONS = 5, 2
MAX_NUMBERS, MIN_NUMBERS = 6, 3


@dataclass
class Section:
    heading: str
    body: str


@dataclass
class Number:
    figure: str
    label: str


@dataclass
class Letter:
    family: str
    greeting: str
    opener: str
    sections: list[Section]
    numbers: list[Number]
    pet_name: str
    pet_text: str
    ahead: str
    ps: str
    sign_off: str
    signature: str
    year: int = 2026
    volume: int = 1
    photos: list[tuple[str, bytes, str]] = field(default_factory=list)  # (mime, bytes, caption)


def clean(text: object, limit: int) -> str:
    """Plain text, one space between words, at most `limit` characters, cut at a word."""
    s = " ".join(str(text or "").replace("\x00", "").split())
    if len(s) <= limit:
        return s
    cut = s[: limit - 1]
    if " " in cut[limit // 2 :]:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:-") + "…"


def from_dict(d: dict, *, year: int = 2026, volume: int = 1) -> Letter:
    """Build a Letter from a model's answer, clamping every field to its limit."""
    if not isinstance(d, dict):
        raise ValueError("letter must be an object")
    secs = [s for s in d.get("sections") or [] if isinstance(s, dict)][:MAX_SECTIONS]
    nums = [n for n in d.get("numbers") or [] if isinstance(n, dict)][:MAX_NUMBERS]
    letter = Letter(
        family=clean(d.get("family"), LIMITS["family"]) or "The Family",
        greeting=clean(d.get("greeting"), LIMITS["greeting"]) or "Dear Friends and Family,",
        opener=clean(d.get("opener"), LIMITS["opener"]),
        sections=[Section(clean(s.get("heading"), LIMITS["heading"]), clean(s.get("body"), LIMITS["body"])) for s in secs],
        numbers=[Number(clean(n.get("figure"), LIMITS["figure"]), clean(n.get("label"), LIMITS["label"])) for n in nums],
        pet_name=clean(d.get("pet_name"), LIMITS["pet_name"]),
        pet_text=clean(d.get("pet_text"), LIMITS["pet_text"]),
        ahead=clean(d.get("ahead"), LIMITS["ahead"]),
        ps=clean(d.get("ps"), LIMITS["ps"]),
        sign_off=clean(d.get("sign_off"), LIMITS["sign_off"]) or "With love,",
        signature=clean(d.get("signature"), LIMITS["signature"]),
        year=year,
        volume=volume,
    )
    letter.sections = [s for s in letter.sections if s.heading and s.body]
    letter.numbers = [n for n in letter.numbers if n.figure and n.label]
    if len(letter.sections) < MIN_SECTIONS or len(letter.numbers) < MIN_NUMBERS or not letter.opener:
        raise ValueError("letter is missing sections, numbers or an opener")
    return letter


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def _font_face(name: str, file: str) -> str:
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return f'@font-face{{font-family:"{name}";src:url(data:font/ttf;base64,{data}) format("truetype");}}'


def _fonts_css() -> str:
    return "\n".join([
        _font_face("Comic Neue", "ComicNeue-Regular.ttf"),
        _font_face("Comic Neue Bold", "ComicNeue-Bold.ttf"),
        _font_face("Mountains", "MountainsofChristmas-Bold.ttf"),
        _font_face("Candy", "EmilysCandy-Regular.ttf"),
        _font_face("Lobster", "Lobster-Regular.ttf"),
        _font_face("Pacifico", "Pacifico-Regular.ttf"),
        _font_face("Bungee Shade", "BungeeShade-Regular.ttf"),
        _font_face("Swanky", "FontdinerSwanky-Regular.ttf"),
    ])


RAINBOW = '<stop offset="0" stop-color="#ff1a1a"/><stop offset=".2" stop-color="#ff8c00"/><stop offset=".4" stop-color="#ffe600"/><stop offset=".6" stop-color="#1fd11f"/><stop offset=".8" stop-color="#1a6bff"/><stop offset="1" stop-color="#b31aff"/>'


def _wordart_arch(text: str, uid: str, width: int = 760, height: int = 190, font: str = "Lobster", size: int = 92) -> str:
    """Arched rainbow WordArt. `text` is fixed template text, never a field."""
    return f"""<svg class="wordart" viewBox="0 0 {width} {height}" width="100%">
<defs>
  <linearGradient id="rb{uid}" x1="0" y1="0" x2="1" y2="0">{RAINBOW}</linearGradient>
  <path id="arc{uid}" d="M 30 {height - 18} Q {width / 2} {-40} {width - 30} {height - 18}"/>
  <filter id="sh{uid}" x="-10%" y="-10%" width="130%" height="140%"><feDropShadow dx="5" dy="6" stdDeviation="0" flood-color="#1a1a1a"/></filter>
</defs>
<text font-family="{font}" font-size="{size}" text-anchor="middle" filter="url(#sh{uid})" fill="url(#rb{uid})" stroke="#1a1a1a" stroke-width="3" paint-order="stroke" letter-spacing="2">
  <textPath href="#arc{uid}" startOffset="50%">{esc(text)}</textPath>
</text></svg>"""


def _wave_title(text: str) -> str:
    """The family name, each letter bobbing up and down in its own colour."""
    colors = ["#e3001b", "#0a8a2a", "#ffb800", "#1a6bff", "#b31aff"]
    out = []
    for i, ch in enumerate(text):
        dy = round(math.sin(i * 0.9) * 7)
        out.append(f'<span style="color:{colors[i % len(colors)]};transform:translateY({dy}px)">{esc(ch) if ch != " " else "&nbsp;"}</span>')
    return "".join(out)


SNOW_BG = (
    "data:image/svg+xml;utf8,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E"
    "%3Cg fill='none' stroke='%23b9dcff' stroke-width='1.6' stroke-linecap='round'%3E"
    "%3Cpath d='M20 10v20M10 20h20M13 13l14 14M27 13l-14 14'/%3E"
    "%3Cpath d='M80 60v16M72 68h16M74 62l12 12M86 62l-12 12'/%3E"
    "%3Cpath d='M40 92v12M34 98h12'/%3E%3C/g%3E"
    "%3Cg fill='%23ffd6e0'%3E%3Ccircle cx='100' cy='20' r='3'/%3E%3Ccircle cx='60' cy='30' r='2'/%3E%3Ccircle cx='15' cy='70' r='2.5'/%3E%3C/g%3E"
    "%3C/svg%3E"
)

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { background: #6b6b6b; }
.page { width: 210mm; height: 297mm; position: relative; overflow: hidden; background: #fffdf0 url("SNOW") repeat; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; break-after: auto; }
.frame { position: absolute; inset: 5mm; border: 6mm solid transparent;
  border-image: repeating-linear-gradient(45deg, #e3001b 0 9px, #ffffff 9px 18px, #0a8a2a 18px 27px, #ffffff 27px 36px) 24;
  outline: 1.2mm solid #1a1a1a; outline-offset: -1.2mm; pointer-events: none; }
.corner { position: absolute; z-index: 3; }
.corner.tl { top: 0; left: 0; } .corner.tr { top: 0; right: 0; } .corner.bl { bottom: 0; left: 0; } .corner.br { bottom: 0; right: 0; }
.content { position: absolute; top: 17mm; bottom: 23mm; left: 18mm; right: 18mm; font-family: "Comic Neue", "Comic Sans MS", cursive; color: #1a1a1a; font-size: 12.5pt; line-height: 1.32; }
.wordart { display: block; margin: -4mm auto -6mm; overflow: visible; }
.family { font-family: "Bungee Shade", "Mountains", cursive; font-size: 40px; text-align: center; line-height: 1; margin: 0 0 0.25em; white-space: nowrap; }
.family span { display: inline-block; }
.ribbon { position: relative; margin: 0 6mm 0.6em; background: #e3001b; color: #fff6b0; text-align: center; font-family: "Swanky", cursive; font-size: 15px; white-space: nowrap; padding: 0.25em 0.6em; border: 0.7mm solid #1a1a1a; box-shadow: 3px 3px 0 #1a1a1a; }
.ribbon:before, .ribbon:after { content: ""; position: absolute; top: 0.4em; width: 0; height: 0; border: 0.85em solid #a80014; z-index: -1; }
.ribbon:before { left: -1.2em; border-left-color: transparent; }
.ribbon:after { right: -1.2em; border-right-color: transparent; }
.cols { display: flex; gap: 6mm; }
.main { flex: 1 1 62%; min-width: 0; }
.side { flex: 0 0 36%; position: relative; }
.greeting { font-family: "Pacifico", cursive; font-size: 1.45em; color: #0a8a2a; margin: 0.1em 0 0.25em; line-height: 1.25; text-shadow: 1px 1px 0 #ffe600; }
.opener { text-align: center; font-size: 1.02em; margin: 0 0 0.6em; }
.opener:first-letter { font-family: "Lobster", cursive; float: left; font-size: 3.6em; line-height: 0.85; margin: 0.04em 0.08em 0 0; color: #e3001b; text-shadow: 2px 2px 0 #ffe600, 4px 4px 0 #1a1a1a; }
h2 { font-family: "Candy", cursive; font-weight: normal; font-size: 1.55em; margin: 0.45em 0 0.15em; line-height: 1.1; text-shadow: 2px 2px 0 #ffe600, 3px 3px 0 #1a1a1a; }
.s0 h2 { color: #e3001b; } .s1 h2 { color: #0a8a2a; } .s2 h2 { color: #1a6bff; } .s3 h2 { color: #b31aff; } .s4 h2 { color: #ff6a00; }
.sec p { margin: 0; text-align: justify; }
.sec.boxed { border: 0.8mm dashed #e3001b; background: #fff4f6; padding: 0.3em 0.6em 0.5em; margin-top: 0.5em; transform: rotate(-0.8deg); }
.burst { position: relative; width: 100%; padding: 31% 22% 30%; margin-top: 2mm; }
.burst-bg { position: absolute; inset: 0; width: 100%; height: 100%; filter: drop-shadow(4px 5px 0 #1a1a1a); }
.burst-in { position: relative; text-align: center; transform: rotate(-4deg); font-size: 0.86em; }
.burst-title { font-family: "Swanky", cursive; color: #e3001b; font-size: 1.15em; line-height: 1; margin-bottom: 0.25em; }
.num { margin: 0.12em 0; line-height: 1.05; }
.num b { font-family: "Bungee Shade", cursive; font-weight: normal; color: #0a8a2a; font-size: 1.5em; display: block; }
.num span { font-size: 0.72em; display: block; }
.sticker { position: absolute; z-index: 2; font-family: "Bungee Shade", cursive; color: #e3001b; background: #ffe600; border: 0.8mm solid #1a1a1a; border-radius: 50%; padding: 0.7em 0.5em; transform: rotate(14deg); box-shadow: 3px 3px 0 #1a1a1a; font-size: 0.95em; text-align: center; line-height: 1; }
.polaroids { position: relative; height: 70mm; margin-top: 4mm; }
.polaroid { position: absolute; width: 44mm; background: #fff; padding: 2.5mm 2.5mm 7mm; border: 0.3mm solid #ccc; box-shadow: 3px 4px 0 rgba(0,0,0,.35); }
.polaroid img { width: 100%; height: 36mm; object-fit: cover; display: block; }
.polaroid i { position: absolute; left: 0; right: 0; bottom: 1.2mm; text-align: center; font-family: "Pacifico", cursive; font-style: normal; font-size: 0.7em; }
.tape { position: absolute; top: -3mm; left: 14mm; width: 16mm; height: 6mm; background: rgba(255, 230, 0, .65); transform: rotate(-6deg); }
.clips { display: flex; justify-content: space-around; align-items: center; margin-top: 2mm; }
.clip { display: inline-block; overflow: visible; }
.p2 .content { display: flex; flex-direction: column; bottom: 64mm; }
.cols2 { display: flex; gap: 6mm; flex: 1 1 auto; min-height: 0; }
.cols2 > div { flex: 1 1 50%; min-width: 0; }
.cols2 .right { border-left: 1.2mm dotted #0a8a2a; padding-left: 5mm; display: flex; flex-direction: column; }
.cols2 .fill { flex: 1 1 auto; display: flex; flex-wrap: wrap; align-items: center; justify-content: center; align-content: center; gap: 2mm; min-height: 0; overflow: hidden; }
.pet { position: relative; background: #fff; border: 0.8mm solid #1a1a1a; border-radius: 6mm; padding: 0.4em 0.7em 0.6em; margin: 0.7em 0 1.2em; box-shadow: 4px 4px 0 #1a6bff; }
.pet:after { content: ""; position: absolute; bottom: -5mm; left: 10mm; border: 2.6mm solid transparent; border-top: 3mm solid #1a1a1a; }
.pet h2 { color: #ff6a00; margin-top: 0.1em; }
.paws { display: flex; gap: 2mm; margin: 0 0 0.2em; } .paws svg { width: 1.6em; height: 1.6em; }
.ahead { background: #eaffea; border: 0.8mm solid #0a8a2a; padding: 0.4em 0.7em 0.6em; margin: 0.6em 0; transform: rotate(0.7deg); }
.ahead h2 { color: #0a8a2a; margin-top: 0.1em; }
.ps { font-family: "Pacifico", cursive; color: #b31aff; font-size: 1.02em; margin: 0.6em 0; line-height: 1.35; }
.signoff { margin-top: 0.6em; }
.signoff .sign { font-family: "Pacifico", cursive; font-size: 1.5em; color: #e3001b; line-height: 1.2; text-shadow: 1px 1px 0 #ffe600; }
.footer-art { position: absolute; left: 18mm; right: 18mm; bottom: 19mm; text-align: center; font-size: 15px; } .footer-art .wordart { margin: 0 auto -4mm; }
.footer-art .line2 { font-family: "Swanky", cursive; font-size: 1.9em; line-height: 1.1; margin-top: -0.2em; white-space: nowrap; }
.footer-art .line2 span { display: inline-block; }
.vol { position: absolute; bottom: 8.5mm; left: 0; right: 0; text-align: center; font-family: "Swanky", cursive; font-size: 9pt; color: #1a1a1a; }
"""

FIT = """
document.fonts.ready.then(function(){
  document.querySelectorAll('.family').forEach(function(f){
    var size = parseFloat(getComputedStyle(f).fontSize), n = 0;
    while (f.scrollWidth > f.clientWidth + 1 && n < 80) { size -= 0.5; f.style.fontSize = size + 'px'; n++; }
  });
  document.querySelectorAll('.content').forEach(function(c){
    function over(){ return c.scrollHeight > c.clientHeight + 1; }
    var lo = 8, hi = 22;
    for (var i = 0; i < 14; i++) {
      var mid = (lo + hi) / 2; c.style.fontSize = mid + 'px';
      if (over()) { hi = mid; } else { lo = mid; }
    }
    c.style.fontSize = lo + 'px';
  });
  document.body.setAttribute('data-fitted', '1');
});
"""


PAW = ('<svg viewBox="0 0 40 40"><g fill="#8a5a2b" stroke="#1a1a1a" stroke-width="1.5">'
       '<ellipse cx="20" cy="27" rx="10" ry="8"/><ellipse cx="8" cy="15" rx="4" ry="5"/><ellipse cx="16" cy="9" rx="4" ry="5"/>'
       '<ellipse cx="25" cy="9" rx="4" ry="5"/><ellipse cx="32" cy="15" rx="4" ry="5"/></g></svg>')


def _corners(uid: str) -> str:
    return "".join(
        f'<div class="corner {pos}">{clipart.holly(f"{uid}{pos}", 105, rot)}</div>'
        for pos, rot in (("tl", -40), ("tr", 50), ("bl", -130), ("br", 140))
    )


def _paras(text: str) -> str:
    return f"<p>{esc(text)}</p>"


def render(letter: Letter) -> str:
    """The whole letter as one self-contained HTML document (fonts and photos inlined)."""
    css = _fonts_css() + CSS.replace("SNOW", SNOW_BG)
    secs = letter.sections
    first, rest = secs[:2], secs[2:]

    nums = "".join(f'<div class="num"><b>{esc(n.figure)}</b><span>{esc(n.label)}</span></div>' for n in letter.numbers)
    side = [
        f'<div class="burst">{clipart.starburst()}<div class="burst-in"><div class="burst-title">The Year in Numbers!</div>{nums}</div></div>'
    ]
    if letter.photos:
        spots = [(0, 0, -7), (22, 26, 6), (2, 44, -3)]
        pols = []
        for i, (mime, data, cap) in enumerate(letter.photos[:3]):
            x, y, r = spots[i]
            src = f"data:{esc(mime)};base64,{base64.b64encode(data).decode()}"
            pols.append(f'<div class="polaroid" style="left:{x}mm;top:{y}mm;transform:rotate({r}deg)"><div class="tape"></div><img src="{src}" alt=""><i>{esc(clean(cap, LIMITS["caption"]))}</i></div>')
        side.append(f'<div class="polaroids">{"".join(pols)}</div>')
    else:
        side.append(f'<div class="clips">{clipart.snowman("sm", 120, -4)}{clipart.gift("gf", 84, 8)}</div>'
                    f'<div class="clips">{clipart.bell("bl", 78, -12)}{clipart.candy_cane("cc", 84, 14)}{clipart.bauble("bb", 64, 6)}</div>')

    main = [
        f'<div class="greeting">{esc(letter.greeting)}</div>',
        f'<div class="opener">{esc(letter.opener)}</div>',
    ]
    for i, s in enumerate(first):
        main.append(f'<div class="sec s{i}"><h2>{esc(s.heading)}</h2>{_paras(s.body)}</div>')

    page1 = f"""<section class="page p1">{_corners("a")}<div class="frame"></div>
<div class="content">
  {_wordart_arch("Season's Greetings", "m1")}
  <div class="family">{_wave_title(letter.family)}</div>
  <div class="ribbon">&#9733; Christmas {letter.year} &#9733; The Annual Family Newsletter &#9733; Vol. {letter.volume} &#9733;</div>
  <div class="cols"><div class="main">{"".join(main)}</div><div class="side">{"".join(side)}
    <div class="sticker" style="right:-4mm;top:-9mm">HO<br>HO<br>HO!</div></div></div>
</div><div class="vol">~ page 1 of 2 ~ please turn over ~ there is MORE ~</div></section>"""

    left, right = [], []
    for i, s_ in enumerate(rest):
        left.append(f'<div class="sec s{i + 2}{" boxed" if i == 1 else ""}"><h2>{esc(s_.heading)}</h2>{_paras(s_.body)}</div>')
    if letter.pet_name and letter.pet_text:
        left.append(f'<div class="pet"><h2>{esc(letter.pet_name)}&#8217;s Corner</h2><div class="paws">{PAW * 3}</div>{_paras(letter.pet_text)}</div>')
    if letter.ahead:
        right.append(f'<div class="ahead"><h2>Looking Ahead to {letter.year + 1}!</h2>{_paras(letter.ahead)}</div>')
    if letter.ps:
        right.append(f'<div class="ps">{esc(letter.ps)}</div>')
    right.append(f'<div class="signoff">{esc(letter.sign_off)}<div class="sign">{esc(letter.signature)}</div></div>')
    right.append(f'<div class="fill">{clipart.star("st", 64, -10)}{clipart.snowman("sm2", 110, 5)}{clipart.gift("g2", 70, -6, "#e3001b", "#ffe600")}'
                 f'{clipart.bell("bl2", 66, 10)}{clipart.star("st2", 52, 18)}</div>')
    footer = (f'<div class="footer-art">{_wordart_arch("Merry Christmas", "f1", 700, 150, "Lobster", 88)}'
              f'<div class="line2">{_wave_title("& a Prosperous " + str(letter.year + 1) + "!!!")}</div></div>')
    p2 = [f'<div class="cols2"><div class="left">{"".join(left)}</div><div class="right">{"".join(right)}</div></div>']

    page2 = f"""<section class="page p2">{_corners("b")}<div class="frame"></div>
<div class="content">{"".join(p2)}</div>{footer}
<div class="vol">~ page 2 of 2 ~ printed with love on the family printer ~ no trees were consulted ~</div></section>"""

    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{esc(letter.family)} Newsletter</title>
<style>{css}</style></head><body>{page1}{page2}<script>{FIT}</script></body></html>"""
