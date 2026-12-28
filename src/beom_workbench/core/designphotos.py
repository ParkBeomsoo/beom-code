"""Real photographs for a look on a PC that makes no pictures — from the list of verified photographs a pinned design skill carries.

Without a picture generator a page about a place, a dish or a craft had only shapes drawn in code, which reads as unfinished beside any real
site. The list (755 photographs on Wikimedia Commons: each with its subject, size, author and licence) is one file of a skill the toolkit
already pins by commit and checksum, so the search is done on this PC and no word of the request leaves it; only the chosen pictures are
fetched, from Wikimedia. Most licences ask for a credit: every picture taken keeps its line, and a look that uses it must show it.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from beom_workbench.core import designskills

DIR = "img"
CREDITS = "credits.json"
THUMB, FULL = 330, (1920, 1280, 960)  # widths Wikimedia keeps ready; others are refused or made on demand
_COMMON = frozenset("a an and at by for from in into its of on or the their to under up with".split())


def _where() -> tuple[str, str]:
    try:
        p = json.loads(designskills.LOCK.read_text(encoding="utf-8")).get("photos") or {}
    except (OSError, ValueError):
        p = {}
    return str(p.get("skill") or ""), str(p.get("file") or "")


def library(settings) -> list[dict]:
    skill, file = _where()
    f = designskills.default_root(settings) / skill / file
    try:
        got = json.loads(f.read_text(encoding="utf-8")).get("photos") or [] if skill and file else []
    except (OSError, ValueError):
        return []
    return [p for p in got if isinstance(p, dict) and p.get("id") and p.get("subject") and p.get("license")]


def _words(text: str) -> set[str]:
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in re.findall(r"[a-z]+", text.lower()) if w not in _COMMON}


def search(settings, subject: str, n: int = 6) -> list[dict]:
    """The photographs that fit a subject best, best first — [] when none shares a word with it. A picture whose point is somebody's face is
    left out: on a page it would stand for a customer or a member of staff."""
    want = _words(subject)
    if not want:
        return []
    ranked = []
    for p in library(settings):
        if p.get("people") == "face":
            continue
        said, tags = _words(str(p["subject"])), _words(" ".join(map(str, p.get("tags") or [])))
        score = 3 * len(want & said) + 2 * len(want & tags)
        if score:
            ranked.append((score, int(p.get("q") or 0), p))
    ranked.sort(key=lambda x: (-x[0], -x[1], x[2]["id"]))
    return [x[2] for x in ranked[:n]]


def address(photo_id: str, width: int) -> str:
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(photo_id, safe="") + f"?width={width}"


def credit(p: dict) -> str:
    who = " ".join(str(p.get("author") or "").split()) or "Wikimedia Commons"
    return f"{who}, {p['license']}"


def take(settings, photo_id: str, out: Path, fetch=None) -> dict:
    """One listed photograph into the look's picture folder, with its credit kept beside it. {ok, credit, page | error}."""
    p = next((x for x in library(settings) if x["id"] == photo_id), None)
    if p is None:
        return {"ok": False, "error": "목록에 없는 사진이다 — find 의 답에 있는 id 를 쓴다"}
    width = next((w for w in FULL if int(p.get("w") or 0) >= w), FULL[-1])
    try:
        blob = (fetch or designskills._fetch)(address(photo_id, width))
    except Exception as e:  # noqa: BLE001 — network or refusal: said as it is, the designer picks another or goes without
        return {"ok": False, "error": f"사진을 받지 못함 — {type(e).__name__}: {e}"[:300]}  # cut: one error line for the designer
    if not blob.startswith((b"\xff\xd8", b"\x89PNG", b"RIFF")):
        return {"ok": False, "error": "받은 것이 그림이 아니다"}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    kept = credits(out.parent)
    kept[out.name] = {"credit": credit(p), "page": p.get("page") or "", "shows": p["subject"]}
    (out.parent / CREDITS).write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"ok": True, **kept[out.name]}


def credits(folder: Path) -> dict[str, dict]:
    try:
        got = json.loads((folder / CREDITS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}
