"""The Brag Letter's mail loop.

Anyone (DMARC passing) can email their year and get their own letter back:
- text only: attachments from strangers are never opened;
- the reply goes only to the authenticated From address, in the same thread;
- two letters per address per day, a cap on letters per day, and a daily budget.

The owner (one address, DMARC passing) keeps a year of brags and photos and
mails the finished letter to the family list with one word.
"""

from __future__ import annotations

import base64
import html
import io
import json
import os
import sys
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

from . import box as boxmod
from . import letter as lt
from . import mail, net, render, store, writer

DATA = Path(os.environ.get("BRAG_DATA", str(Path.home() / "data")))


@dataclass
class Config:
    inbox: str
    owner: str = ""
    family_list: list[str] = field(default_factory=list)
    volume: int = 1
    year: int = 2026
    per_sender: int = 2
    per_day: int = 80
    budget_usd: float = 0.50
    poll_seconds: int = 20

    @classmethod
    def load(cls, path: Path) -> "Config":
        d = json.loads(path.read_text())
        c = cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        c.owner = c.owner.lower()
        c.family_list = [a.lower() for a in c.family_list]
        return c


def secret() -> bytes:
    p = DATA / "secret.key"
    if not p.exists():
        p.write_bytes(os.urandom(32))
        p.chmod(0o600)
    return p.read_bytes()


# ---------------------------------------------------------------- the emails

def _email_html(title: str, lines: list[str]) -> str:
    """A small, fixed, gloriously tacky email. Every line is escaped text."""
    body = "".join(f'<p style="margin:0 0 12px">{html.escape(x)}</p>' for x in lines)
    return f"""<!doctype html><html><body style="margin:0;background:#0a8a2a;padding:18px 0">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="background:#fffdf0;border:8px dashed #e3001b;font-family:'Comic Sans MS','Comic Neue',cursive;color:#1a1a1a">
<tr><td style="background:#e3001b;color:#ffe600;text-align:center;font-size:30px;font-weight:bold;padding:14px;letter-spacing:2px">&#9733; {html.escape(title)} &#9733;</td></tr>
<tr><td style="padding:22px 26px 8px;font-size:17px;line-height:1.45">{body}</td></tr>
<tr><td style="text-align:center;font-size:26px;padding:4px 0 16px;color:#0a8a2a">&#10052; &#127873; &#10052; &#127876; &#10052; &#127873; &#10052;</td></tr>
<tr><td style="background:#ffe600;text-align:center;font-size:13px;padding:8px">The Brag Letter &middot; a personal agent on Fly.io Sprites</td></tr>
</table></td></tr></table></body></html>"""


def _att(name: str, data: bytes, ctype: str) -> dict:
    return {"filename": name, "content_type": ctype, "content": base64.b64encode(data).decode()}


def _filename(family: str) -> str:
    safe = "".join(c for c in family if c.isalnum() or c in " -").strip() or "Family"
    return f"{safe} Christmas Newsletter 2026"


HOW = ("Tell me about your year: who did what, any triumphs, any disasters, the pet. "
       "Three or four sentences is plenty. Reply to this email or send a new one.")


# ---------------------------------------------------------------- the agent

class Agent:
    def __init__(self, cfg: Config, inbox: mail.Inbox, st: store.Store, bx: boxmod.Box | None,
                 write=writer.write, to_pdf=render.to_pdf, to_pngs=render.pdf_to_pngs):
        self.cfg, self.inbox, self.st, self.box = cfg, inbox, st, bx
        self.write, self.to_pdf, self.to_pngs = write, to_pdf, to_pngs

    def log(self, **kv) -> None:
        print(json.dumps({"t": round(time.time()), **kv}), flush=True)

    def run_once(self) -> int:
        n = 0
        for summary in self.inbox.unseen():
            mid = summary.get("message_id") or summary.get("id")
            if not mid or self.st.handled(mid):
                continue
            self.st.mark(mid, "started")        # before acting: a crash never loops a reply
            try:
                self.inbox.mark_seen(mid)
                outcome = self.handle(mid, self.inbox.message(mid))
            except Exception as e:  # noqa: BLE001 - one bad message must not stop the loop
                outcome = f"error: {type(e).__name__}"
                self.log(event="error", mid=mid, error=type(e).__name__, trace=traceback.format_exc()[-600:])
            self.st.mark(mid, outcome)
            n += 1
        return n

    def handle(self, mid: str, msg: dict) -> str:
        sender = mail.identify(msg)
        if not sender.address or not sender.authenticated:
            self.log(event="ignored", mid=mid, why=sender.why)
            return f"ignored: {sender.why}"
        if sender.address == self.inbox.inbox.lower():
            return "ignored: own address"
        if self.cfg.owner and sender.address == self.cfg.owner:
            return self.owner(mid, msg, sender)
        return self.stranger(mid, msg, sender)

    # ------------------------------------------------------------ anyone

    def stranger(self, mid: str, msg: dict, sender: mail.Sender) -> str:
        addr = sender.address
        letters, notices = self.st.used(addr)
        if letters >= self.cfg.per_sender:
            if notices == 0:
                self.st.count(addr, notice=True)
                self._reply(mid, addr, "Two letters a day!", [
                    "You've had two letters from me today, which is more bragging than most families manage in a decade.",
                    "Come back tomorrow with more news!"], [])
                return "limit: per sender (told once)"
            return "limit: per sender"
        usd, today_letters = self.st.spent_today()
        if usd >= self.cfg.budget_usd or today_letters >= self.cfg.per_day:
            if notices == 0:
                self.st.count(addr, notice=True)
                self._reply(mid, addr, "Out of ink!", [
                    "The family printer has run out of ink for today: I've written as many letters as I can afford.",
                    "Please try again tomorrow. I'll be here, with fresh ink and fresh exclamation marks!!!"], [])
            return "limit: daily budget"
        material = " ".join(f"{msg.get('subject') or ''}\n{mail.text_of(msg)}".split())
        if len(material) < 20:
            self.st.count(addr, notice=True)
            self._reply(mid, addr, "Tell me more!", ["I'd love to write your family newsletter, but I need a little news first.", HOW], [])
            return "asked for more"
        fields, usage = self.write(material, sender.name)
        L = lt.from_dict(fields, year=self.cfg.year, volume=1)
        pdf = self.to_pdf(lt.render(L))
        pngs = self.to_pngs(pdf)
        self.st.add_spend(float(usage.get("cost") or 0))
        self.st.count(addr, letter=True)
        name = _filename(L.family)
        atts = [_att(f"{name}.pdf", pdf, "application/pdf")] + [_att(f"{name} - page {i}.png", p, "image/png") for i, p in enumerate(pngs[:2], 1)]
        self._reply(mid, addr, f"Season's Greetings from {L.family}!", [
            f"Here it is: {_the(L.family)} Christmas Newsletter, ready for the family printer. It's attached as a PDF, with a picture of each page.",
            "Want another? Reply with more news (up to two letters a day).",
            "I used your words only to write this letter. I don't keep them."], atts)
        self.log(event="letter", mid=mid, cost=usage.get("cost"), pages=len(pngs))
        return "letter sent"

    def _reply(self, mid: str, to: str, title: str, lines: list[str], atts: list[dict]) -> None:
        self.inbox.reply(mid, to, "\n\n".join(lines) + "\n\nThe Brag Letter, a personal agent on Fly.io Sprites",
                         _email_html(title, lines), atts, mail.key(mid, "reply"))

    # ------------------------------------------------------------ the owner

    def owner(self, mid: str, msg: dict, sender: mail.Sender) -> str:
        subject = (msg.get("subject") or "").strip()
        text = mail.text_of(msg).strip()
        first = (subject or text.split("\n", 1)[0]).strip().lower().strip(".!? ")
        cmd = first.split()[0] if first else ""
        if cmd == "help" or (not subject and not text):
            self._reply(mid, sender.address, "How to brag", [
                f"Email me anything that happened this year, with photos if you like: I keep it as a brag and file the photos in {self._photos_at()}.",
                f"letter: I write this year's newsletter from your brags and photos, save it in {self._letters_at()}, and send you a preview.",
                "send: I mail the latest letter to everyone on your family list.",
                "notes: what I have so far. clear: start a new year."], [])
            return "owner: help"
        if cmd in ("letter", "draft"):
            return self._draft(mid, sender)
        if cmd == "send":
            return self._send(mid, sender)
        if cmd == "notes":
            notes = self.st.notes()
            lines = [f"I have {len(notes)} brag(s) for this year."] + [f"{i}. {n[:140]}" for i, n in enumerate(notes[-10:], max(1, len(notes) - 9))]
            self._reply(mid, sender.address, "Your brags so far", lines, [])
            return "owner: notes"
        if cmd == "clear":
            n = self.st.archive_notes()
            self._reply(mid, sender.address, "A fresh year!", [f"I've put away {n} brag(s). Here's to a new year of things to brag about!"], [])
            return "owner: clear"
        saved = self._save_photos(mid, msg)
        n = self.st.add_note(" ".join(f"{subject}. {text}".split())[:1500])
        lines = [f"Noted! That's brag number {n} for this year."]
        if saved:
            lines.append(f"I filed {saved} photo(s) in {self._photos_at()}.")
        lines.append("Email \"letter\" whenever you want to see this year's newsletter.")
        self._reply(mid, sender.address, "Brag received!", lines, [])
        return "owner: note"

    def _photos_at(self) -> str:
        return getattr(self.box, "photos_at", "your files")

    def _letters_at(self) -> str:
        return getattr(self.box, "letters_at", "your files")

    def _save_photos(self, mid: str, msg: dict) -> int:
        if not self.box:
            return 0
        folders, saved = None, 0
        for a in (msg.get("attachments") or [])[:5]:
            name = str(a.get("filename") or "photo")
            ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
            if ext not in boxmod.IMAGE_TYPES:
                continue
            data = self.inbox.attachment_bytes(mid, a.get("attachment_id") or a.get("id"), 8_000_000)
            if not (data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n")):
                continue
            folders = folders or self.box.folders()
            safe = "".join(c for c in name if c.isalnum() or c in " ._-")[:80] or f"photo{ext}"
            self.box.upload(folders["photos"], safe, data, boxmod.IMAGE_TYPES[ext])
            saved += 1
        return saved

    def _photos(self) -> list[tuple[str, bytes, str]]:
        if not self.box:
            return []
        f = self.box.folders()
        out = []
        for e in self.box.photos(f["photos"]):
            data = shrink(self.box.download(e["id"]))
            cap = e["name"].rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
            out.append(("image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png", data, cap))
        return out

    def _draft(self, mid: str, sender: mail.Sender) -> str:
        notes = self.st.notes()
        if not notes:
            self._reply(mid, sender.address, "No brags yet!", ["I don't have any brags for this year yet. Email me some news first!"], [])
            return "owner: no notes"
        fields, usage = self.write("\n".join(f"- {n}" for n in notes), sender.name)
        L = lt.from_dict(fields, year=self.cfg.year, volume=self.cfg.volume)
        L.photos = self._photos()
        pdf = self.to_pdf(lt.render(L))
        pngs = self.to_pngs(pdf)
        self.st.add_spend(float(usage.get("cost") or 0), letters=0)
        name = _filename(L.family)
        box_id = ""
        if self.box:
            box_id = self.box.upload(self.box.folders()["letters"], f"{name} (draft).pdf", pdf, "application/pdf")
        d = self.st.add_draft(L.family, pdf, box_id)
        atts = [_att(f"{name}.pdf", pdf, "application/pdf")] + [_att(f"{name} - page {i}.png", p, "image/png") for i, p in enumerate(pngs[:2], 1)]
        lines = [f"Here's draft {d} of this year's newsletter, from {len(notes)} brag(s) and {len(L.photos)} photo(s)."]
        if box_id:
            lines.append(f"It's saved in {self._letters_at()}.")
        lines.append(f"Reply \"send\" and I'll mail it to the {len(self.cfg.family_list)} people on your family list. Or email \"letter\" again for a fresh draft.")
        self._reply(mid, sender.address, "Your newsletter is ready!", lines, atts)
        return "owner: draft"

    def _send(self, mid: str, sender: mail.Sender) -> str:
        d = self.st.latest_draft()
        if not d:
            self._reply(mid, sender.address, "Nothing to send yet", ["Email \"letter\" first, and I'll write you a draft."], [])
            return "owner: no draft"
        did, family, pdf, sent = d
        if sent:
            self._reply(mid, sender.address, "Already sent!", [f"Draft {did} already went out. Email \"letter\" for a new one."], [])
            return "owner: already sent"
        name = _filename(family)
        ok = 0
        for to in self.cfg.family_list:
            lines = [f"Season's Greetings! {family} wanted you to have this year's newsletter.", "It's attached, ready for printing and putting on the fridge."]
            self.inbox.send(to, f"Season's Greetings from {family}!", "\n\n".join(lines), _email_html(f"Season's Greetings from {family}!", lines),
                            [_att(f"{name}.pdf", pdf, "application/pdf")], mail.key(str(did), to))
            ok += 1
        self.st.mark_sent(did)
        self._reply(mid, sender.address, "Sent!", [f"Draft {did} is on its way to {ok} people. Merry Christmas!"], [])
        return f"owner: sent to {ok}"


def _the(family: str) -> str:
    """'the Wanjiru Family', whether or not the model wrote 'The Wanjiru Family'."""
    return "the " + (family[4:] if family.lower().startswith("the ") else family)


def shrink(data: bytes, px: int = 1100) -> bytes:
    """Make an owner's photo small enough for a newsletter, with Pillow when it's installed."""
    try:
        from PIL import Image
    except ImportError:
        return data
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        im.thumbnail((px, px))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=82)
        return out.getvalue()


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    cfg = Config.load(DATA / "config.json")
    st = store.Store(DATA / "brag.db", secret())
    inbox = mail.Inbox(net.gateway("agentmail"), cfg.inbox)
    try:
        bx = boxmod.Box(net.gateway("box"))
    except RuntimeError:  # no Box connector: keep photos and letters on this Sprite's own disk
        bx = boxmod.Shelf(DATA / "shelf")
    agent = Agent(cfg, inbox, st, bx)
    once = "--once" in sys.argv
    while True:
        try:
            n = agent.run_once()
            if n:
                agent.log(event="pass", handled=n)
        except Exception as e:  # noqa: BLE001
            agent.log(event="loop_error", error=type(e).__name__, detail=str(e)[:200])
        if once:
            return
        time.sleep(cfg.poll_seconds)


if __name__ == "__main__":
    main()
