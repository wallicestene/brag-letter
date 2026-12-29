"""Render a saved model answer: python tools/render_fields.py out/compare/X.json out/dir"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bragletter import letter, render
rec = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
doc = letter.render(letter.from_dict(rec["fields"]))
pdf = render.to_pdf(doc); (out / "letter.pdf").write_bytes(pdf)
for i, png in enumerate(render.pdf_to_pngs(pdf, dpi=90), 1): (out / f"page{i}.png").write_bytes(png)
print(out, len(pdf))
