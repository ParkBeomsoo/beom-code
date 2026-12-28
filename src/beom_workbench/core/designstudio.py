"""디자인 스튜디오 — 새 화면의 디자인을 전담 디자이너(새 맥락의 에이전트)들과 독립 리뷰어가 디자인 팀처럼 만든다.

한 에이전트가 요구사항·합격 기준·조사·질문·시안·계획을 한 라운드에 다 하면서 시안을 곁다리로 그리면 시안이 '일반 개발자가 만든 화면'에
머물렀다. 브랜드를 먼저 세우니 제품마다 얼굴이 생겼지만, 구조는 디자이너의 기본값(관리 화면 틀)에 맡겨져 브랜드가 껍데기로 남았다
(맥락 없는 비평: '정보 구조는 템플릿, 개념은 위젯 하나나 장식에만 산다 — 데이터 순서로 짠 화면, 같은 정보를 여러 번, 상태 설계 없음').
디자인 팀이 일하는 순서를 툴킷이 진행한다:

0) 동시에 — 내용: 기획자 한 명이 화면에 있어야 할 답·글·그림마다의 일을 정한다 (core/designcontent). 뒤의 모든 역할이 같은 것을 받는다.
            견줄 화면: 리서처가 같은 과업을 실제로 잘 푸는 제품의 실제 화면을 찾아 찍는다 — 디자이너가 그리기 전에 본다.
1) 방향 — 디자이너 한 명이 겹치지 않는 방향을 정한다. 방향은 말이 아니라 첫 화면의 한 장면까지다.
2) 첫 화면 — 디자이너 넷이 방향 하나씩을 맡아 진짜 첫 화면을 만든다 (구성과 브랜드를 한 손에서. 색 견본을 늘어놓은 보드가 아니다).
3) 고르기 — 독립 리뷰어(core/designreview)가 첫 화면들을 실제 제품 옆에 놓고 순서를 정하고, 이 시안을 서게 하는 것(keep)을 적는다.
4) 완성 — 고른 첫 화면 파일을 이어받아 끝까지 만든다. 첫 화면의 장면은 지킨다.
5) 다듬기 — 고칠 것을 한 번 고치고, 앞 판과 나란히 본다. 나빠졌으면 앞 판을 낸다.

구조와 브랜드를 서로 모르는 두 사람이 따로 그리고 셋째가 이어 붙이던 때는, 가장 좋던 장면이 완성본에 남지 않았다: 물때 앱의 브랜드 보드
첫 화면(큰 조위표와 큰 두 시각)이 완성본에서는 작은 휴대폰 틀 안으로 들어가고 옆에 항구 그림이 붙었다. 실제 제품과 이름을 가리고 줄 세운
순위의 의견을 좇아 세 번 고친 것이 그 까닭이었다 — 고칠수록 덧붙었고, 앞 판과 나란히 보는 사람이 없었다. 보드와 구조 초안은 실행 비용의
3분의 1을 썼고 절반은 버려졌다.

지시에는 예시를 두지 않는다 — 분야·색·배치를 예로 들면 결과가 그쪽으로 쏠렸다 (실험: 출발점 예로 든 '인쇄물'에서 두 제품 모두 미색 종이
바탕이 나왔다). 무엇이 흔한 기본값인지는 툴킷이 잰 사실(외부 검출기·가짓수)로 리뷰어에게 준다.
방향과 모습은 툴킷이 정하지 않는다 — 디자이너가 brief·디자인 스킬(방향 찾기, AI 티·흔한 기본 모습 목록)·실제 제품 화면을 보고 정하고,
AI 티와 흔한 모습은 스킬의 기준과 외부 검출기·리뷰가 잡아 디자이너가 고친다. 툴킷이 축의 값을 무작위로 뽑아 강제하고 색 계산 인자와
부품 팩까지 정하던 때는, 스킬의 중립 바탕 규칙보다 그 자리가 앞섰고 리뷰어는 자리를 고치라 할 수도 없어 분야에 맞지 않는 어두운 바탕과
형광 강조색이 그대로 남았다 (request5). 툴킷은 잰 사실을 건넨다 — 실제 제품 화면의 바탕·색 면적, 방향끼리 얼마나 다른가, 검출기의 결과.
디자이너는 대상 폴더의 .beom/design 에서만 파일을 쓰고, 툴킷의 화면 찍기·디자인 지침·참고 화면 도구와 웹 검색만 쓴다 (제품 코드는 건드리지 않는다).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from beom_workbench.core import designparts, imagegen
from beom_workbench.core import designcontent, designphotos
from beom_workbench.common import jsonlines

EXPLORE = 4       # 방향 수 — 방향마다 첫 화면 하나를 만든다
KEEP = 2           # 끝까지 만들 방향 수 (계획 카드의 선택지)
BENCH = 5          # 견줄 실제 제품 화면의 상한 — 이미 찍은 화면으로 모자랄 때만 더 찾는다
HELPER_RAM_GB = 1.0  # limit: what one designer holds at most — its process tree (measured 0.35 GB) and a browser taking screen shots
# 디자이너는 시간으로 끊지 않는다: 출력(부분 메시지 포함)도 프로세스 트리의 CPU·디스크 사용도 사용자의 무응답 규칙(round_idle_min) 동안
# 없을 때만 멈춘 것으로 보고 끊어 한 번 더 시도한다 — 같은 멈춤이 다시 나면 같은 실패로 보고 알린다 (폭주는 사용자의 비용 상한이 막는다)

TOOLS = ["Read", "Glob", "Grep", "Write", "Edit", "MultiEdit", "WebSearch",
         "mcp__beom-workbench__wb_screen_shot", "mcp__beom-workbench__wb_design_skill", "mcp__beom-workbench__wb_design_refs",
         "mcp__beom-workbench__wb_design_tokens", "mcp__beom-workbench__wb_design_parts", "mcp__beom-workbench__wb_design_icons",
         "mcp__beom-workbench__wb_design_image", "mcp__beom-workbench__wb_design_photos"]
CONTENT_TOOLS = ["Read", "WebSearch", "mcp__beom-workbench__wb_fetch_doc"]  # 내용 기획자 — 글만 쓴다
PLAN_TOOLS = ["Read", "Glob", "WebSearch", "mcp__beom-workbench__wb_design_skill"]
# 리서처의 바깥 페이지 읽기는 툴킷의 문서 받기로 — 사설 주소를 거르고 웹 규칙을 따른다 (WebFetch 와 경로 제한 없는 Read 가 같이 있으면
# 읽은 페이지 속 숨은 지시로 로컬 파일을 주소에 실어 내보낼 수 있었다). Read 자체도 경로 제한이 없으므로 모든 디자이너의 읽기는 툴킷 문지기가
# 제품 폴더·툴킷 디자인 파일로 막는다 (_read_gate)
BENCH_TOOLS = ["Read", "Glob", "WebSearch", "mcp__beom-workbench__wb_fetch_doc", "mcp__beom-workbench__wb_design_refs"]

# 일하는 방법 — 실험: 다듬기 한 번에 55차례가 들었는데 그 가운데 17차례가 한 줄씩 한 고침, 20여 차례가 찍기와 그림 열기를 따로 한 것이었다.
# 차례마다 맥락 전체를 다시 읽으므로 차례 수가 곧 시간과 비용이다
# 디자이너가 스스로 찍어 보고 고치는 횟수의 상한 — 그 뒤에 남은 것은 리뷰가 본다. 상한이 없을 때 보드 하나에 찍기 9번·고치기 28번까지
# 되풀이했는데, 보드 71장에서 차례를 45번 넘게 쓴 보드의 리뷰 점수(6.1)는 30번 아래로 끝낸 보드(6.2)와 같고 비용은 1.8배였다 (실험)
SELF_CHECK = "찍어 보고 고치기는 두 번까지 — 그 뒤에 남은 것은 리뷰가 본다."
ROLE = ("첫 화면에서 주 사용자가 누구이고 어떤 결정을 하는지 읽히게 한다. 그 결정에 필요한 실제 내용과 동작을 먼저 배치한다. "
        "브랜드만 바꿔 다른 업종에도 그대로 쓸 수 있다면, 이 작업 고유의 정보와 조작 방식에서 시각적 중심을 다시 찾아라. "
        "기존 제품을 다듬을 때는 잘 작동하는 구성과 관례를 보존한다. 사용자에게 없는 통계나 장식용 기능을 만들지 않는다.\n"
        "너는 브랜드·제품 디자인 스튜디오의 시니어 디자이너다. 결과는 디자인을 보여 주는 파일이다 (제품 코드가 아니다 — 지금 폴더 안에만 쓴다).\n"
        "일하는 방법: 차례마다 지금까지의 내용을 모두 다시 읽으므로 차례 수가 곧 시간이다 — 한 파일의 고침은 모아서 한 번의 호출로 하고 "
        "(여러 군데면 한 번에 묶거나 파일을 다시 쓴다), 서로 기다릴 필요가 없는 호출(여러 그림 열기·여러 파일 읽기)은 한 차례에 함께 부른다.\n"
        "시안이 정하는 것은 brief 의 화면·기능이 어떤 모습으로 보이는가다 — 무엇을 만드는가는 설계(brief·요구사항)가 정하고, 구현은 설계에 "
        "시안의 디자인 시스템을 입힌다. 그래서 brief 에 없는 기능(새 열·단추·상태 기록 같은 것)은 그리지 않는다: 사용자는 시안을 보고 그것까지 "
        "만든다고 읽는데 구현은 설계대로라 둘이 어긋난다 (실험: 시안의 '연락함' 체크 열과 '오늘 연락 끝' 묶음이 설계에 없어 만들어지지 않았다). "
        "더하면 좋겠다고 보는 기능도 그리지 않는다 — 제품에 필요하면 리뷰어가 요청에 대한 의견으로 사용자에게 전하고, 넣을지는 설계에서 정한다.")

# 방향을 적는 말 — 디자이너가 방향마다 이 축에서의 자리를 적고, 툴킷은 방향끼리 얼마나 다른지 잴 때와 화면이 그 자리를 지켰는지 잴 때 쓴다
AXES = [("바탕", "밝다", "어둡다"), ("색 온도", "따뜻하다", "차갑다"), ("색의 세기", "절제한다 — 무채색에 가깝다", "선명하다"),
        ("형태", "곧고 각지다", "둥글고 부드럽다"), ("밀도", "촘촘하다", "넉넉하다"), ("태도", "차분하고 진지하다", "활기차고 가볍다"),
        ("빗댐", "없다 — 글꼴·색·여백의 체계만으로 성격을 낸다", "있다 — 하나의 대상·세계에 빗댄다")]

# 단계마다 건넬 디자인 스킬 글은 툴킷이 잠금 파일의 recipe 대로 골라 지시에 넣는다 (designskills.guide) — 실험: 스킬 이름만 알려 주면 디자이너는
# SKILL.md 만 읽고 참고 문서(마감 점검표·AI 티 목록·사용성 잣대)는 열지 않았다. 넣을 글이 없으면(스킬이 설치되지 않음) 예전처럼 스스로 찾게 한다
SKILL_MORE = ("그 밖의 디자인 지침이 더 필요하면 mcp__beom-workbench__wb_design_skill() 로 목록, wb_design_skill(name, file) 로 본문을 받는다 — "
              "분야별로 정해 둔 스타일·색 조합 추천은 출발점으로 삼지 않는다 (같은 분야면 늘 같은 답이 나온다).")


def _skill_step(guide: str) -> str:
    """방향·첫 화면 지시의 1단계 글."""
    if guide:
        return "위 <guide>에서 실제 과업에 도움이 되는 방법만 참고한다. 기존 제품을 고칠 때는 원래의 시각 체계를 존중한다. " + SKILL_MORE
    return ("디자인 지침이 있으면 mcp__beom-workbench__wb_design_skill() 로 목록, wb_design_skill(name) 으로 본문을 받아 방법·원칙·점검 목록을 쓴다 — "
            "분야별로 정해 둔 스타일·색 조합 추천은 출발점으로 삼지 않는다 (같은 분야면 늘 같은 답이 나온다).")


def _skill_line(guide: str) -> str:
    """완성·다듬기 지시에 붙는 한 줄 — 넣은 글이 있을 때만."""
    return ("위 <guide>에서 이 과업에 맞는 방법만 참고한다. 핵심 과업에 맞는 정보 배치와 시각적 장치를 설계하고, 색만 바꾼 범용 카드 배열과 "
            "같은 수치의 장식용 반복을 피한다. 실제 데이터가 없을 때도 필요한 계층과 여백이 남는지 확인한다.\n") if guide else ""


KIT_RULE = ("부품(.btn .input .select .badge .tabs .seg .panel .row .table .progress ...)을\n"
            "   다시 정의하지 않는다 — 변형은 변수 값을 바꾸거나 파일 끝에 더한다.")


def _parts_rule(settings) -> str:
    """부품을 어떻게 쓰나 — 부품 라이브러리가 설치되어 있으면 그 부품 목록(설치된 문서에서)과 문서 받는 법, 아니면 손으로 짠 세트의 규칙."""
    names = designparts.components(settings)
    if not names:
        return KIT_RULE
    icons = designparts.installed(settings, "icons") is not None
    return ("부품은 공개 부품 라이브러리(shadcn/ui 와 같은 부품) — 시스템 파일이 그 스타일 팩을 불러오고 색을 이 방향의 색 역할에 이어 두었다.\n"
            f"   있는 부품: {', '.join(names)}.\n"
            "   쓰기 전에 mcp__beom-workbench__wb_design_parts(name) 으로 그 부품의 문서(구조·변형·예시 마크업)를 받아 그 마크업대로 쓴다 (쓸 부품을\n"
            "   한 차례에 함께 받는다) — 단추·입력칸·선택 상자·메뉴·대화 상자·알림을 손으로 짜지 않는다. 부품을 다시 정의하지 않고, 브랜드에 맞춘\n"
            "   변형은 시스템 파일 끝에서 부품 클래스에 더한다. 배치(격자·간격)는 화면의 CSS 로 — 문서 예시의 배치 클래스는 여기서 작동하지 않는다."
            + ("\n   아이콘은 mcp__beom-workbench__wb_design_icons(query) 로 찾은 한 벌을 인라인 SVG 로 쓴다 (로고·브랜드 그림만 직접 그린다)."
               if icons else ""))


def _parts_arg(measured: dict[str, dict]) -> str:
    """The style packs the designer may pick for wb_design_tokens(parts=) — with what the toolkit measured of each (button height and radius,
    card radius), so the choice follows the direction's shape and density. Empty without a parts library."""
    if not measured:
        return ""
    looks = "; ".join(f"{k} (단추 높이 {m.get('btn_h')}px·모서리 {m.get('btn_r')}px, 카드 모서리 {m.get('card_r')}px)" for k, m in sorted(measured.items()))
    return f"·parts(부품 스타일 팩 — {looks})"


def _place_images(work: Path, looks_dir: Path, stem: str) -> list[str]:
    """The generated pictures a look really uses, copied next to it under the same relative path (img/) — [paths from the target root]."""
    text = "".join((work / n).read_text(encoding="utf-8", errors="replace") for n in (f"{stem}.html", f"{stem}-system.css") if (work / n).is_file())
    out = []
    for name in sorted(set(re.findall(rf"\b{imagegen.DIR}/([\w-][\w.-]*)", text))):
        src = work / imagegen.DIR / name
        if src.is_file():
            (looks_dir / imagegen.DIR).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, looks_dir / imagegen.DIR / name)
            out.append(f".beom/looks/{imagegen.DIR}/{name}")
    return out


def _credits(work: Path, images: list[str]) -> list[str]:
    """The credit lines of the real photographs a look uses — their licences ask for them wherever the picture is shown."""
    kept = designphotos.credits(work / imagegen.DIR)
    return list(dict.fromkeys(kept[n]["credit"] for n in (Path(i).name for i in images) if n in kept))


def _samples(look: Path) -> list[str]:
    """What the person must photograph or supply: the pictures a look marks as stand-ins (data-sample), each once, in page order."""
    try:
        text = look.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return list(dict.fromkeys(" ".join(html.unescape(a or b).split()) for a, b in re.findall(r"""\bdata-sample\s*=\s*(?:"([^"]+)"|'([^']+)')""", text)))


def _imports_parts(system: Path) -> bool:
    """시스템 파일이 부품 라이브러리 파일을 불러오나 (구현이 그 파일들도 함께 옮겨야 한다)."""
    try:
        return f'@import url("{designparts.PARTS_DIR}/' in system.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def _shot_colors(path: Path) -> dict | None:
    """One captured product screen → its page background (lightness L and chroma C in OKLCH) and the share of clearly colored pixels,
    over the first screenful. None when the picture cannot be read (no Qt image support in this process, or a broken file)."""
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage
    except ImportError:
        return None
    im = QImage(str(path))
    if im.isNull() or im.width() < 100:
        return None
    w = im.width()
    h = min(im.height(), int(w * 0.8))
    small = im.copy(0, 0, w, h).scaled(160, max(1, int(160 * h / w)), Qt.AspectRatioMode.IgnoreAspectRatio,
                                        Qt.TransformationMode.FastTransformation)
    from beom_workbench.core.designtokens import oklch_of
    count: dict[int, int] = {}
    for y in range(small.height()):
        for x in range(small.width()):
            rgb = small.pixel(x, y) & 0xFFFFFF
            count[rgb] = count.get(rgb, 0) + 1
    total = sum(count.values())
    bg = max(count, key=count.get)
    colored = 0
    for rgb, n in count.items():
        lightness, chroma, _ = oklch_of(f"#{rgb:06x}")
        if chroma > 0.06 and 0.2 < lightness < 0.97:
            colored += n
    lightness, chroma, _ = oklch_of(f"#{bg:06x}")
    return {"L": lightness, "C": chroma, "colored": colored / total}


def _field_facts(root: Path, refs: list[dict]) -> str:
    """What the captured product screens of this field look like, measured — a fact for the designer, not a position to take: how many
    have a light, dark or middle page and how much of the first screenful is clearly colored. Empty when no screen can be read."""
    got = [m for m in (_shot_colors(root / str(r.get("shot") or "")) for r in refs if r.get("shot")) if m]
    if not got:
        return ""
    light = sum(m["L"] > 0.6 for m in got)
    dark = sum(m["L"] < 0.4 for m in got)
    calm = sum(m["colored"] < 0.05 for m in got)
    loud = sum(m["colored"] > 0.15 for m in got)
    return (f"찍어 둔 화면 {len(got)}개를 잰 것 — 바탕: 밝다 {light} · 어둡다 {dark} · 그 사이 {len(got) - light - dark} / "
            f"색이 든 면적: 5% 미만 {calm} · 15% 넘음 {loud} · 그 사이 {len(got) - calm - loud} (화면의 첫 한 장 기준)")


def _declared_position(d: dict) -> dict:
    """The position the designer wrote for a direction, in the axes' own words — {axis: value}, only axes it named with one of the two values."""
    raw = d.get("position") if isinstance(d.get("position"), dict) else {}
    out = {}
    for name, lo, hi in AXES:
        v = " ".join(str(raw.get(name) or "").split())
        hit = next((x for x in (lo, hi) if v and (x.startswith(v) or v.startswith(x.split(" — ")[0]))), None)
        if hit:
            out[name] = hit
    return out


def _apart(p: dict | None, q: dict | None) -> int:
    """How many axes two positions differ on (0 when either is unknown)."""
    if not p or not q:
        return 0
    return sum(str(p.get(name) or "").startswith(lo) != str(q.get(name) or "").startswith(lo) for name, lo, _hi in AXES)


def _keep_directions(graded: list[dict], position_of: dict, keep: int) -> list[dict]:
    """The directions finished as whole screens. The reviewer put the first screens in order side by side ("place"; total when it gave
    none): the best one goes on, and each next one is the best of the rest, except that among those the review cannot tell apart from it
    (designreview.better: not clearly worse) the one farthest from those already kept goes on. The kept directions exist to be compared
    as different answers (the plan's choice); the top two alone were two dark screens in two runs in a row."""
    from beom_workbench.core import designreview
    rest = sorted(graded, key=lambda x: (x.get("place") or len(graded) + 1, -(x["overall"] or 0)))
    out: list[dict] = []
    while rest and len(out) < keep:
        top = rest[0]
        tied = [x for x in rest if not designreview.better(top, x)] if out else [top]
        pick = max(tied, key=lambda x: min(_apart(position_of.get(x["label"]), position_of.get(o["label"])) for o in out) if out else 0)
        out.append(pick)
        rest.remove(pick)
    return out


def _position_text(p: dict | None) -> str:
    """화면 디자이너·리뷰어에게 주는 자리 — 후보 번호 같은 출발점 단계의 지시는 뺀다."""
    return " · ".join(f"{k} — {str(v).split(' (')[0]}" for k, v in (p or {}).items())


LIGHT, DARK = 60, 40  # 바탕의 밝기(L* 평균) — 지각 밝기의 한가운데(50) ±10 밖이면 그 쪽이라고 본다. 사이는 판정하지 않는다


def _off_position(p: dict | None, v: dict | None) -> list[str]:
    """디자이너가 정한 방향의 자리와 화면에서 잰 바탕의 밝기가 어긋난 곳 — 잰 사실로 알린다 (바탕의 밝기는 그림에서 분명히 잴 수 있다).
    실험: 어둡고 차가운 자리로 만든 브랜드 보드가 화면에서 미색 바탕으로 바뀌어, 서로 다른 자리의 두 시안이 같은 얼굴이 되었다."""
    if not p or not v or v.get("bg_light") is None:
        return []
    out = []
    light = v["bg_light"]
    want_light = str(p.get("바탕") or "").startswith(AXES[0][1])
    if (want_light and light <= DARK) or (not want_light and light >= LIGHT):
        out.append(f"바탕 — 자리는 '{AXES[0][1] if want_light else AXES[0][2]}'인데 잰 밝기가 {light}% 다")
    return ["방향의 자리와 다르다 — " + x for x in out]


def _image_rule(settings, *, opening: bool = False, run: dict | None = None) -> str:
    """How pictures get into a look — the generator when this PC has it, and what a picture may not pretend either way. The bench
    showed both sides: pages with no picture lost to every real site, and stock-looking photos of a real office cost its trust."""
    honest = ("그림은 거짓 증거가 되지 않는다 — 사람 얼굴을 고객·직원·강사·후기의 얼굴로 내세우지 않고, 그림 옆의 글이 견본을 이 가게의 실제 모습이라고 "
              "말하지 않는다. 화면 속 제품 UI 는 그림이 아니라 HTML 로 만들고 (실제 제품처럼 보이게 — 도형 몇 개로 줄인 도식은 제품을 보여 주지 "
              "못한다), 로고와 글자는 그림에 맡기지 않는다.")
    model = imagegen.active(settings, run)
    if model is None:
        return ("이 작업은 그림 생성기를 쓰지 않는다. 실제로 있는 것(곳·물건·음식·재료·손으로 하는 일)의 그림은 실제 사진 목록에서 찾는다: "
                "mcp__beom-workbench__wb_design_photos(find=[영어로 적은 장면들]) 이 돌려준 그림(sheet)을 Read 로 보고, 맡긴 일에 맞는 것만 "
                "wb_design_photos(take=[{id, file}]) 로 받는다. 맞는 사진이 없으면 다른 말로 한 번 더 찾고, 그래도 없으면 그 그림 없이 글과 배치로 "
                "선다 — 비슷한 사진으로 때우거나 물건·사람을 SVG 로 그리지 않는다 (SVG·CSS 는 아이콘·로고·자료 그림·단순한 무늬까지다). 받은 사진은 "
                "페이지 끝에 저작자 표시 한 줄(답의 credit)을 작은 글씨로 적고, 사용자가 자기 사진으로 바꿔야 할 자리면 <img> 에 "
                "data-sample=\"무엇을 찍어 넣을지\" 를 적는다 (툴킷이 그 목록을 사용자에게 전한다). " + honest)
    # how one set of pictures is kept in one hand: a generator that takes reference pictures draws the rest after a first one;
    # one that does not has only the words of the prompt to go by
    one_set = (
        "같은 물건·인물이 여러 그림에 다시 나와야 할 때만 like=[앞 그림의 이름] 으로 이어 그린다: 그것이 가장 잘 보이는 한 장을 먼저 만들어 Read 로 "
        "확인하고, prompt 에 그 그림에서 가져올 것과 새로 그릴 장면을 적는다. 다시 만들어도 다르게 나오면 그 물건을 한 그림에만 둔다. 그 밖의 "
        "그림에는 like 를 쓰지 않는다 — 앞 그림의 물건·빛·구도까지 따라와 모두 같은 그림이 된다 (실험: 기준 그림에서 이어 그린 아홉 장이 모두 "
        "같은 그릇에 같은 빛이었다). "
        if imagegen.ref_count(settings, run) else
        "여러 그림에 다시 나오는 물건·사람은 같은 것으로 보여야 한다: prompt 마다 그 "
        "생김새(모양·색·재질)를 같은 말로 적고, 받은 그림들을 나란히 열어 견준 뒤 다르면 다시 만들거나 그 물건을 한 그림에만 둔다. ")
    return ("그림은 mcp__beom-workbench__wb_design_image(prompt, file, width, height) 로 만든다 (이 PC 에서 만든다 — 무료, 한 장에 2분 안쪽, 다른 작업이 그래픽 카드를 쓰면 그 작업이 끝날 때까지 기다린다 — 쓸 자리와 그림을 모두 정한 뒤 한 번에 함께 주문해 한 차례에 이어 만들게 한다). "
            # The rule used to forbid pictures that look like photographs. Designers then painted everything, and a page of paintings of one
            # bowl read as machine-made at first sight; the same generator, asked for a photograph, gave what a studio would shoot
            "실제로 있는 것(곳·물건·음식·재료·손으로 하는 일)은 사진으로 주문한다 — prompt 를 \"Documentary photograph\" 로 시작하고, 어디서 오는 어떤 "
            "빛인지, 렌즈와 거리·각도, 무엇이 어디에 어떤 상태로 있는지(쓰던 흔적·고르지 않은 모양까지), 색을 다루는 법을 단정하는 문장으로 적는다. 그림체로 "
            "그리는 것은 파는 것이 그림이거나 사진으로 찍을 수 없을 때, 브랜드가 그림으로 말해 온 때다. 한 화면에서 사진과 그림체를 섞지 않는다. "
            "한 벌로 보이게 하는 것은 빛과 색을 다루는 같은 문장이고, 대상·거리·각도는 그림마다 다르다. " + one_set +
            "사용자가 실제 사진으로 바꿔야 할 그림은 견본이다: <img> 에 data-sample=\"무엇을 찍어 넣을지\" 를 적는다 (툴킷이 그 목록을 사용자에게 "
            "전한다) — 화면에는 견본이라는 표시를 쓰지 않는다. 그림은 바탕과 색 온도가 맞아야 한다: 바탕색을 그림에서 가져오거나 그림의 색을 바탕에 "
            "맞춘다. 자리는 그림이 하는 일의 무게만큼 — 이끄는 그림은 크게, 곁에 두는 그림은 작게 하고 모든 그림을 같은 크기로 놓지 않는다. "
            "업무 화면·대시보드에는 장식 그림을 넣지 않는다 — 빈 상태처럼 그림이 할 일이 있는 곳에만. 사용자의 자료에 딸린 그림(반려동물·음식·물건 — "
            "사람 얼굴은 빼고)은 장식이 아니라 내용이다: 요청의 사실(종·색·모양)대로 견본을 만들어 제자리에 작게 넣는다 (보이는 크기의 두 배면 넉넉하다 — "
            "작은 그림은 빨리 만들어진다). 뜻을 글자 그대로 옮긴 흔한 비유 그림은 쓰지 않는다. 받은 그림은 Read 로 열어 모양이 어긋난 곳이 없는지, 색이 "
            "바탕과 맞는지 보고, 어긋나면 무엇이 어긋났는지 적고 prompt 를 고쳐 다시 만든다 — 다시 만들어도 "
            "같은 곳이 어긋나면 이 생성기가 못 그리는 것이다: 같은 주문을 조금씩 바꿔 되풀이하지 않고 구도를 바꾸거나 그 그림을 뺀다. " + honest
            # only some first screens go on, and every picture waits its turn on one graphics card
            + (" 지금은 첫 화면이다 — 첫 화면에 보이는 그림만 만든다. 나머지 그림은 이 방향이 뽑힌 뒤 완성 단계에서 만든다." if opening else ""))


# What a visitor meets while scrolling — checked frame by frame. Defects the first full-page look missed in the bench (12 pages): a
# pinned scene that leaves empty screens, a section shown twice, questions with no answer, controls that do nothing, invented specifics
# The step that moved pages from last to first beside real sites in the bench (blind three-way rank, four briefs: 2.6 -> 1.25): look at
# the real pages whole, name what they have that ours lacks and what reads machine-made, then close that gap inside our own concept
ART_DIRECT = ("견줄 화면에 '페이지 전체' 그림이 있으면 그것부터 끝까지 본다 (가까이 볼 곳은 그 그림 옆의 …-partN.png 조각), 그다음 내 화면을 끝까지 "
              "본다. 아트 디렉터로서 두 가지를 적는다 — 실제 페이지에는 있고 내 화면에는 없는 것(그림과 그 쓰임, 글자 크기의 폭과 대비, 구획마다 "
              "달라지는 짜임과 리듬, 브랜드가 드러나는 방식, 여는 법과 맺는 법, 밀도와 마감), 그리고 내 화면에서 기계가 만든 티가 나는 것. 그 차이를 "
              "메운다: 그들의 배치·브랜드·문구·주장은 옮기지 않고, 이 시안의 개념과 세계를 지킨 채 실제 페이지의 마감까지 끌어올린다 (개념이 "
              "나타나는 모습을 구획마다 바꾸고, 자리를 주고, 맺음까지 가져간다). 공개 페이지는 더 매끈해졌지만 어느 "
              "회사 것이어도 되면 더 나쁘다. 일하는 화면은 반대로 덜 다듬어진 채 개념만 큰 것이 더 나쁘다 — 견줄 실제 제품의 사용 화면만큼 "
              "마감된 뒤에 개성을 본다.")

FRAME_CHECK = ("찍은 그림은 parts 까지 PC·휴대폰 모두 열어 한 장씩 본다 (사람이 스크롤하며 보는 순서다 — 고정된 요소가 여러 장에 보이는 것은 중복이 "
               "아니다): 비었거나 거의 빈 화면, 겹치거나 잘린 글, 끝까지 가지 않는 스크롤 연출, 두 번 나오는 구획·단추, 답이 없는 질문·눌러도 아무 "
               "일 없는 조작, brief 에 없는 숫자·이름·기능. 스크롤로 움직이는 연출은 내용을 앞으로 보내는 곳 하나까지만 — 빨리 넘기거나 "
               "휴대폰·동작 줄이기에서도 내용이 다 읽혀야 하고, 그렇지 못하면 뺀다.")

START_PROMPT = ROLE + """
이 제품의 디자인 방향 {n}개를 정한다 — 그리지 않는다 (디자이너들이 하나씩 맡아 첫 화면을 실제로 만들고, 뽑힌 첫 화면을 끝까지 완성한다).

<brief>
{brief}
</brief>
{content}
<references>
만든 사람이 찍어 둔 같은 분야 서비스 화면 (Read 로 그림을 열어 볼 수 있다):
{refs}
</references>
{bench}
<field>
{field}
</field>
{guide}
1. {skill_step} 위 화면들을 Read 로 열어, 이 분야가 어떻게 보이고 무엇이 잘 만든 화면을 가르는지 먼저 본다.
2. 서로 다른 방향 {n}개를 정한다 — 이 제품을 쓰는 사람과 쓰는 상황(누가 언제 어떤 마음으로 쓰는가)에서 성격을 찾는다. 디자인 지침의 AI 티·흔한
   기본 모습 목록에 걸리는 방향은 내지 않는다. 이 분야 실제 제품들의 관습(위 field 와 화면들)을 지키는 방향과 벗어나는 방향을 어떻게
   섞을지도 이 제품과 쓰는 사람에 맞게 네가 정한다.
3. 방향은 낱말이 아니라 첫 화면의 한 장면이다 — 방향마다 opening 에 적는다: 첫 화면에서 가장 크게 보이는 것 하나와 그것이 사용자에게 알려 주는 것
   (내용에 있는 것에서 고른다 — 장식이나 구호가 아니다), 글과 그것이 자리를 나누는 법, 그다음 이어지는 것. 만들 것이 일하는 화면이면 창을 무엇에
   얼마나 나누고 핵심 과업이 어떤 동작으로 끝나는지를 적는다. 배치가 같고 색과 글꼴만 다른 두 방향은 한 방향이다.
4. 방향끼리 겹치지 않는다 — 방향마다 아래 축에서의 자리를 적고, 어느 두 방향도 같은 자리가 되지 않게 한다. 자리가 다르면 색·글꼴·그림도
   달라야 한다. 빗대는 방향끼리는 빗대는 대상의 종류가 서로 달라야 한다.
   축: {axes}
5. brief 가 정한 것(색·밝기·분위기·형태)은 모든 방향에서 따른다.
6. 만들 것이 일하는 화면이면 빗대는 대상은 글꼴·색·밀도와 고유한 표현 한 곳만 준다 — 배치와 조작을 그 대상의 모습으로 바꾸는 방향은 내지 않는다.
마지막에 JSON 하나로만:
{{"directions": [{{"name": "방향 이름", "story": "이 방향에서 이 제품이 어떤 성격이 되는가 — 한두 줄", "opening": "첫 화면의 장면", "position": {{"축 이름": "그 축의 두 값 가운데 하나"}},
"colors": "바탕의 밝기, 강조색의 색상과 세기, 무채색에 섞을 기운 — 왜 이 제품에 맞는가",
"type": "글꼴 성격",
"imagery": "그림·무늬·아이콘을 어떻게 쓰는가 — <content>의 그림이 사진이면 그 사진을 이 방향에서 어떻게 다루는가 (빗대는 방향이면 그 대상에 왜·어떻게)"}}]}}
"""

# Structure and brand used to be drawn apart by people who never saw each other's work, and a third hand joined them. One designer now
# makes both at once on the real first screen: what the reviewer picks is what the person will see, not a sheet about it.
OPENING_PROMPT = ROLE + """
아래 방향 하나로 이 제품의 진짜 첫 화면을 만든다 — 파일 {file}. 여러 디자이너가 방향을 하나씩 맡았고, 뽑힌 첫 화면은 이 파일 그대로 이어서 완성된다.

<brief>
{brief}
</brief>
{content}
<direction>
{direction}
</direction>
{bench}{guide}
1. {skill_step} 견줄 화면이 있으면 Read 로 먼저 연다 — 도달할 마감의 잣대다. 모습·문구는 옮기지 않는다.
2. 디자인 시스템 — mcp__beom-workbench__wb_design_tokens(..., write_to="{sysfile}") 로 시스템 파일을 만든다 (색 역할·글자·간격·모서리·
   그림자 단계와 부품이 한 파일에 이어진다). 인자는 이 방향에서 네가 정한다 — accent_hue·chroma·dark·neutral_hue·tint·radius·density·
   elevation{parts_arg}. 받은 색이 이 방향에 맞지 않으면 시스템 파일 끝에서 역할 값을 바꾸고 까닭을 적는다.
   Read 로 열어 클래스·변수 이름을 보고, HTML 은 <link rel="stylesheet" href="{sysfile}"> 로 쓴다. 글꼴 짝(한글이 보이면 한글 웹 글꼴 CDN)은
   --font-display·--font-ui 를 이 파일 끝에서 바꾼다.
   {parts_rule}
3. {file} — 사용자가 처음 여는 화면 그대로다. 색 견본·로고 설명·방향 이름·까닭을 적은 글은 넣지 않는다.
   공개 페이지면 첫 화면과 바로 다음 구획 하나까지 만든다 (첫 화면의 생각이 다음에서 어떻게 모습을 바꾸는지가 보이게). 일하는 화면이면 핵심 화면 하나를
   실제 자료가 든 모습으로 다 만들고, 핵심 조작은 실제로 움직인다.
   첫 화면은 장면 하나다: direction 의 opening 이 가장 크게 서고, 나머지는 그것을 읽게 돕는 만큼만 있다. 크기 차이를 아끼지 않는다 — 모두 중간 크기면
   아무것도 먼저 보이지 않는다. 로고(인라인 SVG 워드마크·심볼)는 머리에서 제자리의 크기로 보인다.
   {craft}
   {use}
   {image_rule}
   첫 줄 <!-- 방향 이름: 한 줄 생각 --> 주석.
4. mcp__beom-workbench__wb_screen_shot(files=[".beom/design/{file}"], both=true, measure=true) 로 PC·휴대폰을 찍어 같은 크기로 직접 보고, 견줄 화면 옆에
   놓았을 때 덜 끝나 보이는 곳과 디자인 지침의 AI 티에 걸리는 것을 고친다. """ + SELF_CHECK + """
마지막에 JSON 하나로만: {{"file": "{file}", "name": "브랜드 이름"}}
"""

BENCH_PROMPT = """너는 제품 디자인 팀의 디자인 리서처다. 디자이너들이 그리기 전에 보고, 만든 시안을 옆에 놓고 견줄 실제 제품 화면을
찾아 찍는다 (파일은 만들지 않는다).

<brief>
{brief}
</brief>

{have}1. 이 제품의 핵심 과업을 한 줄로 정한다 — 사용자가 이 화면에 와서 가장 자주 하는 일.
2. 견줄 화면은 두 가지다 — 모든 사이트를 찾아 견줄 일이 아니다, 많아야 {n}개:
   (가) 같은 과업을 실제로 푸는 제품 (role "task") — 사용자 평이 좋은 것. 같은 분야에 한정하지 않는다. 과업·구성·상태의 잣대다.
   (나) 과업은 달라도 위계·글자·여백·색의 마감으로 인정받은 제품 (role "craft") — 디자이너들이 본보기로 꼽는 실제 서비스. 마감의 잣대다.
   먼저 위의 이미 찍은 화면을 Read 로 열어 본다 — 실제 사용 화면(4번의 기준)인 것은 그대로 쓰되, 1번의 과업을 실제로 푸는 화면이면 (가),
   아니면 (나)로 적는다 (화면의 부품 하나가 닮았다고 (가)가 아니다). (가)가 하나라도 있고 모두 두세 개면 더 찾지 않는다. (가)가 없으면 (가)를
   찾는다 (WebSearch) — 이미 찍은 화면은 만든 사람이 부품이나 분위기를 보려고 고른 것이라, 그것만으로 견주면 리뷰가 과업이 다른 제품의
   모습을 잣대로 삼는다 (실험: 운동 기록 화면을 GitHub 프로필·Stripe 문서와만 견주어, 리뷰가 세트 입력 줄을 API 속성 줄에 견주었다).
   같은 과업 제품의 실제 사용 화면이 공개되어 있지 않으면(소개 페이지·로그인 뒤) 데모를 찾아 헤매지 않는다 — 검색 세 번 안에 못 찾으면
   (나)로 채운다 (실험: 공개 데모를 찾아 30여 곳을 찍느라 12분이 걸려 나머지 디자이너가 기다렸다).
3. 새로 찾은 제품은 실제 사용 화면 — 과업을 하는 화면에 실제 데이터가 든 것 — 이 보이는 주소를 mcp__beom-workbench__wb_design_refs(urls=[...]) 로 찍는다.
   로그인 뒤의 화면은 그 제품의 기능 소개·도움말 페이지에 큰 그림으로 실려 있다: 그 페이지를 whole=true 로 찍고, 결과의 pictures(그 페이지에 실린
   큰 그림의 주소) 가운데 제품 화면인 것을 다시 wb_design_refs(urls=[그림 주소]) 로 열면 글자까지 읽히는 크기로 본다.
   제품 소개 페이지의 큰 광고 그림·문구, 로그인·가입 화면, 배경 그림 위에 앱 창을 얹은 홍보용 연출은 견줄 화면이 아니다.
   만들 것이 공개 페이지(소개·가게·행사·작업 모음)면 반대다 — 같은 분야에서 실제로 쓰이는 공개 페이지가 (가)이고, 앱 안의 화면은 견주지 않는다.
   공개 페이지는 wb_design_refs(urls=[...], whole=true) 로 끝까지 찍는다 — 결과의 whole(페이지 전체를 차례로 줄여 놓은 한 장)을 열어, 첫 화면
   뒤에 무엇을 이어 놓았는지(구획마다 달라지는 짜임, 그림의 쓰임, 맺음)까지 5번의 구성에 적는다. bench 의 shot 은 그대로 첫 화면 그림이다.
   공개 페이지는 이미 찍은 것까지 {n}곳 안에서 고른다: 같은 분야에서 잘 만든 것 두세 곳과, 분야는 달라도 디자인으로 인정받은 공개 페이지 한두 곳
   (role "craft") — 같은 분야만 보면 그 분야의 흔한 모습에 갇힌다.
4. 찍힌 그림을 Read 로 열어 확인한다 — 실제 제품 화면이 알아볼 만큼 크게, 잘리지 않고 보이지 않으면 버리고 다른 것을 찾는다. 해상도가 낮거나 일부만
   잘린 그림도 버린다 (이런 그림이 잣대가 되면 시안이 실제보다 높아 보인다).
5. 남긴 화면마다 이 제품이 어떻게 구성했는지 적는다 — 무엇을 어디에 얼마나 크게 두었나, 정보의 밀도, 부품과 상태 표현, 마감에서 잘한 점.
   화면에서 본 것만 쓴다.
마지막에 JSON 하나로만:
{{"task": "핵심 과업", "bench": [{{"product": "제품 이름", "role": "task 또는 craft", "url": "찍은 주소", "shot": "wb_design_refs 가 돌려준 그림 경로",
"composition": "구성", "why": "평이 좋다는 근거"}}]}}
"""

BENCH_BLOCK = """<benchmarks>
견줄 화면 — 실제 제품의 화면이다 (Read 로 연다). 같은 과업을 푸는 제품은 과업·구성·정보 밀도·상태의 잣대, 마감 본보기는 글자·여백·색·
화면의 정보 위계, 상호작용과 표현의 완성도를 견준다. 제품의 개성은 유지한다.
(모습은 브랜드에서 나온다):
{lines}
</benchmarks>
"""

COMPLETE_PROMPT = ROLE + """
뽑힌 첫 화면을 이어받아 제품의 핵심 화면을 끝까지 완성한다 — 화면 {stem}.html, 디자인 시스템 {stem}-system.css (둘 다 이미 있다. 이 파일을 이어서 만든다).

<brief>
{brief}
</brief>
{content}
<chosen>
방향: '{name}' — {story}
이 방향의 자리: {position}
뽑은 리뷰어가 본 것: {verdict}
지킬 것 (이 시안을 서게 하는 것): {keep}
고칠 것: {fixes}
</chosen>
{bench}{guide}{skill_line}1. {stem}.html 과 {stem}-system.css 를 Read 로 열고, 지금 모습을 mcp__beom-workbench__wb_screen_shot(files=[".beom/design/{stem}.html"], both=true) 로 찍어 본다.
   첫 화면은 이 시안이 뽑힌 까닭이다: 지킬 것의 크기와 자리를 줄이거나 다른 틀 안에 넣거나 곁에 그림을 붙이지 않는다. 첫 화면에서는 고칠 것만 고친다.
   {parts_rule}
2. 나머지를 만든다. 공개 페이지면 <content>의 남은 답을 구획으로 이어 맺음까지 간다 — 구획마다 하는 일이 다르고, 첫 화면의 생각은 모습을 바꿔 나타난다.
   첫 화면보다 센 구획을 두지 않는다. 일하는 화면이면 남은 상태(빈 상태·많음·긴 글·오류·끝난 뒤)와 조작, 휴대폰 화면을 끝낸다.
   이 파일이 곧 제품의 화면이다 (구현이 이 파일을 옮긴다 — 화면을 소개하는 글·범례·가짜 창 틀로 감싼 발표용 페이지가 아니다).
   요소마다 무엇을 알려 주는지 답할 수 있어야 남긴다. 색 하나에는 의미 하나. 값은 시스템 파일의 단계만 쓴다 (툴킷이 가짓수를 잰다).
   구획은 여백과 바탕의 톤으로 먼저 나누고 선은 그것으로 안 될 때만.
   {craft}
   {use}
   {image_rule} 첫 화면에 쓴 그림은 그대로 둔다.
3. mcp__beom-workbench__wb_screen_shot(files=[".beom/design/{stem}.html"], both=true, measure=true) 한 번으로 PC·휴대폰을 찍고 툴킷이
   잰 것(measured — 리뷰어가 보는 것과 같은 사실)을 받는다. 그림을 직접 보고 다듬는다 — 잰 것에 걸린 것은 리뷰 전에 고친다. """ + ART_DIRECT + " " + FRAME_CHECK + " " + SELF_CHECK + """
마지막에 JSON 하나로만: {{"file": "{stem}.html", "system": "{stem}-system.css", "name": "{name}"}}
"""

REFINE_PROMPT = ROLE + """
아트 디렉터의 의견대로 화면을 다듬는다 — {stem}.html 과 {stem}-system.css (값은 시스템 파일에서 고친다).

<brief>
{brief}
</brief>
{content}
<review>
화면 관찰: {verdict}
지킬 것 (이 시안을 서게 하는 것): {keep}
고칠 것: {fixes}
툴킷이 이 시안에서 잰 것: {measured}
이 방향의 자리: {position} — 고치는 동안에도 지킨다.
</review>
{bench}{guide}{skill_line}{image_rule}
고침은 먼저 빼기·키우기·옮기기로 푼다 — 새 그림·새 구획·새 장식을 더하는 것은 그것 말고는 풀 수 없을 때만이다. 지적에 없는 곳은 건드리지 않고, 지킬 것의 크기와
자리는 그대로 둔다. 고친 판은 앞 판과 나란히 놓고 보며, 전체로 보아 나빠졌으면 버려진다 (실제로 겪은 일: 고칠 때마다 그림과 틀을 덧붙여 가장 좋던 첫 화면이 작아졌다).
고칠 것이 brief 가 보이라고 한 내용을 지우게 되면 지우지 않는다 — brief 가 우선한다. 그 내용을 한 단위로 묶거나 무게를 나누어 지적을 푼다.
고칠 것을 모두 반영하고, mcp__beom-workbench__wb_screen_shot(files=[".beom/design/{stem}.html"], both=true, measure=true) 한 번으로
PC·휴대폰을 찍고 툴킷이 잰 것을 받아, 직접 보고 지적이 실제로 풀렸는지·새 문제가 없는지 확인한다 (""" + SELF_CHECK + """).
{craft}
{use}
""" + ART_DIRECT + " " + FRAME_CHECK + """ 고침은 이 시안의 브랜드 개념 안에서 한다 — 지적을 풀려고 개념을 걷어 내 흔한 모습으로 돌아가면 다른 시안과 구분되지 않는다.
고치지 않은 고칠 점이 있으면 (brief 와 부딪히거나, 고치면 더 나빠진다고 본 것) declined 에 그 까닭과 함께 적는다 — 다음 리뷰가 그 까닭을 본다.
마지막에 JSON 하나로만: {{"file": "{stem}.html", "declined": [{{"fix": "고치지 않은 고칠 점", "why": "까닭"}}]}}
"""


def _read_gate(settings, run: dict, tmp: Path) -> list[str]:
    """Every designer opens web pages and also reads files, and Claude's Read reaches any path on this PC — keep its reads to the
    product and the toolkit's files (hookgate.scoped_settings)."""
    from beom_workbench import hookgate
    return hookgate.scoped_settings(getattr(settings, "home", None), run.get("id"), tmp)


def _codex_designer(settings, run: dict, cwd: Path, prompt: str, tools: list[str]) -> dict:
    """Read-only Codex. Writes are confined to the studio text tool and the existing design tools."""
    import time
    from beom_workbench.core import agenthome, agents, procjob
    from beom_workbench.core.runner import add_helper_tokens
    agent = agents.get("codex")
    env = agent.env(run)
    env.update(agenthome.prepare(settings, "codex", run))
    server = agents._mcp_server(settings, run)
    server["env"]["BEOM_WORKBENCH_ROLE"] = "studio"
    server["env"]["BEOM_WORKBENCH_STUDIO_WRITE"] = "1" if "Write" in tools else "0"
    allowed = ["wb_studio_file"] + [t.split("__")[-1] for t in tools if t.startswith("mcp__")]
    policy = run.get("policy") or {}
    cfg = agents.codex_mcp_config(server)
    cfg += agents.codex_isolation(policy, Path(env["CODEX_HOME"]) if env.get("CODEX_HOME") else None)
    cfg += [f"mcp_servers.{agents.MCP_NAME}.enabled_tools={json.dumps(allowed)}",
            'approval_policy="never"', 'features.shell_tool=false']
    if run.get("effort"):
        cfg.append("model_reasoning_effort=" + json.dumps(run["effort"]))
    argv = [*agent.base(), "exec", "--json", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
            "-C", str(cwd), *(s for v in cfg for s in ("-c", v)), *(["-m", run["model"]] if run.get("model") else []), "-"]
    prompt = ("시안 폴더는 .beom/design 이다. Read·Glob·Write·Edit 은 wb_studio_file(file, content)로 한다. "
              "file 은 시안 폴더 기준, 쓰기는 전체 본문을 content 로 보낸다. 이미지는 view_image 로 본다. "
              "도구는 접두사를 뺀 도구 이름으로 찾는다. 셸을 쓰지 않는다.\n" + prompt.replace("mcp__beom-workbench__", ""))
    start = time.monotonic()
    try:
        out, err, cut = _run_timed(settings, run, argv, prompt, cwd, env, idle=procjob.idle_seconds(settings))
        res = agents.codex_helper_result(out)
        add_helper_tokens(settings, run, res)
        if cut or not res["ok"]:
            res.update(ok=False, error="디자이너 응답 중단" if cut else (err[-300:] if not out.strip() else res["error"]))  # cut: stderr tail for studio status
        res["secs"] = round(time.monotonic() - start)
        return res
    except OSError as exc:
        return {"ok": False, "cost_usd": 0, "error": str(exc)}
    finally:
        try:
            agenthome.sync_creds(settings, "codex")
        except OSError:
            pass



def _run_designer(settings, run: dict, cwd: Path, prompt: str, tools: list[str] | None = None, *, craft: bool = False) -> dict:
    """One designer call; tried once more when its sign-in was turned down (review.signed_out) — hours of the other designers' work hang on it.
    craft: the call draws or repairs a screen the person receives (agents.helper_run)."""
    from beom_workbench.core import review
    out = _designer_once(settings, run, cwd, prompt, tools, craft=craft)
    if review.signed_out(out):
        spent = float(out.get("cost_usd") or 0)
        out = _designer_once(settings, run, cwd, prompt, tools, craft=craft)
        out["cost_usd"] = round(float(out.get("cost_usd") or 0) + spent, 4)
    return out


def _designer_once(settings, run: dict, cwd: Path, prompt: str, tools: list[str] | None = None, *, craft: bool = False) -> dict:
    """디자이너 에이전트를 한 번 돌린다 — {ok, text, cost_usd, error}."""
    from beom_workbench.core import agenthome, agents, rounds
    agent_id = run.get("agent") or "claude"
    if rounds.helper_exhausted(settings, run):
        return {"ok": False, "cost_usd": 0, "error": "사용자가 설정한 작업 예산에 도달했습니다"}
    run = agents.helper_run(run, craft=craft)
    if agent_id == "codex":
        return _codex_designer(settings, run, cwd, prompt, tools or TOOLS)
    if agent_id != "claude":
        return {"ok": False, "error": f"'{agent_id}' 에이전트는 디자인 스튜디오를 아직 돌리지 못한다 — 시안을 직접 만든다", "cost_usd": 0}
    agent = agents.get(agent_id)
    env = agent.env(run)
    env.update(agenthome.prepare(settings, "claude", run))
    tmp = Path(tempfile.mkdtemp(prefix="wb-studio-"))
    mcp_file = tmp / "mcp.json"
    server = agents._mcp_server(settings, run)
    server["env"] = {**server.get("env", {}), "BEOM_WORKBENCH_ROLE": "studio"}  # 도구가 디자이너의 일(정적 시안)에 맞게 답한다
    mcp_file.write_text(json.dumps({"mcpServers": {agents.MCP_NAME: server}}, ensure_ascii=False), encoding="utf-8")
    root = Path(run["target_root"]).resolve()
    # 결과만이 아니라 차례마다의 도구 호출을 받는다 (stream-json) — 디자이너가 무엇을 되풀이하느라 오래 걸리는지 기록으로 남긴다
    argv = [*agent.base(), "-p", "표준 입력의 디자인 요청을 따른다.", "--output-format", "stream-json", "--verbose",
            # bounded by the person's cost cap, not a turn count of ours (one refine took 55 turns and was cut at 60)
            *rounds.helper_limit_flags(settings, run, agents._claude_flags(agent.exe)),
            "--mcp-config", str(mcp_file), "--strict-mcp-config", "--allowedTools", ",".join(tools or TOOLS),
            "--add-dir", str(root / ".beom"), "--no-session-persistence",
            # 셸은 주지 않는다 — 시안은 파일과 툴킷 도구로 만든다 (실험: 디자이너가 셸로 글꼴을 내려받아 조각 내고, 긴 화면을 잘라 찍을
            # 임시 파일을 만들었다 — 긴 화면은 이제 찍기 도구가 잘라 준다. 글꼴은 웹 글꼴 CDN 으로 충분하다)
            "--disallowedTools", "Bash,PowerShell"]
    argv += _read_gate(settings, run, tmp)
    known = agents._claude_flags(agent.exe)
    if "--permission-mode" in known:
        argv += ["--permission-mode", "acceptEdits"]
    if "--disable-slash-commands" in known:
        argv.append("--disable-slash-commands")
    if run.get("model"):
        argv += ["--model", run["model"]]
    if "--effort" in known:
        argv += ["--effort", run.get("effort") or "high"]
    # Partial messages keep the stream growing while the designer writes a long file or thinks, so a stall can be told from slow work
    # (a 1800-second clock on worked time cut slow but working designers and failed the studio with them)
    streams = "--include-partial-messages" in known
    if streams:
        argv.append("--include-partial-messages")
    from beom_workbench.core.runner import record_cut_helper
    first_cost = 0.0
    try:
        # without partial messages the stream is quiet while the designer thinks — the person's idle rule, with CPU/I-O, decides then
        from beom_workbench.core import procjob
        idle = procjob.idle_seconds(settings)
        out, err, timed_out = _run_timed(settings, run, argv, prompt, cwd, env, idle=idle)
        if timed_out == "stalled":  # the cut try spent tokens too — counted, not dropped
            first_cost = record_cut_helper(settings, run, out)
            left = rounds.budget_left(settings, run)
            if rounds.helper_exhausted(settings, run) or (left is not None and left <= first_cost):
                return {"ok": False, "error": "예산 소진으로 재시도 생략", "estimated": True, "cost_usd": first_cost}
            out, err, timed_out = _run_timed(settings, run, argv, prompt, cwd, env, idle=idle)
    except OSError as e:
        return {"ok": False, "error": str(e), "cost_usd": 0}
    finally:
        try:
            agenthome.sync_creds(settings, "claude")
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(tmp, ignore_errors=True)
    j, calls = None, []
    for line in jsonlines.split(out):
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "result":
            j = ev
        elif ev.get("type") == "assistant":
            for b in (ev.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls.append([str(b.get("name") or "").split("__")[-1], _call_note(b.get("input"))])
    from beom_workbench.core import review
    from beom_workbench.core.runner import add_helper_tokens
    add_helper_tokens(settings, run, j)
    if j is None:
        error = ("디자이너가 출력도 CPU·디스크 사용도 없이 멈춤 (두 번)" if timed_out else (err or out or "")[-300:])  # cut: error summary for status
        cut_cost = record_cut_helper(settings, run, out)
        return {"ok": False, "error": error, "cost_usd": round(first_cost + cut_cost, 4), "estimated": True, "calls": calls,
                "timed_out": timed_out}
    return {"ok": not j.get("is_error"), "text": str(j.get("result") or ""), "cost_usd": float(j.get("total_cost_usd") or 0) + first_cost,
            "secs": round(float(j.get("duration_ms") or 0) / 1000), "turns": j.get("num_turns"), "usage": _usage(j), "calls": calls,
            **({"error": f"디자이너가 끝까지 하지 못함 ({review.failure_text(j)})"} if j.get("is_error") else {})}


def _run_timed(settings, run: dict, argv: list[str], prompt: str, cwd: Path, env: dict, idle: float | None = None) -> tuple[str, str, bool | str]:
    """디자이너 프로세스를 돌린다 — 시간 제한은 없다. 출력(부분 메시지)이나 프로세스 트리의 CPU·디스크 사용이 있으면 일하는 것이고,
    도구 호출이 사용자 카드(웹 접속 허락 등)를 띄워 답을 기다리는 동안도 멈춤이 아니다 (실험: 리서처가 웹 접속 카드의 답을 기다리는
    동안 시계에 끊겼다 — 실행기 라운드의 감시와 같은 규칙이다). 끊기면 그때까지의 출력을 돌려준다 (어디까지 했는지 기록에 남는다).
    idle: 출력이 이만큼(사람 답을 기다린 시간은 빼고) 없으면 멈춤으로 끊는다 — 그때 세 번째 값은 "stalled". 부분 메시지 줄은 시계만
    움직이고 쌓지 않는다 (결과를 읽는 데 쓰지 않고, 쌓으면 수십 MB 가 된다)."""
    import threading
    import time

    from beom_workbench.core import inbox
    from beom_workbench.core.runner import kill_tree
    proc = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="replace")
    chunks: dict[str, list[str]] = {"out": [], "err": []}
    heard = [time.monotonic()]

    def pump(stream, key):
        for line in iter(stream.readline, ""):
            heard[0] = time.monotonic()
            if not line.startswith('{"type":"stream_event"'):
                chunks[key].append(line)
        stream.close()
    readers = [threading.Thread(target=pump, args=(proc.stdout, "out"), daemon=True),
               threading.Thread(target=pump, args=(proc.stderr, "err"), daemon=True)]
    for t in readers:
        t.start()
    try:
        proc.stdin.write(prompt)
        proc.stdin.close()
    except OSError:
        pass
    from beom_workbench.common import liveness
    timed_out, act, sampled_at = False, liveness.sample(proc.pid), time.monotonic()
    while proc.poll() is None:  # bound: ends when the designer exits or stalls (no output, no CPU/I-O, no card) for `idle`
        time.sleep(2)
        now = time.monotonic()
        try:
            waiting = bool(inbox.pending(settings, run["id"]))
        except Exception:  # noqa: BLE001 — unreadable: judged by output and activity alone
            waiting = False
        if waiting:
            heard[0] = now  # waiting on a person is not a stall
        if now - sampled_at >= 5:  # a long tool call (a screenshot, a build) prints nothing but works — its CPU/I-O counts
            nxt = liveness.sample(proc.pid)
            if liveness.moved(act, nxt):
                heard[0] = now
            act, sampled_at = nxt, now
        if idle and now - heard[0] > idle:
            timed_out = "stalled"
            kill_tree(proc)
            break
    proc.wait()
    for t in readers:
        t.join(timeout=10)
    if proc.returncode and run.get("agent") == "codex" and not timed_out:
        message = "".join(chunks["err"]).strip() or f"Codex 종료 코드 {proc.returncode}"
        chunks["out"].append("\n" + json.dumps({"type": "turn.failed", "error": {"message": message}}))
    return "".join(chunks["out"]), "".join(chunks["err"]), timed_out


REVIEW_FIELDS = ("evidence_gap", "overall", "scores", "verdict", "fixes", "review_fixes", "lint", "bar", "keep", "worse")  # one review of a look, kept per round


def _back_to_best(c: dict, work: Path, hist: Path) -> bool:
    """가장 좋았던 판(keep_if_best)으로 파일과 그 판의 리뷰를 되돌린다. 점수 차이로 되돌리지 않는다 — 흔들림 폭 안의 차이로, 리뷰의 [필수]를 고친 판을
    0.1점 차로 버리고 고치기 전 판을 낸 적이 있다 (실험: 열람실 좌석 예약 6.8 → 6.7)."""
    b = c.get("best")
    if not (b and b["round"] != c.get("round_now", b["round"])):
        return False
    for name in (f"{c['stem']}.html", f"{c['stem']}-system.css"):
        if (hist / f"r{b['round']}-{name}").is_file():
            shutil.copyfile(hist / f"r{b['round']}-{name}", work / name)
        elif name.endswith("-system.css"):
            (work / name).unlink(missing_ok=True)
    c.update({k: b.get(k) for k in REVIEW_FIELDS})
    c["round_now"] = b["round"]
    return True


def _edit_evidence(candidate: dict, *, required: bool = False) -> bool:
    """Only specific observations warrant edits."""
    for fix in candidate.get("review_fixes") or []:
        if not isinstance(fix, str):
            continue
        text = fix.strip()
        if required and not text.startswith("[필수]"):
            continue
        if text.removeprefix("[필수]").removeprefix("[권장]").strip():
            return True
    return False


def _why(looks: list[dict]) -> dict:
    """{시안: {verdict, fixes}} — 리뷰어가 점수를 매긴 까닭. 리뷰어는 세션을 남기지 않으므로 기록에 이것이 없으면 방향이 왜 떨어졌는지 알 길이 없다."""
    return {x["label"]: {"verdict": x.get("verdict") or "", "fixes": list(x.get("fixes") or [])} for x in looks if x.get("label")}


def _last_json(text: str, key: str):
    from beom_workbench.core.designreview import _objects
    for j in _objects(text):
        if isinstance(j, dict) and key in j:
            return j[key]
    return None


def _objects_of(text: str):
    from beom_workbench.core.designreview import _objects
    return _objects(text)


def _stem_of(label: str, stems: list[str]) -> str | None:
    """리뷰어가 돌려준 이름 → 시안 파일 이름. 리뷰어는 'brand-2 땀전표'·'look-a (원고지)' 처럼 파일 이름 뒤에 브랜드 이름을 붙이기도 한다
    (그대로 쓰니 없는 파일을 다음 디자이너에게 넘기고, 점수가 시안에 붙지 않아 기준을 넘은 시안도 다시 다듬었다). 긴 이름부터 맞춘다
    ('look-a' 가 'look-ab' 에 붙지 않게)."""
    low = str(label or "").strip().lower()
    for s in sorted(stems, key=len, reverse=True):
        t = s.lower()
        if low == t or low.startswith(t + " ") or low.startswith(t + "(") or low.startswith(t + ".") or low.startswith(t + ":"):
            return s
    hits = [s for s in stems if s.lower() in low]
    return hits[0] if len(hits) == 1 else None


def _call_note(inp) -> str:
    """도구 호출 하나를 한 줄로 — 어느 파일을 읽고 고치고 찍었나."""
    if not isinstance(inp, dict):
        return ""
    for k in ("file_path", "files", "urls", "query", "url", "pattern", "name"):
        if inp.get(k):
            v = inp[k]
            text = ", ".join(Path(str(x)).name for x in v) if isinstance(v, list) else (Path(str(v)).name if k == "file_path" else str(v))
            return (text + (" (휴대폰)" if inp.get("mobile") else ""))[:80]
    return ""


def _usage(j: dict) -> dict:
    """모델별 토큰(천 단위) — {모델: [입력, 캐시 읽기, 캐시 쓰기, 출력]}. 시간·비용이 뛰었을 때 어느 모델이 무엇을 많이 썼는지 본다."""
    out = {}
    for name, u in (j.get("modelUsage") or {}).items():
        if isinstance(u, dict):
            out[name] = [round((u.get(k) or 0) / 1000) for k in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "outputTokens")]
    return out


def _took(outs: list[dict]) -> list:
    """디자이너마다 걸린 시간(초)·차례 수·비용·모델별 토큰 — 어느 단계가 오래 걸리는지 기록으로 본다."""
    def tally(calls):
        n: dict[str, int] = {}
        for name, _ in calls or []:
            n[name] = n.get(name, 0) + 1
        return n
    return [[o.get("secs"), o.get("turns"), round(o.get("cost_usd") or 0, 2), o.get("usage") or {}, tally(o.get("calls"))] for o in outs]


_SETTLE = 4.0  # limit: seconds before the next start is measured, so that it sees what the one just started takes
_ASK_AGAIN = 10.0  # limit: seconds between two looks at a busy PC


def _busy(first: bool) -> str:
    """Why this PC has no room for one more designer right now, or ''. The PC is shared with the person's other programs: a designer
    starts only when what it holds fits with the usual margin, and one more beside others only when the processor is not busy either.
    The first of a group does not wait for the processor: alone it mostly waits for the model's answer, and a PC that stays busy for
    hours would otherwise never start."""
    from beom_workbench.core import machine
    free = machine.free_gb()
    if free is not None and free < HELPER_RAM_GB + imagegen.SPARE_RAM_GB:
        return f"PC 에 여유가 날 때까지 다음 디자이너가 기다리는 중 — 남은 메모리 {free:.1f}GB, 필요한 메모리 {HELPER_RAM_GB + imagegen.SPARE_RAM_GB:g}GB"
    cpu = None if first else machine.cpu_now()
    if cpu is not None and cpu > machine.CPU_BUSY:
        return f"PC 에 여유가 날 때까지 다음 디자이너가 기다리는 중 — CPU 사용률 {cpu:.0f}%, 기준 {machine.CPU_BUSY}% 이하"
    return ""


def _parallel(jobs: list, note=None) -> list:
    """디자이너 여럿을 함께 — PC 에 여유가 있는 만큼만 동시에, 없으면 앞사람이 끝나거나 여유가 날 때까지 기다린다 (note 로 알린다).
    결과는 넣은 차례대로."""
    import threading
    import time
    if not jobs:
        return []
    turn, running = threading.Lock(), []

    def go(job):
        with turn:  # one start at a time: two that measure together would both see the same free room
            told = ""
            while (why := _busy(not running)):  # bound: ends when the PC has room or the person stops the run
                if note and not told:
                    note("room_wait", why=why)
                told = why
                time.sleep(_ASK_AGAIN)
            running.append(1)
            if len(jobs) > 1:
                time.sleep(_SETTLE)
        try:
            return job()
        finally:
            running.pop()
    with ThreadPoolExecutor(max_workers=len(jobs)) as ex:
        return list(ex.map(go, jobs))


def _lint(audit, det: list[dict] | None = None, audited: bool = True, why: str = "", det_error: str = "") -> list[str]:
    """툴킷의 시안 점검과 같은 판정 — AI 티와 PC 화면 깨짐 (계획을 받을 때 같은 것을 본다: 스튜디오에서 고치지 않으면 계획이 되돌아오고,
    에이전트가 시안을 고치면 리뷰를 다시 받아야 했다 — 실험).
    audited: the screen check was asked for. Asked for and missing (no audit), the look must not pass on checks that never ran —
    before, a missing audit gave no lines and the blocking check read it as clean. why: what the capture said (its first error).
    det_error: the external detector was asked for and did not run — said as material, not as a fix (the studio runs on with
    its own rules when the detector cannot be had)."""
    from beom_workbench.modules.run import DETECTOR_SAME, PAGE_ONLY_TELLS, SIAN_BROKEN, TELLS, _design_findings
    head = []
    if audited and not audit:
        head.append(NOT_CHECKED + (f"{why} — " if why else "")
                    + "시안 HTML 이 열린 채 그대로 머무는지(스스로 다른 주소로 가거나 끝나지 않는 스크립트가 없는지) 확인한다")
    if det_error:
        head.append(DETECTED + f"외부 검출기가 돌지 않아 그 규칙으로는 보지 못함 ({det_error})")
    fix, adv = _design_findings(audit) if audit else ([], [])
    tells = [x[5:].strip(" :—") for x in adv if x.startswith("AI 티") and not any(TELLS[k] in x for k in PAGE_ONLY_TELLS)]
    broken = [x for x in fix if any(k in x for k in SIAN_BROKEN)]
    have = {k for k, label in TELLS.items() if any(label in t for t in tells)}
    seen, ext = {}, []
    # 외부 검출기 — 우리 점검기가 같은 것을 이미 잡았으면 겹쳐 싣지 않는다. 같은 규칙이 여러 곳이면 검출기가 가장 무겁게 본 것 하나로
    for f in sorted(det or [], key=lambda f: f.get("severity") != "warning"):
        if f.get("rule") in seen or DETECTOR_SAME.get(f.get("rule")) in have:
            continue
        seen[f.get("rule")] = True
        ext.append((f.get("severity") == "warning", f"{f.get('name')} ({f.get('snippet') or f.get('rule')})"[:160]))
    # 앞 셋은 계획을 받을 때 똑같이 걸리는 것(고쳐야 넘어간다). 검출기 사실은 검출기의 심각도를 따른다 — 경고는 고칠 것, 참고는 아트 디렉터가
    # 판단할 재료(브랜드가 일부러 고른 것일 수 있다). 전에는 경고도 참고로만 넘겨, 점수를 쫓지 않는 다듬기에서는 제목과 본문이 같은 16px 인
    # 시안이 그대로 나갔다 (실험: 최종 시안 6개 중 3개에 검출기 경고가 남았다)
    return (head + ["AI 티 — " + t for t in tells] + ["PC 화면 깨짐 — " + b for b in broken]
            + [UNREADABLE + c for c in _color_defects(fix)]
            + [(DETECTED_WARN if warn else DETECTED) + t for warn, t in ext])


NOT_CHECKED = "화면 점검을 하지 못함 — "      # the look's screen check did not run — blocking: nothing was measured to pass it on
DETECTED = "AI 기본값(검출기) — "            # 검출기가 참고(advisory)로 본 것 — 고칠 것에 넣지 않는다
DETECTED_WARN = "AI 기본값(검출기 경고) — "  # 검출기가 경고(warning)로 본 것 — 고칠 것
UNREADABLE = "읽기 어려운 색 (구현 디자인 점검과 같은 판정) — "


def _color_defects(fix: list[str]) -> list[str]:
    """The design check's colour findings (text contrast, faint field edges, faint focus), one line per cause. The look's system.css
    becomes the product's token file, so a colour the look gets wrong comes back on every screen in the build's design check —
    request5: a muted-text token at 4.17:1 and a #c9d3c8 field edge were measured here but never shown to the designer, then
    surfaced as 504 findings over 88 screens and a fix pass that moved the approved colours. Same audit, so no extra load."""
    from beom_workbench.modules.run import _COLOR_CAUSE
    groups: dict[tuple, list[str]] = {}
    for f in fix:
        m = _COLOR_CAUSE.match(f)
        if m:
            key = (m.group(1), m.group(2).lower())
        elif f.startswith("대비 부족"):
            key = (f.split(" — ", 1)[0],)
        elif f.startswith("포커스 표시가 없음"):
            key = ("포커스 표시가 없음",)
        else:
            continue
        groups.setdefault(key, []).append(f)
    # Every cause, uncut: these lines are the look's blocking defects, and the pass gate and the 'fewer defects than before'
    # check count them — a cap at six hid causes past it and made 10 → 7 read as no progress. Repeats of one cause are already
    # folded into one line ('외 N곳'), so the list stays as long as the number of distinct causes.
    return [items[0] + (f" 외 {len(items) - 1}곳" if len(items) > 1 else "") for items in groups.values()]


def _blocking(lint: list[str] | None) -> list[str]:
    return [x for x in lint or [] if not x.startswith(DETECTED)]


def _detect(settings, files: list[Path]) -> tuple[dict[str, list[dict]], dict[str, str]]:
    """외부 디자인 검출기(툴킷이 설치해 쓰는 오픈소스 규칙 모음)로 시안 파일을 정적으로 — 모델이 기본으로 고르는 모습(팔레트·장식)을
    예시 글이 아니라 잰 사실로 디자이너와 아트 디렉터에게 준다. → (findings by look, why it did not run by look). A look the
    detector did not run on is named with the reason — before, it was dropped with no word and read as 'no generated look found'
    (점검은 화면 점검기로 이어 간다). Not asked for (no settings, turned off): both empty."""
    import os
    if settings is None or os.environ.get("BEOM_WORKBENCH_DESIGN_DETECTOR") == "0":
        return {}, {}
    from beom_workbench.core import designlint
    out: dict[str, list[dict]] = {}
    failed: dict[str, str] = {}
    for f in files:
        system = f.with_name(f.stem + "-system.css")
        try:
            res = designlint.scan(settings, [str(f)] + ([str(system)] if system.is_file() else []))
        except Exception as e:  # noqa: BLE001
            failed[f.stem] = f"{type(e).__name__}: {e}"[:160]
            continue
        if res.get("ok"):
            out[f.stem] = [x for x in res.get("findings") or [] if x.get("category") == designlint.SLOP]
        else:
            failed[f.stem] = str(res.get("error") or "결과 없음")[:160]
    return out, failed


_DECL = re.compile(r"([a-z-]+)\s*:\s*([^;\"'}]+)", re.I)
_RAW = re.compile(r"#[0-9a-f]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch)\(|(?<![\w.-])(?:[1-9]\d*|\d*\.\d+)(?:px|rem|em)\b", re.I)


def _off_system(html: Path) -> list[str]:
    """화면 파일(시스템 파일이 아닌 곳)에 직접 쓴 색·길이 값 — style 속성과 <style> 안. 디자인 시스템을 세워 두고도 화면에서 값을
    따로 쓰면 같은 부품이 여러 모양으로 갈라진다 (맥락 없는 비평: 단추 모양 다섯 가지). 판정이 아니라 잰 사실."""
    try:
        text = html.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    sheets = [re.sub(r"/\*.*?\*/", "", s, flags=re.S) for s in re.findall(r"<style[^>]*>(.*?)</style>", text, re.S | re.I)]
    chunks = [b for s in sheets for b in re.findall(r"\{([^{}]*)\}", s)] + [a or b for a, b in re.findall(r"\sstyle\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", text, re.I)]  # both quote styles
    out = []
    for ch in chunks:
        for prop, val in _DECL.findall(ch):
            if prop.startswith("--") or "var(" in val:
                continue
            if _RAW.search(val):
                out.append(f"{prop}: {val.strip()[:40]}")
    return out


def _measure_bench(work: Path, bench: list[dict]) -> None:
    """견줄 실제 제품 화면을 시안과 같은 점검기·같은 화면 크기로 잰다 (그림 면적·테두리 상자·가짓수) — 리뷰어와 디자이너가 '실제 제품은
    이만큼, 우리는 이만큼'을 같은 말로 본다. 그림 파일 주소나 열지 못한 곳은 재지 않는다."""
    from beom_workbench.core import screens
    (work / "shots").mkdir(parents=True, exist_ok=True)
    pages, idx = [], []
    for i, b in enumerate(bench):
        u = b.get("url") or ""
        if not u.startswith(("http://", "https://")) or re.search(r"\.(png|jpe?g|webp|gif|avif|svg)(\?|$)", u, re.I):
            continue
        pages.append({"url": u, "out": str(work / "shots" / f"bench-{i + 1}.png"), "width": screens.DESKTOP[0], "height": screens.DESKTOP[1],
                      "wait_ms": 2500, "full_page": False, "timeout_ms": 30000, "audit": True})
        idx.append(i)
    if not pages:
        return
    try:
        got = screens.capture(pages)
    except Exception as e:  # noqa: BLE001 — 재지 못해도 그림으로는 견준다
        # leave the reason on each product, so 'no measured facts' is not read as a product that has none
        for i in idx:
            bench[i]["variety_error"] = f"화면 엔진으로 재지 못함 ({type(e).__name__}: {str(e)[:120]})"
        return
    for i, g in zip(idx, got):
        v = ((g or {}).get("audit") or {}).get("variety")
        if v:
            bench[i]["variety"] = v
        else:
            bench[i]["variety_error"] = "재지 못함 — " + ("; ".join((g or {}).get("errors") or []) or "점검 결과 없음")[:160]


_HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")


def _shoot(root: Path, files: list[Path], prefix: str, settings=None, screen: bool = True, out_dir: Path | None = None) -> list[dict]:
    """리뷰어가 볼 그림 — PC·휴대폰. pc·mobile 은 첫 화면(실제 제품 화면과 같은 틀), pc_parts·mobile_parts 는
    페이지 끝까지 화면 높이씩 이어 찍은 조각 (첫 화면보다 긴 페이지만). 첫 화면만 넘기던 때는 리뷰어가 보드의 위쪽 2할만 받아, 나머지를 보려고
    폴더를 뒤져 디자이너가 작업 중에 찍은 옛 판 조각을 열었다 (실험: 브랜드 리뷰가 그림 36장을 열다 턴 한도에 걸려 스튜디오가 멈췄다).
    Every design review takes its pictures here, so no review path can hand a reviewer only the top of a look (out_dir: where they go)."""
    from beom_workbench.core import screens
    out_dir = out_dir or root / ".beom" / "design" / "shots"
    out_dir.mkdir(parents=True, exist_ok=True)
    with screens.serve_folder(root) as srv:
        pages = []
        for f in files:
            for phone in (False, True):
                out = out_dir / f"{prefix}-{f.stem}{'-m' if phone else ''}.png"
                out.unlink(missing_ok=True)  # a failed capture must not inherit an earlier screenshot
                for old in out_dir.glob(f"{out.stem}-part*.png"):  # 앞 판의 조각 — 이번 판이 더 짧으면 뒤쪽 조각이 옛 판으로 남는다
                    old.unlink(missing_ok=True)
                spec = {"file": f.relative_to(root).as_posix(), "mobile": phone, "wait_ms": 800, **({"audit": True} if screen else {})}
                pg = screens.page_spec(spec, None, root, str(out), file_base=srv.base)
                pg.update(parts=True, scroll=True)
                pages.append(pg)
        got = screens.capture(pages)
    if len(got) != len(pages):
        raise RuntimeError("시안 화면 점검 결과가 일부 누락됨")
    from beom_workbench.core.brief import retry_static
    retry_static(root, [f for f in files for _ in (0, 1)], pages, got)
    # per look: its PC result and its phone result
    pc_of = [got[2 * i] for i in range(len(files))]
    m_of = [got[2 * i + 1] for i in range(len(files))]
    det, det_failed = _detect(settings, files)

    def parts(r: dict | None) -> list[str]:
        return [Path(p).relative_to(root).as_posix() for p in (r or {}).get("parts") or [] if Path(p).is_file()]

    def coverage(i: int) -> str:
        # what the pictures and the screen check of this look did not cover (a timer that fired part-way, a box whose content
        # the picture does not hold, sheets the check could not read) — the reviewer and the designer read it in the look's note
        lines = []
        for r, view in ((pc_of[i], "PC"), (m_of[i], "휴대폰")):
            lines += [f"{view}: {x}" for x in screens.coverage_notes(r or {})]
        return " / ".join(dict.fromkeys(lines))

    def why(r: dict | None) -> str:
        return "; ".join((r or {}).get("errors") or [])[:160]
    items = [{"label": f.stem, "pc": (out_dir / f"{prefix}-{f.stem}.png").relative_to(root).as_posix(),
              "mobile": (out_dir / f"{prefix}-{f.stem}-m.png").relative_to(root).as_posix(),
              "pc_parts": parts(pc_of[i]), "mobile_parts": parts(m_of[i]),
              "lint": _lint((pc_of[i] or {}).get("audit"), det.get(f.stem), audited=screen, why=why(pc_of[i]),
                            det_error=det_failed.get(f.stem, "")),
              # a draft shot without the screen check still says how long the page is — its screen-high pieces, the unit the check uses
              "variety": ((pc_of[i] or {}).get("audit") or {}).get("variety") if screen
              else ({"page": {"screens": len((pc_of[i] or {}).get("parts") or [])}} if (pc_of[i] or {}).get("parts") else None),
              "off_system": _off_system(f) if screen else []} for i, f in enumerate(files)]
    for i, it in enumerate(items):
        if screen and m_of[i] is not None:
            # A desktop audit says nothing about narrow breakpoints. Share detector results across widths.
            phone = m_of[i]
            for issue in _lint(phone.get("audit"), why=why(phone)):
                mobile_issue = issue.replace("PC 화면", "휴대폰 화면")
                if mobile_issue not in it["lint"]:
                    it["lint"].append(mobile_issue if mobile_issue != issue else f"휴대폰 · {issue}")
        if any((r or {}).get("static_preview") for r in (pc_of[i], m_of[i])):
            it["static_preview"] = True
        incomplete = [f"{view} · {why}" for result, view in ((pc_of[i], "PC"), (m_of[i], "휴대폰"))
                      for why in (result or {}).get("partial_why") or []]
        for result, view in ((pc_of[i], "PC"), (m_of[i], "휴대폰")):
            if len(parts(result)) < len((result or {}).get("parts") or []):
                incomplete.append(f"{view} · 분할 화면 파일 누락")
        if incomplete:
            it["partial_capture"] = " / ".join(incomplete)
        cov = coverage(i)
        if cov:
            it["coverage"] = cov
            it["note"] = "점검·그림이 다 보지 못한 것 — " + cov
    missing = [it[key] for i, it in enumerate(items) for key, result in (("pc", pc_of[i]), ("mobile", m_of[i]))
               if it[key] and (not (root / it[key]).is_file() or (result or {}).get("ok") is False)]
    if missing:  # 그림 없이 리뷰를 돌리면 리뷰어가 보지도 않고 점수를 낸다 — 조용히 넘기지 않는다
        raise RuntimeError("리뷰할 시안 그림을 찍지 못함: " + ", ".join(missing[:4]))
    return items


def _evidence_gap(shot: dict, root: Path | None = None) -> str:
    """Unrendered content is not a design defect. Preserve the draft without ranking it."""
    if shot.get("static_preview"):
        return "정적 미리보기만 있어 실제 동작 화면 확인 필요"
    if not shot.get("pc") or not shot.get("mobile"):
        return "PC와 휴대폰 화면을 모두 확인하지 못함"
    if shot.get("partial_capture"):
        return "화면 일부 미확인 · " + str(shot["partial_capture"])
    if root is not None:
        for view in ("pc", "mobile"):
            for file in [shot[view], *(shot.get(view + "_parts") or [])]:
                try:
                    path = root / file
                    if not path.is_file() or not path.stat().st_size:
                        return "화면 파일이 없거나 비어 있음"
                except OSError:
                    return "화면 파일을 확인하지 못함"
    return ""


def _visual_key(root: Path, shot: dict) -> str | None:
    """Exact, run-local evidence only. Missing screens, previews and partial coverage need review."""
    import hashlib
    if not shot.get("pc") or not shot.get("mobile") or shot.get("coverage") or shot.get("static_preview"):
        return None
    digest = hashlib.sha256()
    try:
        for view in ("pc", "mobile"):
            paths = [shot[view], *(shot.get(view + "_parts") or [])]
            digest.update(f"{view}:{len(paths)}:".encode())
            for name in paths:
                data = (root / name).read_bytes()
                if not data:
                    return None
                digest.update(hashlib.sha256(data).digest())
    except OSError:
        return None
    return digest.hexdigest()


def _look_sig(work: Path, stem: str) -> str:
    """Fingerprint of a look's own files (screen and its system css) — to tell whether a refine call changed anything."""
    import hashlib
    h = hashlib.sha1()
    for name in (f"{stem}.html", f"{stem}-system.css"):
        try:
            h.update(name.encode() + b"|" + (work / name).read_bytes() + b"|")
        except OSError:
            h.update(name.encode() + b"|-|")
    return h.hexdigest()


def _have_block(root: Path, refs: list[dict]) -> str:
    """Reference screens the agent already captured for this product — the researcher checks these before searching anything."""
    lines = [f"- {r.get('url')}: {(root / str(r['shot'])).as_posix()}" for r in refs or [] if r.get("shot")]
    return ("<captured>\n이미 찍은 참고 화면 (주소: 그림):\n" + "\n".join(lines) + "\n</captured>\n\n") if lines else ""


def _product_keys(b: dict) -> set[str]:
    """같은 제품인지 가르는 열쇠 — 이름(글자·숫자만, 소문자)과 페이지 주소(호스트에서 www. 뺌 + 경로, 질의 뺌).
    호스트만으로 가르지 않는다 — 한 호스트에 여러 제품이 있다 (앱 스토어·갤러리)."""
    from urllib.parse import urlparse
    keys = set()
    name = re.sub(r"[\W_]+", "", str(b.get("product") or "")).lower()
    if name:
        keys.add("n:" + name)
    u = urlparse(str(b.get("url") or ""))
    host = (u.hostname or "").lower().removeprefix("www.")
    if host:
        keys.add("u:" + host + (u.path.rstrip("/") or ""))
    return keys


def _sheet_of(root: Path, shot: str) -> str | None:
    """The whole-page sheet of a picture under the target folder (screens.page_sheet), as a path from that folder; None for one screen."""
    from beom_workbench.core import screens
    try:
        sheet = screens.page_sheet(root / shot)
        return sheet.relative_to(root).as_posix() if sheet else None
    except (OSError, ValueError):
        return None


def _capture_index(settings, run: dict, root: Path, refs: list[dict]) -> dict[str, set[str]]:
    """Keep URL and shot together. An unrelated file inside the project is not research."""
    from beom_workbench.core import inbox

    pairs = [(r.get("url"), r.get("shot")) for r in refs or []]
    try:
        events = inbox.events(settings, run["id"])[0]
    except Exception:  # noqa: BLE001
        events = []
    for event in events:
        if event.get("kind") != "design_refs":
            continue
        urls, shots = event.get("urls"), event.get("shots")
        if isinstance(urls, list) and isinstance(shots, list) and len(urls) == len(shots):
            pairs.extend(zip(urls, shots))
    result: dict[str, set[str]] = {}
    for url, shot in pairs:
        if not url or not shot:
            continue
        try:
            path = (root / str(shot)).resolve()
            rel = path.relative_to(root).as_posix()
            if path.is_file():
                result.setdefault(rel, set()).add(str(url))
        except (ValueError, RuntimeError, OSError):
            continue
    return result


_working_capture = set()


def _renderer_problem() -> str:
    """Verify the local Windows renderer before spending a model turn or moving a prior design."""
    import os, sys
    if sys.platform != "win32":
        return ""
    from beom_workbench.core import screens
    key = (sys.executable, os.getenv("QTWEBENGINE_DISABLE_SANDBOX"), os.getenv("QTWEBENGINEPROCESS_PATH"))
    if key in _working_capture:
        return ""
    try:
        with tempfile.TemporaryDirectory(prefix="beom-preview-") as directory:
            base = Path(directory)
            (base / "test.html").write_text("<!doctype html><title>Preview</title><h1>Preview</h1>", "utf8")
            png = base / "preview.png"
            spec = screens.page_spec({"file": "test.html"}, None, base, str(png))
            rows = screens.capture([spec])
            if not rows or not rows[0].get("ok") or not png.is_file() or not png.stat().st_size:
                return "화면 확인 엔진이 미리보기를 만들지 못했습니다. 시안 생성은 시작하지 않았습니다."
    except Exception as exc:
        return f"화면 확인 준비 실패. 시안 생성 전 중지했습니다. {exc}"
    _working_capture.add(key)
    return ""


def run_studio(settings, run: dict, brief: str, refs: list[dict], log=None, web: bool = True, budget: float | None = None) -> dict:
    """(내용 ‖ 견줄 화면) → 방향 → 첫 화면들 → 고르기 → 완성 → 다듬기 한 번 (앞 판보다 나빠지면 앞 판).
    web=False(사용자가 웹 접속을 허락하지 않음)면 견줄 화면을 찾지 않는다.
    budget: 이 실행의 비용 상한에서 남은 금액(달러, 없으면 None) — 다 쓰면 다듬기를 더 하지 않고 가장 좋았던 판을 낸다
    (다듬기는 더 낫게 하는 단계라 멈춰도 낼 시안이 있다. 앞 단계는 멈추면 낼 것이 없어 끝까지 간다).
    결과: {ok, looks: [{file, system, name, overall, bar, scores, verdict, fixes}], bench: [...], cost_usd, steps}."""
    root = Path(run["target_root"]).resolve()
    work = root / ".beom" / "design"
    if (run.get("agent") or "claude") not in ("claude", "codex"):
        return {"ok": False, "error": "선택한 에이전트는 스튜디오를 지원하지 않습니다"}
    if work.resolve() != work or (work.parent / "looks").resolve() != work.parent / "looks":
        return {"ok": False, "error": "시안 폴더가 다른 경로로 연결되어 있습니다"}
    if budget is not None and budget <= 0:
        return {"ok": False, "error": "남은 작업 예산이 없어 새 시안을 시작하지 않았습니다.", "cost_usd": 0.0, "steps": []}
    problem = _renderer_problem()
    if problem:
        return {"ok": False, "error": problem, "cost_usd": 0.0, "steps": [], "retryable": False}
    backup = None
    if work.is_dir() and any(work.iterdir()):
        # Preserve previous work even on cancellation, partial output, quota or setup failure.
        backup = Path(tempfile.mkdtemp(prefix="design-history-", dir=work.parent))
        work.rename(backup / "design")
    result = {}
    try:
        result = _make_studio(settings, run, brief, refs, log, web, budget, root, work)
        return result
    finally:
        if backup is not None and not result.get("ok"):
            if work.exists():
                work.rename(backup / "incomplete")
                if result.get("error"):
                    result["error"] = result["error"].replace(work.as_posix(), (backup / "incomplete").as_posix())
            (backup / "design").rename(work)


def _make_studio(settings, run, brief, refs, log, web, budget, root, work):
    from beom_workbench.core import designreview
    work.mkdir(parents=True, exist_ok=True)
    ref_lines = "\n".join(f"- {r['url']}: {(root / r['shot']).as_posix()}" for r in refs) or "- (없음)"
    cost, steps = 0.0, []

    def note(step: str, **data):
        steps.append({"step": step, **data})
        if log:
            log(step, **data)

    from beom_workbench.core import designskills
    def parallel(jobs: list) -> list:
        return _parallel(jobs, note)

    def fail(error: str) -> dict:
        # Say what was already made: told only "240초 안에 끝나지 않음", the agent called the studio again, which cleared these files
        # and redrew everything from zero (another 15 minutes of designers)
        made = sorted(f.name for f in work.glob("*.html"))
        if made:
            error += (f" — 이 스튜디오가 만든 시안은 {work.as_posix()} 에 남아 있다 ({', '.join(made)}). 다시 부르면 이 시안을 보관하고 처음부터"
                      " 다시 만든다")
        return {"ok": False, "error": error, "cost_usd": round(cost, 4), "steps": steps}

    def spent(stage: str) -> bool:
        if budget is None or cost < budget:
            return False
        note("budget_stop", stage=stage, spent=round(cost, 4), limit=budget)
        return True

    cap_error = "작업 예산을 사용했습니다. 검토가 끝나지 않은 시안에는 통과 표시를 붙이지 않습니다."

    def found(res: dict) -> list[dict]:
        """The real product screens a researcher's answer names — only the ones the toolkit itself captured in this run."""
        captured = _capture_index(settings, run, root, refs)
        got, seen = [], set()
        for b in _last_json(res.get("text") or "", "bench") or []:
            if not isinstance(b, dict) or not b.get("shot"):
                continue
            p = Path(str(b["shot"]))
            p = p if p.is_absolute() else root / p
            try:
                rel = p.resolve().relative_to(root).as_posix()
            except (ValueError, RuntimeError, OSError):
                continue
            urls = captured.get(rel, set())
            url = str(b.get("url") or "")
            if not url and len(urls) == 1:
                url = next(iter(urls))
            item = {"product": str(b.get("product") or "")[:60],  # cut: a product name is a short label
                    "role": b.get("role") if b.get("role") in ("task", "craft") else "",
                    # 다시 열어 잴 주소는 툴킷이 찍은 기록에 있는 것만 — 디자이너가 적은 아무 주소나 브라우저로 열지 않는다
                    "url": url, "shot": rel,
                    "composition": " ".join(str(b.get("composition") or "").split())[:400],  # cut: the researcher's note beside the picture, which holds the whole page
                    "why": str(b.get("why") or "")[:200]}  # cut: a one-line reason for the record
            keys = _product_keys(item)
            if url in urls and not keys & seen and not any(g["shot"] == rel for g in got):
                seen |= keys
                got.append(item)
        for g in got:  # a page shot to its end (wb_design_refs whole=true) — its sheet goes to designers and the reviewer
            sheet = _sheet_of(root, g["shot"])
            if sheet:
                g["sheet"] = sheet
        return got

    # 0) What must be on the screen, its words and each picture's job, and the real screens to learn from: both before any drawing. A
    # planner that gave no plan does not stop the studio: the designers then work from the brief alone, and the record says so.
    cg = designskills.guide(settings, "content", run)

    def planned() -> dict:
        return _run_designer(settings, run, work, designcontent.PROMPT.format(brief=brief, guide=cg["text"]), CONTENT_TOOLS)

    def benchmarks() -> dict:
        if not web:
            return {"bench": [], "cost_usd": 0, "error": "웹 접속을 허락하지 않아 견줄 화면 없이 진행"}
        res = _run_designer(settings, run, work, BENCH_PROMPT.format(brief=brief, n=BENCH, have=_have_block(root, refs)), BENCH_TOOLS)
        got = found(res)[:BENCH + 1]
        _measure_bench(work, got)
        return {**res, "bench": got}

    asked, bn = parallel([planned, benchmarks])
    cost += asked.get("cost_usd", 0) + bn.get("cost_usd", 0)
    plan = designcontent.parse(_objects_of(asked.get("text") or ""))
    surface, content = (plan or {}).get("surface"), designcontent.block(plan)
    if plan:
        (work / "content.json").write_text(designcontent.dumps(plan), encoding="utf-8")
    note("content", surface=surface, answers=len((plan or {}).get("answers") or []), pictures=len((plan or {}).get("pictures") or []),
         missing=designcontent.questions(plan), took=_took([asked]), **({} if plan else {"error": asked.get("error") or "내용 기획의 답을 읽지 못함"}))
    bench = bn.get("bench") or []
    note("bench", products=[b["product"] for b in bench], shots=[b["shot"] for b in bench], took=_took([bn]), **({"error": bn.get("error")} if not bench else {}))
    rule = {"craft": designreview.craft(surface), "content": content, "use": designcontent.USE if plan else ""}
    seen_by = {"surface": surface, "content": content}

    def render_bench() -> str:
        lines = "\n".join(f"- {b['product']}" + (f" ({'같은 과업을 푸는 제품' if b.get('role') == 'task' else '마감 본보기'})" if b.get("role") else "")
                          + f": {(root / b['shot']).as_posix()}"
                          + (f" (첫 화면) · 페이지 전체: {(root / b['sheet']).as_posix()}" if b.get("sheet") else "") + f" — {b['composition']}"
                          + (f"\n  툴킷이 잰 것 — {designreview.measured(b['variety'])}" if b.get("variety") else "") for b in bench)
        return BENCH_BLOCK.format(lines=lines) if bench else ""
    bench_block = render_bench()

    guides = {st: designskills.guide(settings, st, run, surface=surface) for st in ("direction", "opening", "screen")}
    gtext = {st: g["text"] for st, g in guides.items()}
    measured = designparts.packs(settings)  # 설치된 부품 스타일 팩과 잰 모습 (없으면 손으로 짠 부품 세트)
    parts_rule = _parts_rule(settings)
    image_rule = _image_rule(settings, run=run)
    note("skill_guide", used={st: g["used"] for st, g in guides.items()},
         **({"missing": sorted({m for g in guides.values() for m in g["missing"]})} if any(g["missing"] for g in guides.values()) else {}))
    if spent("direction"):
        return fail(cap_error)

    # 1) 방향 — 첫 화면의 장면까지
    axes = " / ".join(f"{name} — {lo.split(' — ')[0]} 또는 {hi.split(' — ')[0]}" for name, lo, hi in AXES)
    res = _run_designer(settings, run, work, START_PROMPT.format(
        brief=brief, content=content, refs=ref_lines, bench=bench_block, n=EXPLORE, axes=axes, guide=gtext["direction"],
        field=_field_facts(root, list({r["shot"]: r for r in [*refs, *bench]}.values())) or "(잰 화면 없음)", skill_step=_skill_step(gtext["direction"])), PLAN_TOOLS)
    cost += res.get("cost_usd", 0)
    dirs = [d for d in (_last_json(res.get("text") or "", "directions") or []) if isinstance(d, dict)][:EXPLORE]
    if res.get("ok") is False or not dirs:
        return fail(res.get("error") or "디자이너가 방향을 정하지 못함")
    for d in dirs:
        d["position"] = _declared_position(d)
    near = [(i + 1, j + 1) for i in range(len(dirs)) for j in range(i + 1, len(dirs))
            if dirs[i]["position"] and dirs[j]["position"] and not _apart(dirs[i]["position"], dirs[j]["position"])]
    note("start", directions=[d.get("name") for d in dirs], positions=[" · ".join(d["position"].values()) for d in dirs],
         openings=[str(d.get("opening") or "") for d in dirs], took=_took([res]), **({"same_position": near} if near else {}))
    if spent("opening"):
        return fail(cap_error)

    # 2) 첫 화면 — 방향마다 디자이너 한 명이 구성과 브랜드를 함께
    def opening(i: int, d: dict):
        return lambda: _run_designer(settings, run, work, OPENING_PROMPT.format(
            brief=brief, **rule, file=f"open-{i + 1}.html", sysfile=f"open-{i + 1}-system.css", direction=json.dumps(d, ensure_ascii=False, indent=1),
            bench=bench_block, parts_arg=_parts_arg(measured), parts_rule=parts_rule, image_rule=_image_rule(settings, opening=True, run=run),
            guide=gtext["opening"], skill_step=_skill_step(gtext["opening"])), craft=True)
    outs = parallel([opening(i, d) for i, d in enumerate(dirs)])
    cost += sum(o.get("cost_usd", 0) for o in outs)
    files = [work / f"open-{i + 1}.html" for i, o in enumerate(outs) if o.get("ok") is not False and (work / f"open-{i + 1}.html").is_file()]
    note("opening", files=[f.name for f in files], took=_took(outs))
    if not files:
        return fail(next((o["error"] for o in outs if o.get("error")), None) or "디자이너가 첫 화면을 만들지 못함")
    if spent("opening_review"):
        return fail(cap_error)
    direction_of = {f"open-{i + 1}": d for i, d in enumerate(dirs)}
    position_of = {k: d.get("position") for k, d in direction_of.items()}

    # 3) 고르기 — 견줄 화면을 먼저 판정하고, 그 옆에서 첫 화면들의 순서를 정한다
    shots = _shoot(root, files, "open", settings)
    for it in shots:  # 디자이너가 정한 방향의 자리 — 리뷰어가 그 자리가 이 제품에 맞는지까지 본다
        p = position_of.get(it["label"])
        if p:
            it["note"] = " / ".join(x for x in (f"디자이너가 정한 이 방향의 자리: {_position_text(p)}", it.get("note")) if x)
    rv = designreview.run(settings, run, brief, shots, [] if bench else refs, kind="opening", bench=bench, **seen_by)
    cost += rv.get("cost_usd", 0)
    if not rv.get("ok"):
        return fail(rv.get("error") or "첫 화면 리뷰 실패")
    stems = [f.stem for f in files]
    graded = [{**x, "label": st} for x in rv["looks"] for st in [_stem_of(x["label"], stems)] if st]
    if not graded:
        return fail("리뷰가 어느 첫 화면을 평가했는지 알 수 없음: " + ", ".join(x["label"] for x in rv["looks"])[:200])  # cut: diagnostic label preview only
    ranked = _keep_directions(graded, position_of, KEEP)
    # the reviewer's reasons go into the record too — without them nobody can tell why a direction was dropped (the reviewer keeps no session)
    note("direct", order=[x["label"] for x in sorted(graded, key=lambda x: x.get("place") or len(graded) + 1)], keep=[x["label"] for x in ranked],
         why=_why(graded), bench=[(b["label"], b.get("usable")) for b in rv.get("bench") or []])
    # 이 리뷰가 견줄 화면도 판정했다 — 잣대로 쓸 수 없다고 한 것(마케팅 연출·잘린 캡처)은 빼고 뒤의 디자이너와 리뷰는 쓸 수 있는 것만 본다.
    # An omitted or ambiguous verdict does not approve a reference.
    verdict = {b["label"]: b for b in rv.get("bench") or []}
    kept = [(b, verdict.get(f"bench-{i + 1}") or {}) for i, b in enumerate(bench)]
    dropped = [(b["product"], v.get("reason") or "비교 적합성 미확인") for b, v in kept if v.get("usable") is not True]
    if dropped:
        note("bench_vetted", dropped=dropped)
        bench = [b for b, v in kept if v.get("usable") is True]
        bench_block = render_bench()

    # 4) 완성 — 고른 첫 화면의 파일을 그대로 이어받는다
    chosen = [{"stem": "look-" + "abcdefg"[i], "name": str(direction_of[x["label"]].get("name") or x["label"]), "from": x["label"], "overall": 0.0,
               "verdict": "", "fixes": [], "scores": {}, "position": position_of.get(x["label"])} for i, x in enumerate(ranked)]
    for c in chosen:
        for tail in (".html", "-system.css"):
            src = work / f"{c['from']}{tail}"
            if src.is_file():
                (work / f"{c['stem']}{tail}").write_text(src.read_text(encoding="utf-8", errors="replace").replace(f"{c['from']}-system.css", f"{c['stem']}-system.css"),
                                                       encoding="utf-8")
    begun = {c["stem"]: _look_sig(work, c["stem"]) for c in chosen}

    def complete(c: dict, x: dict):
        return lambda: _run_designer(settings, run, work, COMPLETE_PROMPT.format(
            brief=brief, **rule, stem=c["stem"], name=c["name"], story=direction_of[c["from"]].get("story") or "",
            position=_position_text(c["position"]) or "(없음)", verdict=x["verdict"], keep=" / ".join(x.get("keep") or []) or "첫 화면의 장면",
            fixes=" / ".join(dict.fromkeys(x["fixes"])) or "없음", bench=bench_block, parts_rule=parts_rule, image_rule=image_rule,
            guide=gtext["screen"], skill_line=_skill_line(gtext["screen"])), craft=True)
    if spent("screen"):
        return fail(cap_error)
    outs = parallel([complete(c, x) for c, x in zip(chosen, ranked)])
    cost += sum(o.get("cost_usd", 0) for o in outs)
    for c, o in zip(chosen, outs):  # the opening alone is not the finished screen: a designer who changed nothing did not complete it
        if o.get("ok") is not False and _look_sig(work, c["stem"]) == begun[c["stem"]]:
            o.update(ok=False, error=o.get("error") or "디자이너가 화면을 완성하지 않음")
    note("screen", openings=[c["from"] for c in chosen], took=_took(outs))

    visual_keys: dict[tuple[str, int], str] = {}

    def review(rnd: int, only: list[dict] | None = None) -> bool:
        """Review the looks of this round — only the ones that changed: re-reviewing an untouched look cost a review and let the judge's
        noise flip a pass into a fail."""
        nonlocal cost
        looks = [work / f"{c['stem']}.html" for c in (only if only is not None else chosen) if (work / f"{c['stem']}.html").is_file()]
        if not looks:
            return False
        shots = _shoot(root, looks, f"screen{rnd}", settings)
        # A "checks only" instruction says nothing about what the designer actually changed.
        # Capture all changes once, then batch only genuinely new evidence into the CLI request.
        current = {c["stem"]: c for c in chosen}
        pending = []
        for it in shots:
            stem = it["label"]
            c = current[stem]
            gap = _evidence_gap(it, root)
            if gap:
                # A failed capture cannot be repaired by asking the designer for another
                # style. On later rounds the caller restores the last verified files.
                note("capture_incomplete", round=rnd, look=stem, why=gap)
                if not rnd:
                    c.update(evidence_gap=gap, lint=it.get("lint") or [], round_now=0, verdict=gap)
                    keep_if_best(c, 0)
                continue
            key = _visual_key(root, it)
            if key:
                visual_keys[stem, rnd] = key
            if rnd and key and key == visual_keys.get((stem, c.get("round_now"))):
                previous = set(_blocking(c.get("lint")))
                lint = it.get("lint") or []
                c.update(lint=lint, variety=it.get("variety"), round_now=rnd,
                         fixes=_blocking(lint) + [f for f in c.get("fixes") or [] if f not in previous])
                keep_if_best(c, rnd)
                note("review_reused", round=rnd, look=stem, why="same_desktop_mobile_and_parts")
            else:
                pending.append(it)
        if not pending:
            return True
        shots = pending
        labels = {it["label"] for it in shots}
        looks = [f for f in looks if f.stem in labels]
        pos = {c["stem"]: c.get("position") for c in chosen}
        for it in shots:  # the direction the designer chose, and where the screen measured off it — facts for the reviewer to weigh, not a gate
            if pos.get(it["label"]):
                off = _off_position(pos[it["label"]], it.get("variety"))
                mine = f"디자이너가 정한 이 방향의 자리: {_position_text(pos[it['label']])}" + (f" ({'; '.join(off)})" if off else "")
                it["note"] = " / ".join(y for y in (mine, it.get("note")) if y)  # keep what the capture could not see
        # 견줄 화면이 있으면 그것이 잣대다 — 브랜드 분위기를 위해 찍은 참고 그림(사진·장소)은 화면의 완성도를 견줄 대상이 아니다.
        # 견줄 화면의 점수는 첫 리뷰에서 매긴 것을 끝까지 쓴다 (실험: 리뷰마다 다시 매기니 잣대가 6↔7 로 움직였다)
        # 다듬은 판은 앞 판의 고칠 점과 디자이너의 답(고치지 않은 것과 까닭)을 함께 넘겨 이어서 본다 — 처음 보는 리뷰어가 판마다 새 목록을 내지 않게
        # 앞 판의 그림도 함께 — 고친 판이 전체로 보아 나빠졌는지는 나란히 놓아야 보인다 (점수 둘을 빼서는 알 수 없었다)
        prior = {c["stem"]: {"fixes": c.get("review_fixes") or [], "declined": c.get("declined") or [], "keep": c.get("keep") or [],
                             "shot": before if (root / (before := f".beom/design/shots/screen{c.get('round_now') or 0}-{c['stem']}.png")).is_file() else None,
                             "sheet": _sheet_of(root, before)}
                 for c in chosen if rnd and any(f.stem == c["stem"] for f in looks)}
        rv = designreview.run(settings, run, brief, shots, [] if bench else refs, bench=bench, fixed=bench_scores or None,
                              noted=request_notes or None, prior=prior or None, **seen_by)
        review_cost = rv.get("cost_usd", 0)
        cost += review_cost
        sent = {f.stem for f in looks}

        def unscored(stems: set[str]) -> None:
            # A look changed this round but got no new score keeps the score of the version it had — so it gets that version back too.
            # Left as it was, the edited file shipped with the earlier version's verdict (the reviewer had left it out, or the review failed)
            for c in chosen:
                if c["stem"] in stems and c.get("round_now", rnd) != rnd:
                    back = []
                    for n in (f"{c['stem']}.html", f"{c['stem']}-system.css"):
                        original = hist / f"r{c['round_now']}-{n}"
                        if original.is_file():
                            shutil.copyfile(original, work / n)
                            back.append(n)
                        elif n.endswith(".css"):
                            (work / n).unlink(missing_ok=True)
                    note("review_missing", round=rnd, look=c["stem"], restored=c["round_now"] if back else None)
        if not rv.get("ok"):
            note("review", round=rnd, error=rv.get("error"))
            unscored(sent)
            return False
        # Ignore ambiguous labels instead of letting the last answer win.
        matches = [(_stem_of(x["label"], sorted(sent)), x) for x in rv["looks"]]
        by = {label: x for label, x in matches if label in sent and sum(k == label for k, _ in matches) == 1}
        # An incomplete reviewer response is not a low-quality design. Do not ask
        # the designer to change an unobserved attribute or discard a verified version.
        incomplete = {stem for stem, item in by.items() if not designreview.complete_scores(item)}
        for stem in sorted(incomplete):
            del by[stem]
            note("review_incomplete", round=rnd, look=stem)
            if not rnd:
                candidate = current[stem]
                reason = "항목별 검토 기록이 불완전해 화면 수정 보류"
                candidate.update(evidence_gap=reason, round_now=0, verdict=reason)
                keep_if_best(candidate, 0)
        unscored(sent - set(by) - (incomplete if not rnd else set()))
        lint = {it["label"]: it.get("lint") or [] for it in shots}
        variety = {it["label"]: it.get("variety") for it in shots}
        for c in chosen:
            if c["stem"] in by:
                c.update(overall=by[c["stem"]]["overall"], fixes=_blocking(lint.get(c["stem"])) + by[c["stem"]]["fixes"],
                         review_fixes=by[c["stem"]]["fixes"], declined=[],
                         verdict=by[c["stem"]]["verdict"], lint=lint.get(c["stem"], []), scores=by[c["stem"]]["scores"],
                         bar=by[c["stem"]].get("bar") or 0, variety=variety.get(c["stem"]),
                         keep=by[c["stem"]].get("keep") or [], worse=by[c["stem"]].get("worse") or "")
                c["round_now"] = rnd
        for c in chosen:
            if c["stem"] in by:
                keep_if_best(c, rnd)
        note("review", round=rnd, scores=[(c["stem"], c["overall"], designreview.weak(c), len(_blocking(c.get("lint")))) for c in chosen],
             why=_why([{**by[c["stem"]], "label": c["stem"]} for c in chosen if c["stem"] in by]),
             bar=rv.get("bar"), bench=[(b["label"], b.get("overall")) for b in rv.get("bench") or []],
             **({"worse": worse} if (worse := {c["stem"]: c["worse"] for c in chosen if c["stem"] in by and c.get("worse")}) else {}),
             cost=round(review_cost, 3))
        if rv.get("bench"):
            bench_scores[:] = rv["bench"]
        for n in rv.get("request_notes") or []:
            if n not in request_notes:
                request_notes.append(n)
        return True

    # 다듬기가 시안을 나쁘게 만들기도 한다 (실험: 지적 목록대로 두 번 고치는 동안 브랜드가 씻겨 흔한 업무 앱이 되었는데 점수는 그대로였다).
    # 리뷰마다 판을 보관하고, 고친 판이 앞 판보다 나쁘다고 리뷰어가 본 것은 버린다 — 결함이 풀렸는가가 먼저, 그다음이 나란히 본 판정이다
    hist = work / "history"
    bench_scores: list[dict] = []
    request_notes: list[str] = []  # 리뷰어가 요청 자체에 단 의견 — 시안을 고쳐서는 풀 수 없으니 끝에 사용자에게 전한다

    def rank(c: dict) -> tuple:
        return (designreview.decision(c)["ready"] and not _blocking(c.get("lint")), not designreview.blockers(c))

    def keep_if_best(c: dict, rnd: int) -> None:
        hist.mkdir(exist_ok=True)
        for name in (f"{c['stem']}.html", f"{c['stem']}-system.css"):
            if (work / name).is_file():
                shutil.copyfile(work / name, hist / f"r{rnd}-{name}")
        snap = {k: c.get(k) for k in REVIEW_FIELDS}
        best = c.get("best")
        if best is None or rank(c) > rank(best) or (rank(c) == rank(best) and not c.get("worse")):
            c["best"] = {**snap, "round": rnd}

    # Never send failed or unreviewed output to the chooser, even when an old file still exists.
    chosen[:] = [c for c, result in zip(chosen, outs) if result.get("ok") is not False and
                 (work / f"{c['stem']}.html").is_file()]
    if spent("screen_review"):
        return fail(cap_error)
    if not chosen or not review(0):
        reason = next((item["error"] for item in reversed(steps) if item.get("step") == "review" and item.get("error")), None)
        reason = reason or next((o["error"] for o in outs if o.get("error")), "시안 파일 또는 검토 결과 없음")
        return fail(f"시안 제작 또는 첫 화면 검토를 완료하지 못했습니다. {reason}")
    chosen[:] = [c for c in chosen if c.get("round_now") == 0 and c.get("best")]
    if not chosen:
        return fail("현재 시안과 일치하는 화면 검토 결과가 없습니다.")
    # 5) 다듬기 — 고칠 것이 있는 시안만 한 번
    def done(c: dict) -> bool:  # 기준을 넘고 계획에서 걸릴 툴킷 점검(AI 티·깨짐)도 깨끗하다
        return not c.get("evidence_gap") and designreview.decision(c)["ready"] and not _blocking(c.get("lint"))

    def restore(c):
        for name in (f"{c['stem']}.html", f"{c['stem']}-system.css"):
            src = hist / f"r{c['round_now']}-{name}"
            if src.is_file():
                shutil.copyfile(src, work / name)
            else:
                (work / name).unlink(missing_ok=True)

    def repair(rnd: int) -> None:
        """One repair of everything the review and the checks found, then one look at the result beside the version before it. Further
        rounds chased what real products have and this one lacks: each added a frame or a picture, and the third left the first
        screen smaller and more crowded than the one the direction had been chosen for."""
        nonlocal cost
        if budget is not None and cost >= budget:  # the run's cost cap is spent — deliver the version there is instead of refining more
            note("refine_budget", round=rnd, spent=round(cost, 2), left=round(budget, 2))
            return
        todo = [c for c in chosen if not c.get("evidence_gap") and (_blocking(c.get("lint")) or _edit_evidence(c))
                and (work / f"{c['stem']}.html").is_file()]
        if not todo:
            note("refine_settled", round=rnd, why="nothing_left")
            return
        g = designskills.guide(settings, "refine", run, surface=surface)
        note("skill_guide", used={"refine": g["used"]}, missing=g["missing"])

        def refine(c: dict):
            return lambda: _run_designer(settings, run, work, REFINE_PROMPT.format(
                brief=brief, **rule, stem=c["stem"], verdict=c["verdict"], keep=" / ".join(c.get("keep") or []) or "첫 화면의 장면",
                fixes=" / ".join(dict.fromkeys(_blocking(c.get("lint")) + (c.get("review_fixes") or []))),
                bench=bench_block, position=_position_text(c.get("position")) or "(없음)",
                measured=designreview.measured(c["variety"]) if c.get("variety") else "(없음)",
                guide=g["text"], skill_line=_skill_line(g["text"]), image_rule=image_rule),
                craft=True)
        sig0 = {c["stem"]: _look_sig(work, c["stem"]) for c in todo}
        outs = parallel([refine(c) for c in todo])
        cost += sum(o.get("cost_usd", 0) for o in outs)
        # a look the designer did not change (no edit, or the call failed) is not shot and reviewed again — the same files give the
        # same checks, and a second judge pass only adds noise and cost
        same = set()
        for c, result in zip(todo, outs):
            stem = c["stem"]
            sig = _look_sig(work, stem)
            if result.get("ok") is False or not (work / f"{stem}.html").is_file() or sig == sig0[stem]:
                if sig != sig0[stem]:
                    restore(c)
                same.add(stem)
                note("refine_skip", round=rnd, look=stem, why=result.get("error") or "unchanged")
        for c, o in zip(todo, outs):  # 디자이너가 고치지 않은 고칠 점과 까닭 — 다음 리뷰가 그 까닭을 보고 같은 지적을 되풀이할지 정한다
            got = _last_json(o.get("text") or "", "declined")
            c["declined"] = [{"fix": str(d.get("fix") or "")[:200], "why": str(d.get("why") or "")[:200]}  # cut: short decline reasons for next review
                             for d in (got if isinstance(got, list) else []) if isinstance(d, dict) and d.get("fix")][:6]  # cut: reviewer context, not a limit on fixes
        note("refine", round=rnd, looks=[c["stem"] for c in todo], took=_took(outs))
        changed = [c for c in todo if c["stem"] not in same]
        if changed and spent("refine_review"):
            for c in changed:
                restore(c)
            return
        if changed:
            review(rnd, changed)
        for c in changed:
            if c.get("round_now") != rnd:
                restore(c)
            elif not done(c):
                note("refine_unresolved", round=rnd, look=c["stem"])

    repair(1)
    # 가장 좋았던 판으로 되돌린다 — 마지막 판이 더 나빴으면
    for c in chosen:
        why = c.get("worse")
        if _back_to_best(c, work, hist):
            note("keep_best", look=c["stem"], round=c["round_now"], **({"why": why} if why else {}))

    # 계획의 시안 자리(.beom/looks)로 — 시스템 파일과 함께
    looks_dir = root / ".beom" / "looks"
    looks_dir.mkdir(parents=True, exist_ok=True)
    if (work / designparts.PARTS_DIR).is_dir():  # 시스템 파일이 불러오는 부품 파일(스타일 팩·스크립트·라이선스) — 시안이 같은 상대 경로로 읽는다
        shutil.copytree(work / designparts.PARTS_DIR, looks_dir / designparts.PARTS_DIR, dirs_exist_ok=True)
    images = {c["stem"]: _place_images(work, looks_dir, c["stem"]) for c in chosen}
    out = []
    def ready(c: dict) -> bool:
        return done(c)

    for c in sorted(chosen, key=lambda c: (ready(c), not designreview.blockers(c), -chosen.index(c)), reverse=True):  # 첫 것이 추천 — 점검까지 깨끗한 시안 먼저
        for name in (f"{c['stem']}.html", f"{c['stem']}-system.css"):
            if (work / name).is_file():
                shutil.copyfile(work / name, looks_dir / name)
        if (work / f"{c['stem']}.html").is_file():
            previous_css = looks_dir / f"{c['stem']}-system.css"
            if not (work / previous_css.name).is_file() and previous_css.is_file():
                hist.mkdir(exist_ok=True)
                previous_css.replace(hist / f"prior-{previous_css.name}")
            out.append({"file": f".beom/looks/{c['stem']}.html", "system": f".beom/looks/{c['stem']}-system.css"
                        if (looks_dir / f"{c['stem']}-system.css").is_file() else None,
                        "ready": ready(c), "blockers": list(dict.fromkeys(([c["evidence_gap"]] if c.get("evidence_gap") else []) + _blocking(c.get("lint")) + designreview.blockers(c))),
                         "name": c["name"], "overall": c["overall"], "bar": c.get("bar") or 0, "verdict": c["verdict"], "fixes": c["fixes"],
                        "scores": c.get("scores") or {},
                        **({"lint": c["lint"]} if c.get("lint") else {}),
                        **({"images": images[c["stem"]]} if images.get(c["stem"]) else {}),
                        **({"photo_credits": credits} if (credits := _credits(work, images.get(c["stem"]) or [])) else {}),
                        **({"samples": samples} if (samples := _samples(looks_dir / f"{c['stem']}.html")) else {}),
                        **({"parts": f".beom/looks/{designparts.PARTS_DIR}/"} if _imports_parts(looks_dir / f"{c['stem']}-system.css") else {})})
    scores_by = {f"bench-{i + 1}": x for i, x in enumerate(bench)}
    bench_out = [{**scores_by.get(s["label"], {}), "overall": s["overall"]} for s in bench_scores if s["label"] in scores_by] or bench
    return {"ok": bool(out), "looks": out, "bench": bench_out, "cost_usd": round(cost, 4), "steps": steps,
            **({"request_notes": request_notes} if request_notes else {}),
            **({"missing_facts": designcontent.questions(plan)} if designcontent.questions(plan) else {}),
            **({} if out else {"error": "만든 시안이 없다"})}
