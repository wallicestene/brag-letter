"""The public page: GET only, no script, no third-party anything.

Its only live data is two counts from the agent's database, read-only.
"""

from __future__ import annotations

import argparse
import html
import sqlite3
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import clipart
from .letter import RAINBOW, SNOW_BG

HERE = Path(__file__).parent
DOCS = HERE.parent.parent / "docs"
ADDRESS = "bragletter@agentmail.to"
REPO = "https://github.com/wallicestene/brag-letter"

FONTS = {
    "comic.ttf": "ComicNeue-Regular.ttf", "comicb.ttf": "ComicNeue-Bold.ttf", "mountains.ttf": "MountainsofChristmas-Bold.ttf",
    "candy.ttf": "EmilysCandy-Regular.ttf", "lobster.ttf": "Lobster-Regular.ttf", "pacifico.ttf": "Pacifico-Regular.ttf",
    "bungee.ttf": "BungeeShade-Regular.ttf", "swanky.ttf": "FontdinerSwanky-Regular.ttf",
}
FILES = {"/sample-1.png": ("sample-page1.png", "image/png"), "/sample-2.png": ("sample-page2.png", "image/png"),
         "/sample.pdf": ("sample-letter.pdf", "application/pdf")}

CSP = "default-src 'none'; img-src 'self' data:; style-src 'self'; style-src-attr 'unsafe-inline'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"

MAILTO = "mailto:" + ADDRESS + "?" + urllib.parse.urlencode({
    "subject": "My year",
    "body": "Who did what this year? Any triumphs? Any disasters? Tell me about the pet!\n\n",
}, quote_via=urllib.parse.quote)

CSS = """
@font-face{font-family:Comic;src:url(/fonts/comic.ttf)} @font-face{font-family:ComicB;src:url(/fonts/comicb.ttf)}
@font-face{font-family:Mountains;src:url(/fonts/mountains.ttf)} @font-face{font-family:Candy;src:url(/fonts/candy.ttf)}
@font-face{font-family:Lobster;src:url(/fonts/lobster.ttf)} @font-face{font-family:Pacifico;src:url(/fonts/pacifico.ttf)}
@font-face{font-family:Bungee;src:url(/fonts/bungee.ttf)} @font-face{font-family:Swanky;src:url(/fonts/swanky.ttf)}
*{box-sizing:border-box} html{background:#0a8a2a}
body{margin:0;font-family:Comic,"Comic Sans MS",cursive;color:#1a1a1a;font-size:19px;line-height:1.45;
 background:#0a8a2a repeating-linear-gradient(45deg,#0a8a2a 0 26px,#0c7a27 26px 52px)}
a{color:#c4001a}
.sheet{max-width:1080px;margin:28px auto;background:#fffdf0 url("SNOW");position:relative;padding:44px 56px 40px;
 border:22px solid transparent;border-image:repeating-linear-gradient(45deg,#e3001b 0 14px,#fff 14px 28px,#0a8a2a 28px 42px,#fff 42px 56px) 36;
 outline:5px solid #1a1a1a;outline-offset:-5px}
.corner{position:absolute;z-index:3}.tl{top:-44px;left:-44px}.tr{top:-44px;right:-44px}.bl{bottom:-44px;left:-44px}.br{bottom:-44px;right:-44px}
.wordart{display:block;width:100%;max-width:900px;margin:0 auto -18px;overflow:visible}
h1{margin:0;font-size:0}
.sub{text-align:center;font-family:Bungee,cursive;font-size:30px;line-height:1.15;margin:0 0 18px}
.sub span{display:inline-block}.sub .w{white-space:nowrap;margin:0 .12em}
.ticker{overflow:hidden;white-space:nowrap;background:#e3001b;color:#ffe600;border:4px solid #1a1a1a;box-shadow:6px 6px 0 #1a1a1a;
 font-family:Swanky,cursive;font-size:20px;padding:8px 0;margin:0 0 34px}
.ticker span{display:inline-block;animation:tick 40s linear infinite}
@keyframes tick{to{transform:translateX(-50%)}}
.try{display:flex;gap:34px;align-items:center;margin-bottom:30px}
.burst{position:relative;flex:0 0 470px;padding:96px 70px 92px;text-align:center}
.burst .burst-bg{position:absolute;inset:0;width:100%;height:100%;filter:drop-shadow(8px 9px 0 #1a1a1a);animation:wob 2.4s ease-in-out infinite}
@keyframes wob{50%{transform:rotate(3deg) scale(1.03)}}
.burst-in{position:relative;transform:rotate(-5deg)}
.burst .kick{font-family:Swanky,cursive;color:#e3001b;font-size:26px;line-height:1}
.burst .addr{display:block;font-family:Bungee,cursive;font-size:27px;line-height:1.1;margin:10px 0 16px;color:#0a8a2a;text-decoration:none}
.btn{display:inline-block;font-family:Lobster,cursive;font-size:30px;color:#fff;background:#e3001b;border:4px solid #1a1a1a;border-radius:40px;
 padding:6px 26px 10px;box-shadow:5px 5px 0 #1a1a1a;text-decoration:none;transform:rotate(-2deg)}
.btn:hover,.btn:focus{background:#0a8a2a;transform:rotate(2deg) scale(1.06)}
.steps{flex:1;margin:0;padding:0;list-style:none}
.steps li{display:flex;gap:16px;align-items:center;margin:0 0 18px;font-size:21px}
.steps li svg{flex:0 0 70px;width:70px;height:70px}
.steps li b{font-family:Candy,cursive;font-weight:normal;font-size:26px;color:#e3001b;text-shadow:2px 2px 0 #ffe600,3px 3px 0 #1a1a1a}
h2{font-family:Candy,cursive;font-weight:normal;font-size:46px;line-height:1.05;margin:46px 0 14px;text-align:center;
 color:#1a6bff;text-shadow:3px 3px 0 #ffe600,5px 5px 0 #1a1a1a}
.sample{display:flex;gap:28px;justify-content:center;align-items:flex-start;margin:20px 0 10px}
.sample a{display:block;position:relative;background:#fff;padding:10px;box-shadow:7px 8px 0 rgba(0,0,0,.4);transition:transform .2s}
.sample a:first-child{transform:rotate(-3deg)}.sample a:last-child{transform:rotate(2.5deg);margin-top:30px}
.sample a:hover,.sample a:focus{transform:rotate(0) scale(1.03)}
.sample img{display:block;width:380px;height:auto}
.tape{position:absolute;top:-14px;left:40%;width:90px;height:28px;background:rgba(255,230,0,.7);transform:rotate(-4deg)}
.center{text-align:center}
.owner{display:flex;gap:30px;align-items:flex-start}
.owner .txt{flex:1}
.tree{flex:0 0 340px;background:#fff;border:4px dashed #0a8a2a;padding:16px 20px;font-family:ComicB,cursive;transform:rotate(1.5deg);box-shadow:6px 6px 0 #1a1a1a}
.tree div{white-space:nowrap;display:flex;align-items:center;gap:6px}
.tree svg{width:26px;height:20px;flex:0 0 26px}
.cmds{margin:10px 0 0;padding:0;list-style:none}
.cmds li{margin:0 0 8px}.cmds code{font-family:ComicB,cursive;background:#ffe600;border:2px solid #1a1a1a;padding:0 8px}
.counter{display:flex;gap:40px;justify-content:center;flex-wrap:wrap;margin:10px 0}
.counter div{text-align:center;font-family:Swanky,cursive;font-size:20px}
.odo{display:inline-flex;gap:3px;margin-top:6px}
.odo span{display:inline-block;width:38px;height:54px;line-height:54px;text-align:center;background:#1a1a1a;color:#3cff3c;font-family:Bungee,cursive;font-size:30px;border:3px solid #888;border-radius:4px}
.nice{columns:2;column-gap:40px;margin:0;padding-left:26px}
.nice li{margin:0 0 10px;break-inside:avoid}
.uc{display:flex;gap:18px;align-items:center;justify-content:center;margin:40px 0 6px}
footer{text-align:center;font-family:Swanky,cursive;font-size:16px;margin-top:14px}
.flakes{position:fixed;inset:0;pointer-events:none;z-index:9;overflow:hidden}
.flakes i{position:absolute;top:-40px;color:#fff;font-style:normal;text-shadow:0 0 3px #1a6bff;animation:fall linear infinite}
@keyframes fall{to{transform:translateY(110vh) rotate(360deg)}}
@media (max-width:900px){.sheet{padding:30px 20px;border-width:14px}.try,.owner,.sample{flex-direction:column;align-items:center}
 .burst{flex:none;width:100%;max-width:470px;padding:76px 50px 72px}.burst .kick{font-size:19px}.burst .addr{font-size:18px;margin:8px 0 12px}.btn{font-size:22px;padding:4px 18px 8px}.sample img{width:100%}.sample a{max-width:420px}.nice{columns:1}
 .sub{font-size:21px;line-height:1.55}h2{font-size:34px}.tree{flex:none;width:100%}.corner svg{width:64px;height:64px}.tl,.tr{top:-30px}.bl,.br{bottom:-30px}.tl,.bl{left:-30px}.tr,.br{right:-30px}}
@media (prefers-reduced-motion:reduce){.ticker span,.burst .burst-bg,.flakes i{animation:none}.flakes{display:none}}
""".replace("SNOW", SNOW_BG)


def _arch(text: str, uid: str) -> str:
    return f"""<svg class="wordart" viewBox="0 0 900 230" role="img" aria-label="{html.escape(text)}"><defs>
<linearGradient id="rb{uid}" x1="0" y1="0" x2="1" y2="0">{RAINBOW}</linearGradient>
<path id="arc{uid}" d="M 40 212 Q 450 -60 860 212"/>
<filter id="sh{uid}"><feDropShadow dx="7" dy="8" stdDeviation="0" flood-color="#1a1a1a"/></filter></defs>
<text font-family="Lobster" font-size="120" text-anchor="middle" filter="url(#sh{uid})" fill="url(#rb{uid})" stroke="#1a1a1a" stroke-width="4" paint-order="stroke">
<textPath href="#arc{uid}" startOffset="50%">{html.escape(text)}</textPath></text></svg>"""


def _wave(text: str) -> str:
    """Each letter bobs in its own colour; words never break in the middle."""
    import math
    colors = ["#e3001b", "#0a8a2a", "#ffb800", "#1a6bff", "#b31aff"]
    words, i = [], 0
    for w in text.split(" "):
        chars = []
        for c in w:
            chars.append(f'<span style="color:{colors[i % 5]};transform:translateY({round(math.sin(i * .8) * 5)}px)">{html.escape(c)}</span>')
            i += 1
        i += 1
        words.append(f'<span class="w">{"".join(chars)}</span>')
    return " ".join(words)


def _odo(n: int) -> str:
    return '<span class="odo">' + "".join(f"<span>{d}</span>" for d in f"{max(0, n):06d}") + "</span>"


def _flakes() -> str:
    spots = [(4, 9, 0, 22), (13, 13, 3, 16), (22, 11, 6, 26), (31, 15, 1, 18), (40, 10, 8, 24), (49, 14, 4, 14), (58, 12, 2, 28),
             (67, 16, 7, 18), (76, 11, 5, 22), (85, 13, 9, 16), (94, 15, 3, 24)]
    return '<div class="flakes" aria-hidden="true">' + "".join(
        f'<i style="left:{x}%;animation-duration:{d}s;animation-delay:-{dl}s;font-size:{s}px">&#10052;</i>' for x, d, dl, s in spots) + "</div>"


def page(letters: int, people: int) -> str:
    corners = "".join(f'<div class="corner {p}">{clipart.holly("w" + p, 120, r)}</div>' for p, r in (("tl", -40), ("tr", 50), ("bl", -130), ("br", 140)))
    ticker = (" &#9733; NOW WITH 400% MORE EXCLAMATION MARKS!!! &#9733; YOUR CHILDREN ARE ALL GENIUSES &#9733; GRANITE COUNTERTOPS, SINCE YOU ASKED "
              "&#9733; THE PET GETS ITS OWN COLUMN &#9733; THE GUTTERS WILL BE MENTIONED &#9733; FREE!!! &#9733; ")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Brag Letter: your family's Christmas newsletter, written for you</title>
<meta name="description" content="Email your year to {ADDRESS} and get back your family's Christmas newsletter, gloriously tacky, as a PDF.">
<link rel="stylesheet" href="/style.css"></head><body>{_flakes()}
<div class="sheet">{corners}
<h1>The Brag Letter</h1>{_arch("The Brag Letter", "h")}
<p class="sub">{_wave("Your family's Christmas newsletter,")}<br>{_wave("written for you!!!")}</p>
<div class="ticker" aria-hidden="true"><span>{ticker * 2}</span></div>

<section class="try" aria-label="Try it">
<div class="burst">{clipart.starburst(20, 470, 470)}<div class="burst-in">
<div class="kick">Email your year to</div><a class="addr" href="{html.escape(MAILTO)}">bragletter<wbr>@agentmail.to</a>
<a class="btn" href="{html.escape(MAILTO)}">Write my letter!</a></div></div>
<ul class="steps">
<li>{clipart.gift("s1", 70, -8)}<span><b>Tell it about your year.</b> Who did what, the triumphs, the disasters, the pet. Three sentences is plenty.</span></li>
<li>{clipart.bell("s2", 66, 10)}<span><b>It writes the letter.</b> Every humblebrag, every exclamation mark, a P.S. about the gutters.</span></li>
<li>{clipart.star("s3", 66, -12)}<span><b>Your newsletter comes back</b> in about a minute, as a PDF ready for the family printer, with a picture of each page.</span></li>
</ul></section>

<h2>A letter we prepared earlier</h2>
<div class="sample"><a href="/sample.pdf"><div class="tape"></div><img src="/sample-1.png" width="744" height="1053" alt="Page one of a sample newsletter from the fictional Mwangi family: rainbow WordArt saying Season's Greetings, a candy-cane border, holly in the corners, and a starburst of the Year in Numbers."></a>
<a href="/sample.pdf"><div class="tape"></div><img src="/sample-2.png" width="744" height="1053" alt="Page two: Biscuit the dog's corner, Looking Ahead to 2027, a P.S. about the gutters, and Merry Christmas in arched rainbow letters."></a></div>
<p class="center">The Mwangis are made up. Their gutters, sadly, are not. <a href="/sample.pdf">Download the PDF</a>.</p>

<h2>Your own brag letter, all year round</h2>
<div class="owner"><div class="txt">
<p>It's a personal agent too. All year, its owner emails it news as it happens, with photos. It files the photos in Box and keeps every brag. In December, one word turns the year into the letter.</p>
<ul class="cmds"><li><code>anything at all</code> keeps a brag, and files the photos in Box</li>
<li><code>letter</code> writes this year's newsletter, with three photos, saves it in Box, and sends a preview</li>
<li><code>send</code> mails it to everyone on the family list, once</li>
<li><code>notes</code> and <code>clear</code> list the year's brags and start a new year</li></ul></div>
<div class="tree"><div><svg viewBox="0 0 26 20" aria-hidden="true"><path d="M1 3h8l2 3h14v13H1z" fill="#ffc400" stroke="#1a1a1a" stroke-width="1.6"/></svg> Brag Letter/</div><div>&nbsp;&nbsp;&#9500;&#9472; <svg viewBox="0 0 26 20" aria-hidden="true"><path d="M1 3h8l2 3h14v13H1z" fill="#ffc400" stroke="#1a1a1a" stroke-width="1.6"/></svg> Photos/</div><div>&nbsp;&nbsp;&#9474;&nbsp;&nbsp;&nbsp;&#9492;&#9472; <svg viewBox="0 0 26 20" aria-hidden="true"><path d="M6 1h10l5 5v13H6z" fill="#fff" stroke="#1a1a1a" stroke-width="1.6"/><path d="M9 10h9M9 14h9" stroke="#e3001b" stroke-width="1.6"/></svg> giraffe-race.jpg</div><div>&nbsp;&nbsp;&#9492;&#9472; <svg viewBox="0 0 26 20" aria-hidden="true"><path d="M1 3h8l2 3h14v13H1z" fill="#ffc400" stroke="#1a1a1a" stroke-width="1.6"/></svg> Letters/</div><div>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&#9492;&#9472; <svg viewBox="0 0 26 20" aria-hidden="true"><path d="M6 1h10l5 5v13H6z" fill="#fff" stroke="#1a1a1a" stroke-width="1.6"/><path d="M9 10h9M9 14h9" stroke="#e3001b" stroke-width="1.6"/></svg> Mwangi Family 2026.pdf</div></div></div>

<h2>Families who have bragged so far</h2>
<div class="counter"><div>Letters written<br>{_odo(letters)}</div><div>Families bragging<br>{_odo(people)}</div></div>

<h2>How it stays nice</h2>
<ul class="nice">
<li>Your letter goes back only to the address you wrote from, and only when your email provider vouches for that address (DMARC).</li>
<li>Your words are used to write your letter, then forgotten. Only a scrambled tally of your address is kept, for the daily limit.</li>
<li>Two letters per address per day, and a daily budget, so nobody can run up a bill.</li>
<li>Attachments from strangers are never opened. Only the owner's photos go into Box.</li>
<li>The model writes text into a fixed template, and every word is escaped. The PDF is made by headless Chrome on the Sprite with no network at all.</li>
<li>The AgentMail, Box and OpenRouter keys live in Fly.io Sprites connectors. The Sprite never sees them.</li>
</ul>

<div class="uc">{clipart.snowman("u1", 90, -6)}<span style="font-family:Swanky,cursive;font-size:22px;background:repeating-linear-gradient(45deg,#ffe600 0 14px,#1a1a1a 14px 28px);padding:10px 16px;border:3px solid #1a1a1a"><span style="background:#ffe600;padding:2px 10px">This page is always under construction</span></span>{clipart.candy_cane("u2", 80, 14)}</div>
<footer>Best viewed with your reading glasses, at 800&times;600 &#9733; Runs on a <a href="https://fly.io/">Fly.io</a> Sprite &#9733; <a href="{REPO}">The code</a> &#9733; Made for Hack-mas 2026</footer>
</div></body></html>"""


def counts(db: Path) -> tuple[int, int]:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        letters = con.execute("SELECT COALESCE(SUM(letters),0) FROM spend").fetchone()[0]
        people = con.execute("SELECT COUNT(DISTINCT who) FROM usage WHERE letters > 0").fetchone()[0]
        con.close()
        return int(letters), int(people)
    except sqlite3.Error:
        return 0, 0


def make_handler(db: Path):
    class H(BaseHTTPRequestHandler):
        server_version = "brag"
        sys_version = ""

        def log_message(self, *a):  # no access logs: visitors' addresses are not kept
            pass

        def _send(self, code: int, body: bytes, ctype: str, cache: str = "no-cache") -> None:
            self.send_response(code)
            for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Content-Security-Policy", CSP),
                         ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("Cache-Control", cache),
                         ("Cross-Origin-Resource-Policy", "same-origin"), ("Permissions-Policy", "interest-cohort=()")):
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.urlsplit(self.path).path
            if path == "/":
                return self._send(200, page(*counts(db)).encode(), "text/html; charset=utf-8")
            if path == "/style.css":
                return self._send(200, CSS.encode(), "text/css; charset=utf-8", "public, max-age=600")
            if path.startswith("/fonts/") and path[7:] in FONTS:
                return self._send(200, (HERE / "fonts" / FONTS[path[7:]]).read_bytes(), "font/ttf", "public, max-age=86400")
            if path in FILES:
                name, ctype = FILES[path]
                return self._send(200, (DOCS / name).read_bytes(), ctype, "public, max-age=3600")
            return self._send(404, b"Not found. Much like the gutter-cleaning schedule.", "text/plain; charset=utf-8")

        do_HEAD = do_GET

    return H


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--db", default=str(Path.home() / "data" / "brag.db"))
    a = ap.parse_args()
    ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(Path(a.db))).serve_forever()


if __name__ == "__main__":
    main()
