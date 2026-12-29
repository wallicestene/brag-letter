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


Box.photos_at = "your Box, under Brag Letter/Photos"
Box.letters_at = "your Box, under Brag Letter/Letters"


class Shelf:
    """The same three folders on the Sprite's own disk, for when no Box connector is attached.

    File ids are names inside one folder, so a lookup can never leave the shelf.
    """

    photos_at = "the agent's shelf on its Sprite"
    letters_at = "the agent's shelf on its Sprite"

    def __init__(self, root):
        from pathlib import Path
        self.root = Path(root)

    def folders(self) -> dict[str, str]:
        for sub in ("Photos", "Letters"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        return {"root": "", "photos": "Photos", "letters": "Letters"}

    def _path(self, folder: str, name: str):
        if folder not in ("Photos", "Letters") or not name or "/" in name or "\\" in name or name.startswith("."):
            raise ValueError("not on the shelf")
        return self.root / folder / name

    def photos(self, folder_id: str, limit: int = 3) -> list[dict]:
        d = self.root / folder_id
        if folder_id != "Photos" or not d.is_dir():
            return []
        imgs = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_TYPES and p.stat().st_size <= 8_000_000]
        imgs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return [{"id": f"Photos/{p.name}", "name": p.name} for p in imgs[:limit]]

    def download(self, file_id: str, max_bytes: int = 8_000_000) -> bytes:
        folder, _, name = file_id.partition("/")
        p = self._path(folder, name)
        if p.stat().st_size > max_bytes:
            raise ValueError("file too large")
        return p.read_bytes()

    def upload(self, folder_id: str, name: str, content: bytes, ctype: str) -> str:
        self.folders()
        stem, dot, ext = name.rpartition(".")
        cand, n = name, 1
        while self._path(folder_id, cand).exists():
            n += 1
            cand = f"{stem} ({n}).{ext}"
        self._path(folder_id, cand).write_bytes(content)
        return f"{folder_id}/{cand}"
