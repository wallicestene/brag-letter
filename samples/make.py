"""Render a sample letter: python samples/make.py samples/mwangi.json out/"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bragletter import letter, render

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
doc = letter.render(letter.from_dict(json.loads(src.read_text()), year=2026, volume=14))
(out / "letter.html").write_text(doc)
pdf = render.to_pdf(doc)
(out / "letter.pdf").write_bytes(pdf)
for i, png in enumerate(render.pdf_to_pngs(pdf, dpi=90), 1):
    (out / f"page{i}.png").write_bytes(png)
print("pdf", len(pdf), "bytes; pages", len(list(out.glob("page*.png"))))
