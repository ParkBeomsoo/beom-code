"""Local image generator — pictures for design work, made on this PC with a program and a model the toolkit downloads itself.

Why: designers in the studio could only draw with CSS and SVG, and a page with no picture on it lost to every real product site it
was compared with (bench 2026-12). Why this engine: one prebuilt program (stable-diffusion.cpp) that runs on NVIDIA, AMD, Intel and
Apple GPUs, needs no Python packages, and ends when the picture is written, so no server keeps holding memory.

- Install: image-gen.lock.json pins the release and every model file with a sha256. Only files that match are kept, the folder is
  moved into place once all of them are there, and a cut download continues where it stopped (a model set is about 11 GB).
- The person decides per run whether pictures are generated at all and with which model (active): asked once by default.
- More than one model: the lock lists them best first and, without a pick, the first one installed draws. Each lives in its own folder
  with its own copy of the program, so installing one never touches another, and a model whose license has conditions is only
  ever there because the user picked it.
- One GPU job at a time on this PC: ~/.gpu-job.lock (JSON {owner, pid, since}), shared with any other tool that keeps to it.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import platform
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from beom_workbench.common import fswalk

LOCK = Path(__file__).with_name("image-gen.lock.json")
_PIN = ".pin.json"
DIR = "img"           # where generated pictures live, next to the page that uses them (.beom/design/img, then .beom/looks/img)
SIDE = (512, 1536)    # limit: the sides the model was trained around — outside it, subjects repeat or fall apart
PIXELS = 1_450_000    # limit: the largest picture that draws at full speed on an 8 GB card with a reference (measured: 1.44 M 4-6 s a step, 1.6 M 9-14 s)
MARGIN = 0.08         # limit: how far in from an edge a paper band is looked for — a wider one is plain to see when the picture is opened
FLAT = 24             # limit: how far (of 255, per channel) a pixel may be from the band's colour and still be the same flat paper


SPARE_RAM_GB = 2.0    # limit: main memory left for the person's other programs when a picture starts (the PC-wide rule)
LOW_RAM_GB = 1.5      # limit: under this a running picture is ended, before the PC starts to swap (the PC-wide rule)
SPARE_VRAM_MB = 600   # limit: what the engine takes over its budget (measured: 370-420 MB on an 8 GB card)
IDLE = (60, 30)       # limit: a card under 30 % for a minute while a picture is drawn is moving memory, not drawing (measured: 98 % when it draws, 0-2 % when it spilled)


def lock() -> dict:
    try:
        d = json.loads(LOCK.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def models() -> list[dict]:
    """The models the lock offers, best first."""
    return [m for m in (lock().get("models") or []) if isinstance(m, dict) and m.get("id")]


def model(mid: str | None = None) -> dict | None:
    """One offered model by id; without an id, the first (best) one."""
    return next((m for m in models() if mid in (None, m["id"])), None)


def root(settings, mid: str | None = None) -> Path:
    """Where one model is installed, with its own copy of the program (the lock names the folder)."""
    m = model(mid) or {}
    return Path(settings.home) / "tools" / str(m.get("folder") or "image-gen")


def _asset() -> tuple[str, dict | None]:
    """(platform key, the engine build for this PC or None)."""
    osname = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    m = platform.machine().lower()
    key = f"{osname}-{'arm64' if m in ('arm64', 'aarch64') else 'x64' if m in ('amd64', 'x86_64') else m}"
    return key, ((lock().get("engine") or {}).get("assets") or {}).get(key)


def _files(mid: str | None = None) -> dict[str, dict]:
    return (model(mid) or {}).get("files") or {}


def download_bytes(mid: str | None = None) -> int:
    asset = _asset()[1] or {}
    return int(asset.get("size") or 0) + sum(int(f["size"]) for f in _files(mid).values())


def _digest(mid: str | None = None) -> str:
    asset = _asset()[1] or {}
    return hashlib.sha256(json.dumps([asset.get("sha256"), {k: v["sha256"] for k, v in sorted(_files(mid).items())}]).encode()).hexdigest()


def program(settings, mid: str | None = None) -> Path | None:
    names = ("sd-cli.exe", "sd.exe") if os.name == "nt" else ("sd-cli", "sd")
    for n in names:
        hit = next((p for p in fswalk.rglob(root(settings, mid) / "engine", n) if p.is_file()), None)
        if hit:
            return hit
    return None


def _installed(settings, mid: str) -> bool:
    d = root(settings, mid)
    try:
        pin = json.loads((d / _PIN).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return pin.get("digest") == _digest(mid) and program(settings, mid) is not None and all(
        (d / "model" / Path(f["path"]).name).is_file() for f in _files(mid).values())


def installed(settings, mid: str | None = None) -> bool:
    """Is this model installed — without an id, is any model."""
    if settings is None:
        return False
    return any(_installed(settings, m["id"]) for m in models() if mid in (None, m["id"]))


USE = ("ask", "on", "off")   # a run's "pictures": ask once before the first use, use without asking, never use
NONE = "none"                 # a run's "picture_answer" when the person said no pictures; otherwise the id of the model they picked


def active(settings, run: dict | None = None) -> dict | None:
    """The model a run's pictures are made with, or None for no generated pictures. The person decides: a run set to "off", or
    answered with "none", gets none; the model they picked is used while it is installed; without a pick, the first installed one
    in the lock's order (best first)."""
    if settings is None:
        return None
    use, answer = _use(run), (run or {}).get("picture_answer")
    if use == "off" or (use == "ask" and answer == NONE):
        return None
    want = answer if use == "ask" else (run or {}).get("picture_model")
    have = [m for m in models() if _installed(settings, m["id"])]
    return next((m for m in have if m["id"] == want), have[0] if have else None)


def _use(run: dict | None) -> str:
    v = (run or {}).get("pictures")
    return v if v in USE else "ask"


def undecided(run: dict | None) -> bool:
    """Has the person still to say whether this run may use the generator?"""
    return _use(run) == "ask" and not (run or {}).get("picture_answer")


def recommended(settings) -> dict | None:
    """The best model this PC can run (the lock's order, each model's needs against this PC), or None."""
    return next((m for m in models() if unfit(settings, m["id"]) is None), None)


def ref_count(settings, run: dict | None = None) -> int:
    """How many earlier pictures a new one can be drawn after on this install: what the model in use takes, and none where this
    process cannot reduce pictures (Qt comes with the app, not with a bare command-line install)."""
    m = active(settings, run)
    if not m or not m.get("refs"):
        return 0
    try:
        import PySide6.QtGui  # noqa: F401
    except ImportError:
        return 0
    return int(m["refs"])


def _older(have: str, need: str) -> bool:
    return [int(x) for x in re.findall(r"\d+", have)] < [int(x) for x in re.findall(r"\d+", need)]


def unfit(settings=None, mid: str | None = None) -> str | None:
    """Why this PC cannot run a model, or None. Said before the download, not after 11 GB. A card whose memory cannot be read is not
    refused: the first picture will tell."""
    from beom_workbench.core import machine
    key, asset = _asset()
    if not asset:
        return f"이 PC({key})용 실행 파일이 없음"
    oldest = asset.get("min_os")
    if oldest and sys.platform == "darwin" and (now := machine.macos_version()) and _older(now, oldest):
        return f"macOS 가 오래됨 — {now} (필요 {oldest} 이상)"
    need = (model(mid) or {}).get("needs") or {}
    ram = machine.memory_gb()
    if ram is not None and ram < need.get("ram_gb", 0):
        return f"메모리가 모자람 — {ram}GB (필요 {need['ram_gb'] + 1:g}GB)"
    cards = machine.gpus()
    known = [g["vram_gb"] for g in cards if g.get("vram_gb")]
    if known and max(known) < need.get("vram_gb", 0):
        return f"그래픽 메모리가 모자람 — {max(known)}GB (필요 {math.ceil(need['vram_gb'])}GB)"
    if not cards:
        return "그래픽 카드를 찾지 못함"
    return None


# ── install ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1 << 22):  # bound: the file's end
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, dest: Path, size: int, sha256: str) -> None:
    """To disk in pieces, going on from what an earlier try left. Raises when the finished file is not the pinned one (and drops it)."""
    from beom_workbench.core import setup
    have = dest.stat().st_size if dest.is_file() else 0
    if have > size:
        dest.unlink()
        have = 0
    if have < size:
        head = {"User-Agent": "beom-workbench-setup", "Accept": "application/octet-stream", **({"Range": f"bytes={have}-"} if have else {})}
        with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=setup._net_idle()) as resp:  # noqa: S310 — pinned https sources only
            if have and resp.status != 206:  # the server sent the whole file again
                have = 0
            shown = -1
            with dest.open("ab" if have else "wb") as out:
                while chunk := resp.read(1 << 20):  # bound: the pinned size (a longer answer stops below)
                    out.write(chunk)
                    have += len(chunk)
                    if have > size:
                        break
                    if (pct := have * 100 // size) // 10 != shown:
                        shown = pct // 10
                        print(f"  {dest.name}: {pct}% ({have >> 20} / {size >> 20} MB)", file=sys.stderr, flush=True)
    if have < size:
        raise OSError(f"{dest.name}: 받다가 끊김 ({have >> 20} / {size >> 20} MB) — 다시 설치하면 이어 받는다")
    if _sha256(dest) != sha256:
        dest.unlink(missing_ok=True)
        raise ValueError(f"체크섬이 맞지 않음: {dest.name} — 받은 파일을 버림")


def install(settings, mid: str | None = None, fetch=None) -> dict:
    """Download the pinned program and one model (the first in the lock without an id). {ok, results: [{name, ok, skipped | error}]}.
    fetch(url, dest, size, sha256): for tests."""
    from beom_workbench.core import setup
    fetch = fetch or _download
    m = model(mid)
    if m is None:
        return {"ok": False, "results": [{"name": "image-gen", "ok": False, "error": f"그런 그림 모델이 없음: {mid}"}]}
    mid = m["id"]
    dest = root(settings, mid)
    if installed(settings, mid):
        return {"ok": True, "results": [{"name": dest.name, "ok": True, "skipped": "이미 같은 버전으로 설치됨"}]}
    if why := unfit(settings, mid):
        return {"ok": False, "results": [{"name": dest.name, "ok": False, "error": why}]}
    eng, asset = lock()["engine"], _asset()[1]
    part = dest.with_name(f".{dest.name}.part")  # kept after a failure: the next try goes on from it
    part.mkdir(parents=True, exist_ok=True)
    results = []
    left = download_bytes(mid) - sum(p.stat().st_size for p in fswalk.rglob(part, "*") if p.is_file())
    if shutil.disk_usage(part).free < left + (2 << 30):
        return {"ok": False, "results": [{"name": dest.name, "ok": False, "error": f"디스크 여유가 모자람 — {(left >> 30) + 2}GB 필요 ({part.parent})"}]}
    jobs = [(eng["name"], f"https://github.com/{eng['repo']}/releases/download/{eng['tag']}/{asset['file']}", part / asset["file"], asset)]
    (part / "model").mkdir(exist_ok=True)
    jobs += [(Path(f["path"]).name, f"https://huggingface.co/{f['repo']}/resolve/{f['commit']}/{f['path']}", part / "model" / Path(f["path"]).name, f)
             for f in _files(mid).values()]
    for name, url, to, f in jobs:
        try:
            fetch(url, to, int(f["size"]), f["sha256"])
            results.append({"name": name, "ok": True})
        except (OSError, ValueError, urllib.error.URLError) as e:
            results.append({"name": name, "ok": False, "error": f"{type(e).__name__}: {e}"[:300]})  # cut: one error line for the settings screen
            return {"ok": False, "results": results}
    try:
        archive = jobs[0][2]
        shutil.rmtree(part / "engine", ignore_errors=True)
        with zipfile.ZipFile(archive) as zf:
            setup._safe_extract(zf, part / "engine")
        archive.unlink()
        if os.name != "nt":
            for p in fswalk.rglob(part / "engine", "sd*"):
                if p.is_file():
                    p.chmod(0o755)
        (part / _PIN).write_text(json.dumps({"tag": eng["tag"], "digest": _digest(mid)}), encoding="utf-8")
        shutil.rmtree(dest, ignore_errors=True)
        part.rename(dest)
    except Exception as e:  # noqa: BLE001 — a broken archive or a folder in use: tell why, keep the downloaded model
        results.append({"name": eng["name"], "ok": False, "error": f"{type(e).__name__}: {e}"[:300]})  # cut: one error line for the settings screen
        return {"ok": False, "results": results}
    return {"ok": installed(settings, mid), "results": results}


# ── making pictures ─────────────────────────────────────────────────────────────────────────────────────────────────

def _gpu_lock_path() -> Path:
    return Path.home() / ".gpu-job.lock"


def budget_mb(m: dict, w: int, h: int) -> int | None:
    """The graphics memory one picture may use, or None when the model has no figure for it. As little as keeps the picture the same:
    the last stage (latent to picture) must fit whole, because the engine otherwise works in tiles and the colours shift. That stage's
    need grows with the picture's area (the lock's "decode": measured on five sizes). Less memory is also faster here: with no budget
    the engine filled an 8 GB card and one step took 10-25 s instead of 3, with the card idle in between (measured, same pixels).
    The drawing steps need a part that does not shrink with the picture ("floor_mb"): at 512 x 512 the last stage alone gave 737 MB
    while a step needed 787, and 902 with two reference pictures (measured), so every small picture failed."""
    d = m.get("decode") or {}
    return max(int(w * h / 1e6 * d["mb_per_megapixel"] + d["base_mb"]), int(d.get("floor_mb") or 0)) if d else None


def _short(m: dict, budget: int | None) -> str:
    """What this PC lacks right now for a picture to start without crowding out other programs, or ''."""
    from beom_workbench.core import machine
    ram, need = machine.free_gb(), float(m.get("holds_ram_gb") or 0) + SPARE_RAM_GB
    if ram is not None and m.get("holds_ram_gb") and ram < need:
        return f"메모리 {ram:.1f}GB 남음, {need:.1f}GB 필요"
    gpu = machine.gpu_now() if budget else None
    if gpu and gpu["free_mb"] < budget + SPARE_VRAM_MB:
        return f"그래픽 메모리 {gpu['free_mb'] / 1024:.1f}GB 남음, {(budget + SPARE_VRAM_MB) / 1024:.1f}GB 필요"
    return ""


SPILLED = "그래픽 메모리를 넘쳐 그림을 멈췄다"


def _guard():
    """The check a running picture is under: ends it when it spilled off the card or main memory runs out. Returns why, or ''."""
    from beom_workbench.core import machine
    seen: list[tuple[float, float]] = []

    def check() -> str:
        ram = machine.free_gb()
        if ram is not None and ram < LOW_RAM_GB:
            return f"메모리가 {ram:.1f}GB 만 남아 그림을 멈췄다"
        gpu, now = machine.gpu_now(), time.monotonic()
        if gpu:
            seen.append((now, gpu["util"]))
            if now - seen[0][0] >= IDLE[0]:
                last = [u for t, u in seen if now - t <= IDLE[0]]
                if sum(last) / len(last) < IDLE[1]:
                    return SPILLED
        return ""
    return check


@contextlib.contextmanager
def gpu_turn(waiting=None, short=None):
    """Hold this PC's one GPU turn. Waits while the holder's process lives, takes over a dead holder's lock.
    waiting(owner): told who holds it when the wait begins and each time the holder changes, then '' when the turn comes.
    short(): what the PC lacks for the job right now ('' = nothing). Asked with the turn in hand; while something is lacking the turn is
    given back, so a job that fits can go first. waiting(owner, lacking) is told."""
    from beom_workbench.common import liveness
    p, told = _gpu_lock_path(), None
    while True:  # bound: ends when the holder finishes or dies
        # stamped at each try, so the lock says when the turn began, not when the waiting did
        me = json.dumps({"owner": "beom-workbench image-gen", "pid": os.getpid(), "since": datetime.now().astimezone().isoformat(timespec="seconds")})
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(me)
            try:
                lack = short() if short else ""
            except BaseException:
                _give_back(p, me)
                raise
            if not lack:
                break
            _give_back(p, me)
            if waiting and told != "short":  # said once: the figures move every second
                told = "short"
                waiting("", lack)
            time.sleep(5)
            continue
        except FileExistsError:
            try:
                raw = p.read_text(encoding="utf-8")
                held = json.loads(raw)
                pid = int(held["pid"])
            except FileNotFoundError:
                continue
            except (OSError, ValueError, KeyError, TypeError):
                held, pid = {}, 0
                try:  # a holder that is just writing it, or a broken file nobody will clear
                    if time.time() - p.stat().st_mtime < 30:
                        time.sleep(1)
                        continue
                except OSError:
                    continue
            if not pid or liveness.alive(pid) is False:
                with contextlib.suppress(OSError):
                    if not pid or p.read_text(encoding="utf-8") == raw:  # still the dead holder's
                        p.unlink()
                continue
            who = str(held.get("owner") or "다른 작업")
            if waiting and who != told:
                told = who
                waiting(who)
            time.sleep(3)
    if waiting and told is not None:
        waiting("")
    try:
        yield
    finally:
        _give_back(p, me)


def _give_back(p: Path, me: str) -> None:
    with contextlib.suppress(OSError):
        if p.read_text(encoding="utf-8") == me:
            p.unlink()


def size(width: int, height: int) -> tuple[int, int]:
    """The asked shape at a size the model draws well: sides in SIDE, area in PIXELS, multiples of 16."""
    w, h = max(1, int(width)), max(1, int(height))
    k = min(1.0, (PIXELS / (w * h)) ** 0.5, SIDE[1] / max(w, h))
    k = max(k, min(SIDE[0] / min(w, h), SIDE[1] / max(w, h)))
    return tuple(max(256, int(x * k) // 16 * 16) for x in (w, h))


def argv(settings, m: dict, prompt: str, out: Path, w: int, h: int, seed: int, refs: list[Path] = ()) -> list[str]:
    """The program's arguments for one picture with model m. What differs between models (steps, sampler, memory switches) is the
    lock's data; refs are the pictures the new one is drawn after, for a model that takes them."""
    f = {k: root(settings, m["id"]) / "model" / Path(x["path"]).name for k, x in m["files"].items()}
    return [str(program(settings, m["id"])), "--diffusion-model", str(f["diffusion"]), "--llm", str(f["text"]), "--vae", str(f["vae"]),
            "-p", prompt, "--cfg-scale", "1.0", "--steps", str(int(m["steps"])), "-W", str(w), "-H", str(h), "-s", str(seed),
            *[x for r in refs for x in ("-r", str(r))], *[str(x) for x in m.get("args") or []],
            *(["--max-vram", f"{b / 1024:.2f}"] if (b := budget_mb(m, w, h)) else []), "--offload-to-cpu", "-o", str(out)]


def _reduced(src: Path, to: Path, pixels: int) -> bool:
    """A smaller PNG copy of a reference picture, sides in multiples of 16. False when this process cannot read pictures (no Qt)
    or the file is not one. Why reduced: the model reads a reference as extra picture area next to the one it draws, and a
    full-size reference beside a full-size picture went past an 8 GB card (measured: 1.6 s a step became 15-21 s, 50 s became 307 s)."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage
    except ImportError:
        return False
    im = QImage(str(src))
    if im.isNull() or not im.width() or not im.height():
        return False
    k = min(1.0, (pixels / (im.width() * im.height())) ** 0.5)
    w, h = (max(16, int(x * k) // 16 * 16) for x in (im.width(), im.height()))
    return im.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).save(str(to), "PNG")


def margins(path: Path) -> dict[str, int]:
    """Bands along a picture's edges that read as the paper a print sits on: {side: pixels}. A print-style picture is often drawn
    with its paper margin, and where the page lets the picture run to the edge of its slot that margin shows as a pale sliver (the
    blind judges named it as a tell of a generated picture). Measured, not guessed from the prompt: a side has a band when its
    outermost lines are one flat colour and then, on one straight line, most of the side changes — a plain sky or wall has no such
    line near the edge — and paper is what at least two sides show in the same colour (on pictures of other runs, a band on one
    side alone was the scene every time: the ground under a thing, a line across a floor). Empty when this process cannot read
    pictures (no Qt) or the file is not one."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage
    except ImportError:
        return {}
    im = QImage(str(path))
    if im.isNull() or min(im.width(), im.height()) < 64:
        return {}
    scale = max(1.0, max(im.width(), im.height()) / 768)  # read on a smaller copy: a band of a few pixels is still several lines there
    im = im.scaled(round(im.width() / scale), round(im.height() / scale), Qt.AspectRatioMode.IgnoreAspectRatio,
                   Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB888)
    w, h, step, raw = im.width(), im.height(), im.bytesPerLine(), bytes(im.constBits())

    def line(side: str, i: int) -> list[tuple]:
        """The i-th line of pixels parallel to this side, counted from the edge."""
        if side in ("left", "right"):
            x = i if side == "left" else w - 1 - i
            return [tuple(raw[y * step + x * 3:y * step + x * 3 + 3]) for y in range(h)]
        y = i if side == "top" else h - 1 - i
        return [tuple(raw[y * step + x * 3:y * step + x * 3 + 3]) for x in range(w)]

    found = {}
    for side, depth in (("left", w), ("right", w), ("top", h), ("bottom", h)):
        n = max(2, round(depth * MARGIN))
        paper = tuple(sorted(ch)[len(ch) // 2] for ch in zip(*line(side, 0)))

        def off(i: int) -> float:
            """The share of this line that is not the paper's colour."""
            px = line(side, i)
            return sum(1 for p in px if max(abs(a - b) for a, b in zip(p, paper)) > FLAT) / len(px)
        k = 0
        while k < n and off(k) <= 0.1:  # bound: n, the lines within MARGIN of this side
            k += 1
        # a band ends on one straight line where most of the side changes — within a few lines, fewer than the band is wide
        # (a printed edge is ragged: measured on a real print margin, the change took three of these lines after eleven of paper)
        if 0 < k < n and max(off(j) for j in range(k, min(k + max(2, k // 3), n))) >= 0.5:
            found[side] = (round(k * scale), paper)
    return {side: px for side, (px, paper) in found.items()
            if any(o != side and max(abs(a - b) for a, b in zip(paper, c)) <= FLAT for o, (_px, c) in found.items())}


def generate(settings, prompt: str, out: Path, width: int, height: int, seed: int = 0, waiting=None, refs: list[Path] = (),
             run: dict | None = None) -> dict:
    """One picture with the model the run uses (active). {ok, file, width, height, seed, secs, model, refs | error}. refs: earlier pictures
    the new one is drawn after (same hand, same things) — used up to what the model takes, none when it takes none or this process
    cannot reduce them; "refs" in the answer says how many were used. The program ends with the picture; nothing keeps running."""
    from beom_workbench.core import procjob
    m = active(settings, run)
    if m is None:
        return {"ok": False, "error": "그림 생성기가 설치되지 않음 (setup 의 image-gen)"}
    prompt = " ".join(str(prompt or "").split())
    if not prompt:
        return {"ok": False, "error": "prompt 에 그릴 것을 적는다"}
    refs = [Path(r) for r in refs][:ref_count(settings, run)]  # cut: the number of reference pictures the model takes (the lock's "refs")
    if gone := next((r for r in refs if not r.is_file()), None):
        return {"ok": False, "error": f"참조 그림이 없음: {gone.name}"}
    w, h = size(width, height)
    seed = int(seed) or int.from_bytes(os.urandom(3), "big")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.stem}.part{out.suffix}")
    tmp.unlink(missing_ok=True)
    small = [out.with_name(f".{out.stem}.ref{i}.png") for i in range(len(refs))]
    import subprocess
    try:
        # the references share the model's reference area between them (the lock's "ref_pixels")
        if refs and not all(_reduced(r, to, int(m["ref_pixels"]) // len(refs)) for r, to in zip(refs, small)):
            refs = []
        refs = small[:len(refs)]
        with gpu_turn(waiting, lambda: _short(m, budget_mb(m, w, h))):
            t = time.monotonic()
            cp = procjob.run_live_text(argv(settings, m, prompt, tmp, w, h, seed, refs), settings=settings, cwd=str(program(settings, m["id"]).parent), stop=_guard(),
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            secs = round(time.monotonic() - t, 1)
        if cp.returncode or not tmp.is_file():
            said = (cp.stderr or "") + (cp.stdout or "")
            if re.search(r"out of (device )?memory|ErrorOutOfDeviceMemory|failed to allocate", said, re.I):
                return {"ok": False, "error": "그래픽 메모리가 모자람 — 다른 프로그램이 쓰는 중이면 끝난 뒤 다시"}
            return {"ok": False, "error": f"그림을 만들지 못함 (종료 코드 {cp.returncode}): {said[-300:].strip()}"}  # cut: the tail names the failure
        tmp.replace(out)
    except (OSError, subprocess.TimeoutExpired) as e:
        if why := getattr(e, "stopped", ""):
            got = {"ok": False, "error": why, "model": m["id"], "refs": len(refs), "width": w, "height": h}
            if why == SPILLED:
                return {**got, "spilled": True}
            # main memory went to another program meanwhile: nothing about this picture was too large (measured: the designer made it smaller)
            return {**got, "next": "다른 프로그램이 메모리를 가져간 것이라 그림 크기와 상관없다 — 크기와 like 를 그대로 두고 다시 부르면 메모리가 날 때까지 기다렸다가 그린다"}
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}  # cut: one error line for the designer
    finally:
        for f in (tmp, *small):
            with contextlib.suppress(OSError):
                f.unlink(missing_ok=True)
    return {"ok": True, "file": str(out), "width": w, "height": h, "seed": seed, "secs": secs, "model": m["id"], "refs": len(refs)}
