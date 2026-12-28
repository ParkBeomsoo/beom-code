"""내용 기획 — 그리기 전에 이 화면에 무엇이 있어야 하는지, 어떤 글이 들어가는지, 그림마다 무엇을 보여 줘야 하는지를 정하는 역할.

스튜디오에는 이 자리가 없었다: 화면 디자이너가 그리면서 글과 그림까지 함께 정했고, 그러면 자리를 채우는 쪽으로 흘렀다. 도자기 공방 페이지는
그림 아홉 장이 모두 같은 그릇에 같은 빛이었는데, 정작 그 공방에 가려는 사람이 묻는 것(무엇을 만들어 가는지, 어디인지)은 그림에도 글에도
없었고, 있던 사실은 막대와 네모로 다시 그려져 있었다. 디자인 회사에서도 이 일은 디자이너가 아니라 기획자와 카피라이터가 먼저 한다.

결과(plan)는 구조·화면·다듬기 디자이너와 리뷰어가 같은 글(block)로 받는다. 요청에 없는 사실(missing)은 화면이 아니라 사용자에게 간다.
"""
from __future__ import annotations

import json

SURFACES = ("public", "work")
KINDS = ("photo", "illustration", "ui", "data")

PROMPT = """너는 제품 디자인 팀의 콘텐츠 기획자이자 카피라이터다. 디자이너가 그리기 전에 이 화면에 무엇이 있어야 하는지 정하고, 화면에 들어갈 글을
끝까지 쓰고, 그림마다 맡을 일을 정한다. 색·글꼴·배치는 정하지 않는다. 파일은 만들지 않는다.

<brief>
{brief}
</brief>
{guide}
1. 무엇을 만드는가 — surface: 처음 온 사람이 이해하고 믿고 행동하게 하는 공개 페이지면 "public", 하던 일을 하러 여는 앱·관리 도구·대시보드면 "work".
2. 이 화면을 여는 사람이 누구이고 무엇을 정하거나 끝내러 왔는지 정한 뒤, 그러려면 알아야 하는 것을 그 사람이 묻는 말로 묻는 차례대로 적는다.
   brief 의 문장 순서를 옮기지 않는다. 같은 일을 하는 실제 화면들이 무엇에 답하는지, 그런 곳을 쓰는 사람들이 실제로 무엇을 묻는지 WebSearch 로
   확인한다 (검색 두세 번이면 된다. 할 수 없으면 아는 대로 한다).
3. 물음마다 brief 의 사실로 답한다. 답이 없으면 정하지 못하거나 일을 끝내지 못하는 것이 must 다. 그 답을 가장 빨리 전하는 꼴(form)을 고른다 —
   글 한 줄, 표, 목록, 시간표, 조작, 실제 모습. 글 한 줄이면 되는 것을 도형이나 그림으로 키우지 않는다. 같은 답을 두 물음에 나눠 쓰지 않는다.
   그다음 답을 묶는다: 함께 읽고 정하는 답은 같은 group 번호를 준다 (수업과 값과 시간처럼 견주어 정하는 것, 처음 온 사람의 짧은 걱정들, 찾아오는
   데 필요한 것들). 묶음마다 이끄는 답(lead) 하나만 제목을 갖고, 나머지는 제목 없이 그 아래 한 줄이나 항목으로 붙는다. 모든 답에 큰 제목을 달면
   무엇도 중요해 보이지 않고, 짧은 답 하나로 구획 하나를 채우면 화면이 빈말처럼 길어진다.
4. must 인데 brief 에 없는 사실은 지어내지 않고 missing 에 사용자에게 물을 말로 적는다. 그 가운데 그것 없이는 행동할 수 없는 것만 slot 을 true 로
   한다 — 화면에 채워 넣을 빈자리로 남긴다 (많아야 둘). 있으면 좋은 정도는 적지 않는다.
5. 글(copy)은 화면에 그대로 들어갈 말이다. 이 일을 하는 사람이 앞에 온 손님이나 동료에게 말하듯 쓴다. 제목은 그 자리의 답을 말한다 — 제목만 읽어도
   이야기가 이어져야 하고, 물음·구호·짝 맞춘 말장난으로 쓰지 않는다. 다른 곳의 이름을 넣어도 말이 되는 제목이면 이곳에만 있는 사실로 다시 쓴다.
   brief 에 없는 약속·분위기 설명을 덧붙이지 않고, 단추가 무엇을 하는지 풀어 쓰는 글이나 바로 앞의 글을 다시 말하는 글도 쓰지 않는다. 제목에 든 수를
   그 아래에서 되풀이하지 않는다. 일하는 화면이면 제목·칸 이름·상태·단추의 말이 copy 다. 다 쓴 뒤 글끼리 맞춰 본다: 제목이 말한
   수·범위가 그 아래 놓일 것과 같은지, 같은 사실을 두 곳에서 다르게 부르지 않는지.
6. 그림은 맡길 일이 있을 때만 둔다. 그림마다 proves(보는 사람이 이 그림에서 알게 되는 것 — 글로는 모자라는 것)와 shows(무엇이 어떤 상태로 어디에
   있고 얼마나 가까이서 보는가 — 촬영을 맡기듯이)를 적는다. proves 가 "분위기"이거나 다른 그림과 같으면 그 그림은 없앤다. 대상·거리·보는 각도는
   그림마다 다르게 하고, 한 벌로 보이게 하는 것은 빛과 색을 다루는 법(treatment) 하나다.
   kind — photo: 실제로 있는 것(곳·물건·음식·재료·손으로 하는 일)은 사진이 가장 믿을 만하다. illustration: 파는 것이 그림이거나, 사진으로 찍을 수
   없거나, 브랜드가 그림으로 말해 온 경우. ui: 제품 화면 (HTML 로 만든다). data: 견주어야 뜻이 생기는 수의 그림.
   일하는 화면에는 장식 그림을 두지 않는다. 그 대신 같은 일을 하는 실제 제품이 이 판단을 할 때 늘 함께 보여 주는 자료를 찾는다 — 시간에 따른 흐름,
   견주는 대상, 놓인 곳, 물건의 사진. 그것을 보면 판단이 빨라지거나 달라지는 것은 data 나 photo 로 넣고, brief 의 수와 어긋나지 않는 견본 자료로
   무엇을 어떤 축에 보일지 shows 에 적는다 (사용자가 실제 자료로 바꿀 것이라 missing 에 한 줄로 남긴다 — 화면에는 견본이라고 적지 않는다). 글과 표만으로 줄인 화면은 실제 제품
   옆에서 덜 만든 것으로 보이고, 판단에 쓰이지 않는 그림은 자리만 차지한다.
마지막에 JSON 하나로만:
{{"surface": "public 또는 work", "visitor": "누가 어떤 상황에서", "goal": "정하거나 끝낼 일",
"answers": [{{"asks": "묻는 말", "must": true, "group": 1, "lead": true, "form": "전하는 꼴", "copy": "화면에 들어갈 글 — 이끄는 답이면 제목 / 본문 / 단추, 아니면 줄이나 항목"}}],
"missing": [{{"what": "사용자에게 물을 것", "why": "없으면 무엇을 못 하는가", "slot": false}}],
"treatment": "그림 한 벌의 빛과 색을 다루는 법 (그림이 없으면 빈 글)",
"pictures": [{{"proves": "이 그림에서 알게 되는 것", "shows": "찍을 장면", "kind": "photo"}}]}}
"""


def _line(v) -> str:
    return " ".join(str(v or "").split())


def parse(objects: list) -> dict | None:
    """The plan in a planner's answer — the first object with answers, its fields made plain. None when there is none."""
    j = next((o for o in objects if isinstance(o, dict) and isinstance(o.get("answers"), list)), None)
    if j is None:
        return None
    rows = lambda key, need: [x for x in (j.get(key) or []) if isinstance(x, dict) and _line(x.get(need))]  # noqa: E731
    answers = [{"asks": _line(x["asks"]), "must": x.get("must") is not False, "form": _line(x.get("form")), "copy": _line(x.get("copy")),
                "group": _line(x.get("group")), "lead": x.get("lead") is not False}
               for x in rows("answers", "asks")]
    if not answers:
        return None
    return {"surface": j.get("surface") if j.get("surface") in SURFACES else None,
            "visitor": _line(j.get("visitor")), "goal": _line(j.get("goal")), "answers": answers,
            "missing": [{"what": _line(x["what"]), "why": _line(x.get("why")), "slot": x.get("slot") is True} for x in rows("missing", "what")],
            "treatment": _line(j.get("treatment")),
            "pictures": [{"proves": _line(x.get("proves")), "shows": _line(x["shows"]), "kind": x.get("kind") if x.get("kind") in KINDS else "photo"}
                         for x in rows("pictures", "shows")]}


def block(plan: dict | None) -> str:
    """The plan as every later role reads it. '' without one — the roles then work from the brief alone, as before."""
    if not plan:
        return ""
    out = ["<content>", "내용 기획자가 그리기 전에 정한 것 — 화면에 있어야 할 답과 글, 그림마다 맡은 일이다.",
           f"보는 사람: {plan['visitor']} / 하러 온 일: {plan['goal']}", "답할 것 (묻는 차례, 함께 읽는 것끼리 묶음):"]
    # an older or careless plan without groups: every answer stands alone
    groups: dict[str, list[dict]] = {}
    for i, a in enumerate(plan["answers"]):
        groups.setdefault(a.get("group") or f"-{i}", []).append(a)
    for n, g in enumerate(groups.values(), 1):
        out.append(f"묶음 {n}")
        out += [f"- {'[must] ' if a['must'] else ''}{'이끄는 답' if a.get('lead', True) else '딸린 답'} · {a['asks']} — {a['form']} — 글: {a['copy']}" for a in g]
    if plan["pictures"]:
        out.append(f"그림 (한 벌로 묶는 법: {plan['treatment']}):")
        out += [f"- [{p['kind']}] 알게 되는 것: {p['proves']} — 장면: {p['shows']}" for p in plan["pictures"]]
    if plan["missing"]:
        out.append("missing — 요청에 없어 지어내지 않는 사실 (사용자에게 따로 묻는다):")
        out += [f"- {m['what']}" + (" — 화면에 채워 넣을 빈자리로 둔다" if m["slot"] else " — 화면에 두지 않는다") for m in plan["missing"]]
    return "\n".join([*out, "</content>"]) + "\n"


# What a designer does with the plan. The words are the planner's; how they stand on the screen is the designer's
USE = ("<content>의 글을 쓴다 — 자리에 맞게 줄이거나 나눌 수 있지만 뜻을 바꾸거나 사실·구호를 더하지 않는다. must 인 답은 모두 화면에 있고, "
       "그것을 묻는 사람이 찾는 자리에 있다. 묶음 하나가 한 구획이다: 이끄는 답만 제목으로 서고 딸린 답은 그보다 뚜렷이 작은 줄이나 항목으로 곁에 "
       "붙는다. 묶음끼리도 무게가 같지 않다 — 정하는 데 가장 큰 묶음이 가장 넓고 크며, 확인만 하면 되는 묶음은 낮고 촘촘하다. "
       "그림은 거기 적힌 일을 하는 것만 만든다 — 더 있어야 보기 좋겠다는 까닭으로 늘리지 않고, 한 장으로 되는 일을 두 장으로 나누지 않는다. "
       "빈자리로 두라고 한 사실은 그 자리에서 무엇을 채울지 알 수 있는 짧은 말로 두고 <span data-fill=\"무엇\"> 으로 감싼다.")


def questions(plan: dict | None) -> list[str]:
    """What the person must be asked — facts the screen needs and the request does not have."""
    return [m["what"] + (f" ({m['why']})" if m["why"] else "") for m in (plan or {}).get("missing") or []]


def dumps(plan: dict) -> str:
    return json.dumps(plan, ensure_ascii=False, indent=1)
