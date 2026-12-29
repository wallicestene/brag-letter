"""HTML to PDF and PNG with headless Chrome, offline.

Chrome gets a fresh profile, no network (every host maps to nothing and the
proxy points at a closed port), and a hard timeout. The page it opens is ours:
fonts and photos are inlined, and every field is escaped text.
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME = os.environ.get("BRAG_CHROME") or next(
    iter(sorted(glob.glob(os.path.expanduser("~/chrome/chrome-headless-shell/*/chrome-headless-shell-linux64/chrome-headless-shell")))),
    "chrome-headless-shell",
)

OFFLINE = [
    "--host-resolver-rules=MAP * ~NOTFOUND",
    "--proxy-server=http://127.0.0.1:9",
    "--proxy-bypass-list=<-loopback>",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-domain-reliability",
    "--disable-sync",
    "--no-first-run",
    "--disable-extensions",
    "--disable-gpu",
    "--hide-scrollbars",
    "--mute-audio",
]


def _chrome(args: list[str], workdir: Path, timeout: int) -> None:
    profile = workdir / "profile"
    cmd = [CHROME, f"--user-data-dir={profile}", *OFFLINE, *args]
    r = subprocess.run(cmd, cwd=workdir, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"chrome exited {r.returncode}: {r.stderr[-400:].decode(errors='replace')}")


def to_pdf(html_doc: str, *, timeout: int = 60) -> bytes:
    with tempfile.TemporaryDirectory(prefix="brag-") as d:
        work = Path(d)
        page = work / "letter.html"
        page.write_text(html_doc, encoding="utf-8")
        out = work / "letter.pdf"
        _chrome(["--no-pdf-header-footer", "--virtual-time-budget=15000", "--run-all-compositor-stages-before-draw",
                 f"--print-to-pdf={out}", page.as_uri()], work, timeout)
        return out.read_bytes()


def pdf_to_pngs(pdf: bytes, *, dpi: int = 110, timeout: int = 60) -> list[bytes]:
    """One PNG per page, for previews and emails. Needs pdftoppm (poppler-utils)."""
    if not shutil.which("pdftoppm"):
        raise RuntimeError("pdftoppm is not installed")
    with tempfile.TemporaryDirectory(prefix="brag-") as d:
        work = Path(d)
        (work / "in.pdf").write_bytes(pdf)
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "in.pdf", "page"], cwd=work, check=True, capture_output=True, timeout=timeout)
        return [p.read_bytes() for p in sorted(work.glob("page*.png"))]
