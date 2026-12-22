"""「소개글 가위질」 교정 엔진 (Python) — index.html 첫 HTML에 기본 예시 결과를 미리 심고,
업종별 페이지(c/{key}/)·질문 페이지(q/{slug}/)를 만들 때 씁니다.

src/part3c_app.js 의 analyze() 와 같은 규칙입니다:
  1) 사전: 보호(업종명) · 초록(keep: 업종 활성 질문에 실제로 나오는 구체 단어) ·
     빨간펜(cut: 스크립트가 고른 상투어) + 이 업종 상위 10곳 브랜드명
  2) 가장 긴 일치 우선(같은 위치면 긴 것), 겹치면 앞의 것.
  3) 빨간펜 판정:  이 업종 활성 질문에 0개 → 자름(0)
                   이 업종 활성 질문의 35% 이상 → 자름(포화)
                   그 사이(1~34%) → AI가 실제로 묻는 말이므로 자르지 않음(그대로 둠)
"""
from __future__ import annotations

import html
import re

TAIL_RE = r"(?:의|은|는|이|가|을|를|과|와|도|만|로|으로|에|에서|까지|부터|처럼|보다|마다|이나|나|이란|란|이랑|랑)?"

NUM_CIRCLE = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def _compile(pat: str):
    return re.compile(pat)


def _strip_paren(name: str) -> str:
    return re.sub(r"\s*[\(（].*?[\)）]\s*", "", name or "").strip()


def leaders_for_cut(cat_data: dict) -> list[dict]:
    """이 업종 상위 10곳 중 소개글에 나오면 빨간 줄로 그을 브랜드명(3글자 이상)."""
    out = []
    for l in cat_data.get("leaders", []):
        nm = _strip_paren(l.get("name", ""))
        if len(nm) >= 3 and nm != cat_data.get("name_ko"):
            out.append({"name": nm, "rank": l.get("rank"), "score": l.get("score")})
    return out


def find_spans(text: str, cat_key: str, sd: dict) -> list[dict]:
    """ 텍스트를 보호/초록/빨간펜/그대로 조각으로 나눈 목록을 돌려준다."""
    cat = sd["cats"].get(cat_key) or {}
    n_cat_q = max(1, int(cat.get("questions", 0)))
    sat = float(sd["meta"].get("saturated_pct", 35.0))

    cands = []  # dict(start, end, kind, prio, term)

    # 보호(업종명) — 초록/빨간펜보다 우선하되, 초록 keep 단어는 보호보다 '길이 우선'으로 결정
    for p in cat.get("protected", []):
        if not p:
            continue
        for m in re.finditer(re.escape(p), text):
            cands.append({"start": m.start(), "end": m.end(), "kind": "protected", "prio": 1,
                          "label": p, "surface": m.group(0)})

    # 초록 형광펜(보존): 업종 활성 질문에 실제로 나오는 구체 단어
    for k in cat.get("keep", []):
        rx = _compile(k["pat"])
        for m in rx.finditer(text):
            cands.append({"start": m.start(), "end": m.end(), "kind": "keep", "prio": 0,
                          "label": k["t"], "surface": m.group(0), "term": k})

    # 빨간펜: 상투어 사전 + 이 업종 상위 10곳 브랜드명
    for t in sd.get("cut_terms", []):
        rx = _compile("(?:" + t["pat"] + ")" + TAIL_RE)
        for m in rx.finditer(text):
            cands.append({"start": m.start(), "end": m.end(), "kind": "cut", "prio": 2,
                          "label": t["label"], "surface": m.group(0), "term": t, "brand": None})
    for b in leaders_for_cut(cat):
        for m in re.finditer(re.escape(b["name"]), text):
            cands.append({"start": m.start(), "end": m.end(), "kind": "cut", "prio": 2,
                          "label": b["name"], "surface": m.group(0), "term": None, "brand": b})

    # 겹치면: 시작이 앞선 것 → 같은 시작이면 긴 것 → 초록(0) > 보호(1) > 빨간펜(2)
    cands.sort(key=lambda c: (c["start"], -(c["end"] - c["start"]), c["prio"]))
    chosen = []
    last_end = 0
    for c in cands:
        if c["start"] >= last_end:
            chosen.append(c)
            last_end = c["end"]

    # 빨간펜 판정(실측 규칙)
    pieces = []
    cursor = 0
    cut_no = 0
    for c in chosen:
        if c["start"] > cursor:
            pieces.append({"kind": "plain", "text": text[cursor:c["start"]]})
        if c["kind"] == "cut":
            if c.get("brand"):
                cut_no += 1
                pieces.append({"kind": "cut", "text": c["surface"], "no": cut_no, "brand": c["brand"],
                               "label": c["label"], "reason": brand_reason(c["brand"], cat, sd)})
            else:
                t = c["term"]
                k_cat = int(t["by_cat"].get(cat_key, 0) or 0)
                k_nf = int((t.get("by_cat_nf") or {}).get(cat_key, 0) or 0)
                pct_cat = k_cat * 100.0 / n_cat_q
                if k_nf == 0 or pct_cat >= sat:
                    cut_no += 1
                    pieces.append({"kind": "cut", "text": c["surface"], "no": cut_no, "term": t,
                                   "label": t["label"],
                                   "reason": cut_reason(t, cat_key, cat, sd, k_cat, pct_cat)})
                else:
                    pieces.append({"kind": "plain", "text": c["surface"]})
        elif c["kind"] == "keep":
            pieces.append({"kind": "keep", "text": c["surface"], "label": c["label"], "term": c["term"]})
        else:
            pieces.append({"kind": "plain", "text": c["surface"]})
        cursor = c["end"]
    if cursor < len(text):
        pieces.append({"kind": "plain", "text": text[cursor:]})

    # 빈 plain 조각 합치기
    merged = []
    for p in pieces:
        if p["kind"] == "plain" and not p["text"]:
            continue
        if merged and p["kind"] == "plain" and merged[-1]["kind"] == "plain":
            merged[-1]["text"] += p["text"]
        else:
            merged.append(p)
    return merged


def _clip(txt: str, n: int = 24) -> str:
    txt = (txt or "").strip()
    return txt if len(txt) <= n else txt[: n - 1].rstrip() + "…"


def _link_q(txt: str) -> str:
    """같은 줄에 붙는 명확한 앵커 텍스트 — 'GenRank.com 원문: <질문> ↗'."""
    return f"GenRank.com 원문: {_clip(txt)} ↗"


def cut_reason(t: dict, cat_key: str, cat: dict, sd: dict, k_cat: int, pct_cat: float) -> dict:
    """빨간펜 이유 한 줄 + 근거 링크. 수치는 data/scissors_data.json 의 실측값 그대로."""
    short = cat.get("short", "")
    n_cat = cat.get("questions", 0)
    cat_url = cat.get("url") or f"https://www.genrank.com/ko-kr/c/{cat_key}"
    k_nf = int((t.get("by_cat_nf") or {}).get(cat_key, 0) or 0)
    sat = float(sd["meta"].get("saturated_pct", 35.0))
    cat_ex = next((e for e in t.get("examples", []) if e.get("c") == cat_key), None)
    ex = cat_ex or (t["examples"][0] if t.get("examples") else None)

    # (1) 포화 단어: 이 업종 질문의 35% 이상이 반복
    if k_cat > 0 and pct_cat >= sat:
        if ex:
            return {
                "kind": "saturated",
                "detail": f"이 업종 질문 {n_cat}개 중 {k_cat}개({pct_cat:.1f}%)가 이 말을 씀 — 모두가 쓰는 포화 단어",
                "link": ex["u"],
                "link_label": _link_q(ex["t"]),
                "tip": ex["t"],
            }
        return {
            "kind": "saturated",
            "detail": f"이 업종 질문 {n_cat}개 중 {k_cat}개({pct_cat:.1f}%)가 이 말을 씀 — 모두가 쓰는 포화 단어",
            "link": cat_url, "link_label": f"GenRank.com 원문: {short} 질문 {n_cat}개 ↗", "tip": "",
        }

    # (2) 이 업종 질문에는 한 번도 없음
    if k_cat == 0:
        if t["q_all"] == 0:
            return {
                "kind": "zero",
                "detail": "GenRank 활성 질문 128개 중 0개(0.0%) — AI가 묻지 않는 말",
                "link": cat_url,
                "link_label": f"GenRank.com 원문: {short} 질문 {n_cat}개 ↗",
                "tip": "128개 질문에 한 번도 안 나온 말 — AI는 이 말을 묻지 않습니다.",
            }
        ex0 = t["examples"][0] if t.get("examples") else None
        if ex0:
            return {
                "kind": "zero",
                "detail": f"이 업종 질문 {n_cat}개 중 0개 · 전체 128개 중 {t['q_all']}개({t['pct']}%) — '{ex0['t']}' 같은 다른 업종 질문에만",
                "link": ex0["u"], "link_label": _link_q(ex0["t"]), "tip": ex0["t"],
            }
        return {"kind": "zero", "detail": f"이 업종 질문 {n_cat}개 중 0개 · 전체 128개 중 {t['q_all']}개({t['pct']}%)",
                "link": cat_url, "link_label": f"GenRank.com 원문: {short} 질문 {n_cat}개 ↗", "tip": ""}

    # (3) 이 업종 질문에 나오긴 하지만, 프랜차이즈·브랜드 질문에만 (by_cat_nf == 0)
    if k_nf == 0 and cat_ex:
        return {
            "kind": "franchise",
            "detail": f"이 업종 질문 {n_cat}개 중 0개 — 프랜차이즈·브랜드 질문('{cat_ex['t']}')에만 나오는 말",
            "link": cat_ex["u"], "link_label": _link_q(cat_ex["t"]), "tip": cat_ex["t"],
        }
    return {"kind": "zero", "detail": f"이 업종 질문 {n_cat}개 중 0개", "link": cat_url,
            "link_label": f"GenRank.com 원문: {short} 질문 {n_cat}개 ↗", "tip": ""}


def brand_reason(b: dict, cat: dict, sd: dict) -> dict:
    short = cat.get("short", "")
    cat_url = cat.get("url") or f"https://www.genrank.com/ko-kr/c/{cat.get('key')}"
    sc = b.get("score")
    sc_txt = f" ({float(sc):.1f}점)" if isinstance(sc, (int, float)) else ""
    return {
        "kind": "brand",
        "detail": f"GenRank {short} 상위 10곳 {b['rank']}위 브랜드명 '{b['name']}'{sc_txt} — 이미 그 브랜드가 차지한 말",
        "link": cat_url,
        "link_label": f"GenRank.com 원문: {short} 상위 10곳 ↗",
        "tip": "",
    }


_PUNCT_ONLY = re.compile(r"^[\s,，、.!?~·\-—:;'\"]+$")


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+([,.!?·])", r"\1", s)
    s = re.sub(r"[,，]\s*(?=[.!?]|$)", "", s)
    s = re.sub(r"([.!?])\s*[,，]+", r"\1", s)
    s = re.sub(r"([,.!?·])\1+", r"\1", s)
    s = re.sub(r"([.!?·])(?:\s*[,.!?·])+", r"\1", s)
    s = re.sub(r"[,，·]+(?=[.!?])", "", s)
    s = re.sub(r"^[\s,，·]+", "", s)
    s = s.strip()
    if _PUNCT_ONLY.match(s):
        return ""
    return s


def summarize(pieces: list[dict], text: str) -> dict:
    total = len(re.sub(r"\s+", "", text)) or 1
    cut_chars = sum(len(p["text"]) for p in pieces if p["kind"] == "cut")
    cut_n = sum(1 for p in pieces if p["kind"] == "cut")
    cut_pct = round(cut_chars * 100.0 / total)

    # 남은 알맹이 줄: 빨간펜을 걷어낸 뒤 줄 단위로
    lines = [[]]
    for p in pieces:
        if p["kind"] == "cut":
            continue
        seg = p.get("text")
        if seg is None:
            continue
        if "\n" in seg:
            first, *rest = seg.split("\n")
            lines[-1].append(first)
            for r in rest:
                lines.append([r])
        else:
            lines[-1].append(seg)
    surv_lines = []
    for chunk in lines:
        s = _clean("".join(chunk))
        if s:
            surv_lines.append(s)

    # 알맹이 핵심: 초록(keep) 표시된 말을 순서대로, 중복 제거
    core = []
    for p in pieces:
        if p["kind"] == "keep":
            t = p["text"].strip()
            if t and t not in core:
                core.append(t)

    return {
        "total_chars": total,
        "cut_chars": cut_chars,
        "cut_count": cut_n,
        "cut_pct": cut_pct,
        "survive_lines": surv_lines,
        "survive_count": len(surv_lines),
        "core": "·".join(core),
    }


def manuscript_html(pieces: list[dict]) -> str:
    """빨간펜 원고: 취소선 + 번호, 초록 형광펜."""
    out = []
    for p in pieces:
        if p["kind"] == "cut":
            r = p["reason"]
            tip = f"{p['no']}. {p['label']} — {r['detail']}"
            out.append(
                f'<del class="sc-cut" title="{esc(tip)}" aria-label="{esc(tip)}" data-no="{p["no"]}" style="--i:{p["no"]}">'
                f'{esc(p["text"])}<span class="sc-cutno" aria-hidden="true">{p["no"]}</span></del>'
            )
        elif p["kind"] == "keep":
            k = p["term"]
            tip = f"GenRank 질문에 실제로 나오는 말 — '{k['q'][0]['t']}'" if k and k.get("q") else "GenRank 질문에 실제로 나오는 말"
            out.append(f'<mark class="sc-keep" title="{esc(tip)}">{esc(p["text"])}</mark>')
        else:
            out.append(esc(p["text"]))
    return "".join(out)


def analyze(text: str, cat_key: str, sd: dict) -> dict:
    pieces = find_spans(text, cat_key, sd)
    summ = summarize(pieces, text)
    cuts = [p for p in pieces if p["kind"] == "cut"]
    keeps = [p for p in pieces if p["kind"] == "keep"]
    return {"pieces": pieces, "summary": summ, "cuts": cuts, "keeps": keeps}


def promise_line(dong: str, core: str, condition: str) -> str:
    dong = (dong or "").strip()
    core = (core or "").strip()
    cond = (condition or "").strip()
    head = " · ".join([x for x in (dong, core) if x])
    return f"{head} — {cond}" if cond else head
