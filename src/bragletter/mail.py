"""AgentMail, through the Sprites gateway, and who really sent a message."""

from __future__ import annotations

import hashlib
import re
import urllib.parse
from dataclasses import dataclass

from . import net

SEEN = "brag-seen"


@dataclass
class Sender:
    address: str | None   # lower-case, or None when From is unusable
    name: str             # display name, for the family name only
    authenticated: bool   # DMARC passed for the From domain
    why: str


def parse_from(raw: object) -> tuple[str | None, str]:
    """(address, display name) from a From header; None unless it is one plain address."""
    s = str(raw or "").strip()
    m = re.fullmatch(r'\s*(?:"?([^"<]*?)"?\s*)?<([^<>\s]+)>\s*', s)
    name, addr = (m.group(1) or "", m.group(2)) if m else ("", s)
    addr = addr.strip().lower()
    local, at, domain = addr.rpartition("@")
    if not at or not local or "." not in domain or any(c in addr for c in " <>,;\"'()[]\\"):
        return None, ""
    return addr, " ".join(name.split())[:60]


def identify(msg: dict) -> Sender:
    addr, name = parse_from(msg.get("from", msg.get("from_")))
    if addr is None:
        return Sender(None, "", False, "From is missing or not a single address")
    auth = msg.get("authentication_results") or {}
    domain = addr.rpartition("@")[2]
    ok = auth.get("dmarc") == "pass" and (auth.get("dmarc_domain") or "").lower() == domain
    return Sender(addr, name, ok, "DMARC pass" if ok else f"DMARC {auth.get('dmarc', 'missing')} for {domain}")


def text_of(msg: dict) -> str:
    for key in ("extracted_text", "text"):
        if msg.get(key):
            return str(msg[key])
    h = msg.get("extracted_html") or msg.get("html") or ""
    return re.sub(r"<[^>]+>", " ", str(h))


def key(*parts: str) -> str:
    return "brag-" + hashlib.sha256("|".join(parts).encode()).hexdigest()[:40]


class Inbox:
    def __init__(self, base: str, inbox: str):
        self.base = base.rstrip("/") + "/v0"
        self.inbox = inbox
        self.ibase = f"{self.base}/inboxes/{urllib.parse.quote(inbox, safe='')}"

    def unseen(self, limit: int = 50) -> list[dict]:
        """Received messages not yet handled, oldest first. Its own sent mail is never new mail."""
        listing = net.get_json(f"{self.ibase}/messages?limit={int(limit)}&include_spam=true")
        items = [m for m in listing.get("messages", [])
                 if "received" in (m.get("labels") or []) and "sent" not in (m.get("labels") or [])
                 and SEEN not in (m.get("labels") or [])]
        return sorted(items, key=lambda m: m.get("timestamp", ""))

    def message(self, mid: str) -> dict:
        return net.get_json(f"{self.ibase}/messages/{urllib.parse.quote(mid, safe='')}")

    def mark_seen(self, mid: str) -> None:
        net.send_json("PATCH", f"{self.ibase}/messages/{urllib.parse.quote(mid, safe='')}", {"add_labels": [SEEN]})

    def reply(self, mid: str, to: str, text: str, html: str, attachments: list[dict], idem: str) -> dict:
        """Reply in the thread to `to` only: the authenticated From, never a planted Reply-To."""
        return net.send_json("POST", f"{self.ibase}/messages/{urllib.parse.quote(mid, safe='')}/reply",
                             {"to": [to], "text": text, "html": html, "reply_all": False, "attachments": attachments},
                             headers={"Idempotency-Key": idem[:256]}, timeout=120)

    def send(self, to: str, subject: str, text: str, html: str, attachments: list[dict], idem: str) -> dict:
        return net.send_json("POST", f"{self.ibase}/messages/send",
                             {"to": [to], "subject": subject, "text": text, "html": html, "attachments": attachments},
                             headers={"Idempotency-Key": idem[:256]}, timeout=120)

    def attachment_bytes(self, mid: str, att_id: str, max_bytes: int) -> bytes:
        info = net.get_json(f"{self.ibase}/messages/{urllib.parse.quote(mid, safe='')}/attachments/{urllib.parse.quote(att_id, safe='')}")
        data = net.request("GET", info["download_url"], timeout=120)
        if len(data) > max_bytes:
            raise ValueError("attachment too large")
        return data
