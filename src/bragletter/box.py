"""Box, through the Sprites gateway: one folder of the owner's photos, one of letters.

The agent only ever lists, downloads and creates files inside its own
"Brag Letter" folder. It never touches anything else in the owner's Box.
"""

from __future__ import annotations

import json

from . import net

ROOT = "Brag Letter"
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


class Box:
    def __init__(self, base: str):
        self.base = base.rstrip("/")

    def items(self, folder_id: str) -> list[dict]:
        out: list[dict] = []
        while True:
            page = net.get_json(f"{self.base}/2.0/folders/{folder_id}/items?fields=id,name,type,size,modified_at&limit=1000&offset={len(out)}")
            out += page.get("entries", [])
            if len(out) >= int(page.get("total_count", 0)) or not page.get("entries"):
                return out

    def ensure(self, parent: str, name: str) -> str:
        for e in self.items(parent):
            if e.get("type") == "folder" and e.get("name") == name:
                return e["id"]
        try:
            return net.send_json("POST", f"{self.base}/2.0/folders", {"name": name, "parent": {"id": parent}})["id"]
        except net.HTTPError as e:
            if e.status == 409:  # made meanwhile
                return next(x["id"] for x in self.items(parent) if x.get("type") == "folder" and x.get("name") == name)
            raise

    def folders(self) -> dict[str, str]:
        root = self.ensure("0", ROOT)
        return {"root": root, "photos": self.ensure(root, "Photos"), "letters": self.ensure(root, "Letters")}

    def photos(self, folder_id: str, limit: int = 3) -> list[dict]:
        imgs = [e for e in self.items(folder_id) if e.get("type") == "file"
                and any(e.get("name", "").lower().endswith(x) for x in IMAGE_TYPES) and int(e.get("size") or 0) <= 8_000_000]
        return sorted(imgs, key=lambda e: e.get("modified_at") or "", reverse=True)[:limit]

    def download(self, file_id: str, max_bytes: int = 8_000_000) -> bytes:
        data = net.request("GET", f"{self.base}/2.0/files/{file_id}/content", timeout=120)
        if len(data) > max_bytes:
            raise ValueError("file too large")
        return data

    def upload(self, folder_id: str, name: str, content: bytes, ctype: str) -> str:
        taken = {e.get("name", "").lower() for e in self.items(folder_id)}
        stem, dot, ext = name.rpartition(".")
        cand, n = name, 1
        while cand.lower() in taken:
            n += 1
            cand = f"{stem} ({n}).{ext}"
        body, mtype = net.multipart({"attributes": json.dumps({"name": cand, "parent": {"id": folder_id}})}, {"file": (cand, content, ctype)})
        out = json.loads(net.request("POST", f"{self.base}/upload/files/content", data=body, headers={"Content-Type": mtype}, timeout=120))
        return out["entries"][0]["id"]
