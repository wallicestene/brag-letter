"""SQLite on the Sprite's disk: the owner's brags and drafts, and counts for strangers.

A stranger's words are never stored. Only a keyed hash of their address is kept,
for the daily limit, plus totals for the public page.
"""

from __future__ import annotations

import hashlib
import hmac
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, created REAL, text TEXT, archived INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS drafts (id INTEGER PRIMARY KEY, created REAL, family TEXT, pdf BLOB, box_id TEXT, sent REAL);
CREATE TABLE IF NOT EXISTS usage (day TEXT, who TEXT, letters INTEGER DEFAULT 0, notices INTEGER DEFAULT 0, PRIMARY KEY (day, who));
CREATE TABLE IF NOT EXISTS spend (day TEXT PRIMARY KEY, usd REAL DEFAULT 0, letters INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS handled (mid TEXT PRIMARY KEY, at REAL, outcome TEXT);
"""


def today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


class Store:
    def __init__(self, path: Path, secret: bytes):
        self.db = sqlite3.connect(str(path), isolation_level=None, timeout=30)
        self.db.executescript(SCHEMA)
        self.secret = secret

    def who(self, address: str) -> str:
        return hmac.new(self.secret, address.lower().encode(), hashlib.sha256).hexdigest()[:24]

    # --- messages already handled
    def handled(self, mid: str) -> bool:
        return self.db.execute("SELECT 1 FROM handled WHERE mid=?", (mid,)).fetchone() is not None

    def mark(self, mid: str, outcome: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO handled VALUES (?,?,?)", (mid, time.time(), outcome[:120]))

    # --- strangers
    def used(self, address: str) -> tuple[int, int]:
        r = self.db.execute("SELECT letters, notices FROM usage WHERE day=? AND who=?", (today(), self.who(address))).fetchone()
        return (r[0], r[1]) if r else (0, 0)

    def count(self, address: str, *, letter: bool = False, notice: bool = False) -> None:
        self.db.execute("INSERT OR IGNORE INTO usage (day, who) VALUES (?,?)", (today(), self.who(address)))
        self.db.execute("UPDATE usage SET letters=letters+?, notices=notices+? WHERE day=? AND who=?",
                        (int(letter), int(notice), today(), self.who(address)))

    def spent_today(self) -> tuple[float, int]:
        r = self.db.execute("SELECT usd, letters FROM spend WHERE day=?", (today(),)).fetchone()
        return (r[0], r[1]) if r else (0.0, 0)

    def add_spend(self, usd: float, letters: int = 1) -> None:
        self.db.execute("INSERT OR IGNORE INTO spend (day) VALUES (?)", (today(),))
        self.db.execute("UPDATE spend SET usd=usd+?, letters=letters+? WHERE day=?", (float(usd or 0), letters, today()))

    def totals(self) -> dict:
        letters = self.db.execute("SELECT COALESCE(SUM(letters),0) FROM spend").fetchone()[0]
        people = self.db.execute("SELECT COUNT(DISTINCT who) FROM usage WHERE letters > 0").fetchone()[0]
        return {"letters": int(letters), "people": int(people)}

    # --- the owner
    def add_note(self, text: str) -> int:
        self.db.execute("INSERT INTO notes (created, text) VALUES (?,?)", (time.time(), text))
        return self.db.execute("SELECT COUNT(*) FROM notes WHERE archived=0").fetchone()[0]

    def notes(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT text FROM notes WHERE archived=0 ORDER BY id")]

    def archive_notes(self) -> int:
        n = self.db.execute("SELECT COUNT(*) FROM notes WHERE archived=0").fetchone()[0]
        self.db.execute("UPDATE notes SET archived=1 WHERE archived=0")
        return n

    def add_draft(self, family: str, pdf: bytes, box_id: str) -> int:
        cur = self.db.execute("INSERT INTO drafts (created, family, pdf, box_id) VALUES (?,?,?,?)", (time.time(), family, pdf, box_id))
        return int(cur.lastrowid)

    def latest_draft(self) -> tuple[int, str, bytes, float | None] | None:
        r = self.db.execute("SELECT id, family, pdf, sent FROM drafts ORDER BY id DESC LIMIT 1").fetchone()
        return (r[0], r[1], r[2], r[3]) if r else None

    def mark_sent(self, draft_id: int) -> None:
        self.db.execute("UPDATE drafts SET sent=? WHERE id=?", (time.time(), draft_id))
