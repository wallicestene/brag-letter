"""Write the same two fictional years with several models, to choose the writer by reading them."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bragletter import writer, letter

INPUTS = {
    "achieng": ("Achieng Otieno", "1. I finally passed my driving test (fourth attempt). 2. My son Baraka started secondary school and joined the chess club. 3. We adopted a very loud rooster called Kevin."),
    "kariuki": ("Peter Kariuki", "Notes from the Kariuki house: Dad (Peter) retired after 31 years at the post office and has taken up birdwatching very seriously. Twins Muthoni and Njeri, 16, both made the school netball team; only one is speaking to the coach. We finally got solar panels. Grandma Wairimu turned 90 and outdanced everyone. The car broke down on the way to Naivasha twice."),
}
MODELS = sys.argv[1:]
out = Path("out/compare"); out.mkdir(parents=True, exist_ok=True)
base = writer.gateway()
for m in MODELS:
    for key, (name, material) in INPUTS.items():
        t = time.time()
        try:
            fields, usage = writer.write(material, name, model=m, base=base)
            ok = "ok"
            try:
                letter.from_dict(fields)
            except Exception as e:
                ok = f"invalid: {e}"
        except Exception as e:
            fields, usage, ok = {}, {}, f"error: {e}"
        rec = {"model": m, "input": key, "secs": round(time.time() - t, 1), "cost": usage.get("cost"), "status": ok, "fields": fields}
        (out / f"{m.replace('/', '_')}-{key}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        print(m, key, rec["secs"], "s", "cost", rec["cost"], ok, flush=True)
