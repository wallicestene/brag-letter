"""Small HTTP helpers on the standard library. Every call goes to a Sprites gateway URL."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class HTTPError(Exception):
    def __init__(self, status: int, body: bytes):
        super().__init__(f"HTTP {status}: {body[:300]!r}")
        self.status, self.body = status, body


def request(method: str, url: str, *, data: bytes | None = None, headers: dict | None = None, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise HTTPError(e.code, e.read()) from None


def get_json(url: str, timeout: int = 60) -> dict:
    return json.loads(request("GET", url, timeout=timeout) or b"{}")


def send_json(method: str, url: str, body: dict, headers: dict | None = None, timeout: int = 60) -> dict:
    h = {"Content-Type": "application/json", **(headers or {})}
    out = request(method, url, data=json.dumps(body).encode(), headers=h, timeout=timeout)
    return json.loads(out or b"{}")


def multipart(fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> tuple[bytes, str]:
    boundary = "brag" + os.urandom(12).hex()
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (name, content, ctype) in files.items():
        safe = name.replace('"', "").replace("\r", "").replace("\n", "")
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{safe}"\r\nContent-Type: {ctype}\r\n\r\n'.encode())
        parts.append(content + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def gateway(provider: str) -> str:
    """The gateway base URL of the one connector for `provider` that this Sprite may use."""
    listing = get_json("http://sprite.internal/v1/gateway/list", timeout=30)
    found = [c["gateway_base_url"].rstrip("/") for c in listing.get("connections", [])
             if c.get("provider") == provider and c.get("gateway_base_url")]
    if len(found) != 1:
        raise RuntimeError(f"expected exactly one {provider} connector, found {len(found)}")
    return found[0]
