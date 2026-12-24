"""「소개글 가위질」 v10 — 보존 · 삭제 보류 · 보완 3단 처방 엔진 (Python).

src/part3c_app.js 의 V9.analyze() 와 같은 규칙입니다. 첫 HTML에 기본 예시 결과를
미리 심고, 30개 실제 업종 문장 자동 검증(scripts/test_v9_engine.py)과
수정 전/후 비교 카드(scripts/build_index.py)에 씁니다.

원칙
  1) 자동 삭제는 근거 없는 최상급·과장 수식어만, 조사·어미째 한 덩어리로.
     · 문장이 깨질 위험(문장 끝·조사 결합·단어 일부·부정문·보존 사실과 겹침)이 있으면
       삭제하지 않고 원문 그대로 두고 "근거 확인 권장"으로만 표시합니다.
  2) 숫자·업력·경력·가격·시간·주차·인원·자격·예약제·무료·1:1 맞춤·소수정예와
     부정·조건문은 절대 삭제하지 않습니다.
  3) 입력에 없는 말은 절대 만들지 않습니다. 빈칸(보완)은 사장님이 직접 적은 값만
     "라벨: 값" 줄로 합칩니다.
"""
from __future__ import annotations

import html
import re

# ---------------------------------------------------------------------------
# 1) 자동 삭제 — 근거 없는 과장·최상급 수식어만 (조사·어미까지 한 덩어리)
# ---------------------------------------------------------------------------
# v10: 관형 수식어(최고의 N·프리미엄 N·정성을 다하는 N)를 통째로 지우면
# "케어로 마음을 담았습니다"처럼 문장이 깨진다는 지적을 반영해, 자동 삭제는
# 문장에서 독립적으로 빠져도 안전한 부사(무조건 등)만 한다.
# 관형 수식어는 아래 RISKY_FLAG_TERMS로 옮겨 원문을 그대로 두고 "직접 다듬기 권장"으로 표시한다.
AUTO_CUT = [
    {"id": "mujogeon", "label": "무조건", "pat": r"무조건"},
]

# 복수·과거형 어미로 남는 경우(문장 끝)는 자동 삭제 금지 → 아래 FLAG 에서 "근거 확인 권장".
# 삭제 사유 (모두 같은 원칙 문구)
CUT_REASON = "근거 없는 최상급·과장 수식어 — 빼도 정보 손실이 없습니다"
REWRITE_NOTE = "직접 다듬기 권장 — 빼면 문장이 어색해질 수 있어 원문을 그대로 뒀어요"
RISKY_FLAG_TERMS = [
    ("최고의", r"최고의"),
    ("최상의", r"최상의"),
    ("최고급", r"최고급"),
    ("프리미엄", r"프리미엄(?:급)?"),
    ("완벽한", r"완벽(?:한|하게)"),
    ("압도적", r"압도적(?:인|으로)?"),
    ("최선의", r"최선의"),
    ("최선을 다하는", r"최선을\s?다하는"),
    ("정성을 다하는", r"정성을\s?다하는"),
    ("최고로", r"최고로"),
]

# ---------------------------------------------------------------------------
# 2) "근거 확인 권장" — 문맥에 따라 사실일 수 있어 원문을 그대로 두고 배지만
# ---------------------------------------------------------------------------
FLAG_TERMS = [
    ("최고", r"최고(?:급|로)?"),
    ("최상급", r"최상급"),
    ("최강", r"최강"),
    ("최대", r"최대"),
    ("최신", r"최신(?:식|의|시설)?"),
    ("유명", r"유명(?:한|세|해진)?"),
    ("인기", r"인기(?:\s?(?:있는|많은|폭발|1위))?"),
    ("전문", r"전문(?:가|적인|성|샵|의|으로)?"),
    ("전통", r"전통(?:의|있는)?"),
    ("1위·1등", r"1위|1등|넘버\s?1|넘버원|No\.?\s?1"),
    ("베스트", r"베스트(?:\s?셀러|10)?|BEST(?:\s?10)?"),
    ("핫플", r"핫플(?:레이스)?"),
    ("맛집", r"맛집"),
    ("가성비", r"가성비"),
    ("친절", r"친절(?:한|하게|하고|히|합니다|해요)?"),
    ("깨끗", r"깨끗(?:한|하게)|청결(?:한|하게)?"),
    ("정성", r"정성(?:을\s?다해|을\s?다합니다|껏|스러운|가득한|어린)?"),
    ("신뢰", r"신뢰(?:받는|가|도|로운|하는)?|믿음직한|믿을\s?만한"),
    ("보장", r"보장(?:합니다|해요|된|드립니다)?"),
    ("환영", r"환영(?:합니다|해요|드립니다)?"),
    ("체계적", r"체계적(?:인|으로)?"),
    ("커리큘럼", r"커리큘럼(?:으로|을|의|이|은|는)?"),
    ("강사진", r"강사진|강사(?:님|들)?"),
    ("책임", r"책임(?:집니다|지는|져요|지겠습니다|감)?"),
    ("탄탄", r"탄탄(?:한|하게|히)?"),
    ("추천", r"추천(?:해|드립니다|드려요|합니다|도)?|강추"),
    ("다양한", r"다양한|다채로운"),
    ("새로운", r"새로운|신선한"),
    ("쾌적", r"쾌적(?:한|하게)?"),
    ("편리", r"편리(?:한|하게)?"),
    ("신속", r"신속(?:한|하게)?|빠른\s?(?:응대|처리|답변)"),
    ("안전", r"안전(?:한|하게)?"),
    ("품질", r"품질(?:의|이|을)?"),
    ("고급", r"고급(?:스러운|진|스럽게)?|명품|정품"),
    ("트렌디", r"트렌디(?:한)?|세련(?:된|스러운|스럽게)?"),
    ("아늑", r"아늑(?:한|하게)?|감성(?:적인|적)?"),
    ("예쁜", r"예쁜|예쁘게|이쁜|이쁘게"),
    ("합리적", r"합리적(?:인|으로)?"),
    ("꼼꼼", r"꼼꼼(?:한|하게|히)?"),
    ("약속", r"약속(?:드립니다|합니다)?"),
    ("차별화", r"차별화(?:된|하는)?"),
    ("비법", r"비법|특제\s?소스"),
    ("최선", r"최선(?:을\s?다(?:하겠습니다|합니다|해요|해)|이)?"),
    ("완벽", r"완벽(?:합니다|해요|히|해)?"),
    ("압도", r"압도(?:적|합니다)?"),
]

FLAG_NOTE = "근거 확인 권장 — 숫자·기간·자격 같은 구체적 사실로 바꾸면 더 좋아요"

# ---------------------------------------------------------------------------
# 3) 절대 보존 — 사실·숫자·자격·운영 제도 (삭제 금지)
# ---------------------------------------------------------------------------
PRESERVE_PATTERNS = [
    ("업력·경력", r"\d+\s?년\s?(?:전통|경력|노하우|업력|운영|째)|\d+\s?대째"),
    ("가격", r"\d[\d,]*(?:\.\d+)?\s?(?:만\s?원|천\s?원|원)(?:\s?부터)?"),
    ("시간", r"(?:오전|오후|아침|저녁|새벽|밤)?\s?\d{1,2}\s?(?:시|:\d{2})(?:\s?\d{1,2}\s?분)?"
             r"(?:\s*(?:부터|~|-|–|에서)\s*(?:오전|오후)?\s?\d{1,2}\s?(?:시|:\d{2})(?:\s?\d{1,2}\s?분)?\s*까지?)?"),
    ("인원·수량", r"(?:전문의|원장|강사|직원|의사|간호사|선생님|코치|미용사|디자이너|기사|셰프|작가)?\s?\d+\s?(?:명|대|개|층|평|회|종|가지|마리)"),
    ("맞춤·운영", r"1\s?:\s?1\s?(?:맞춤|지도|수업|상담|관리|제작)|맞춤\s?(?:지도|수업|상담|관리|제작)|"
                  r"소수\s?정예|예약제|무료\s?상담|상담(?:은|이|도)?\s?무료|무료|연중\s?무휴|휴무|"
                  r"포장\s?가능|배달(?:\s?가능)?|단체\s?(?:가능|환영)|주차\s?(?:가능|불가|\d+\s?대(?:\s?가능)?)|"
                  r"와이파이|Wi-?Fi|반려동물\s?동반|금연|예약\s?(?:필수|가능|제)"),
    ("전문 분야", r"[가-힣]{2,}\s?(?:전문점|전문\s?학원|전문\s?업체|전문\s?병원|전문\s?클리닉|전문\s?샵)|전문의\s?\d*\s?명?"),
]

NEG_CLAUSE_RE = re.compile(r"없|않|못|불가|힘들|어렵|부족|미흡|아니|아닌")
CONCESSION_RE = re.compile(r"지만|으나|는데|며,|고,|;")
CLAUSE_SPLIT_RE = re.compile(r"([.!?\n])")

# ---------------------------------------------------------------------------
# 4) 빠진 알맹이 6대 슬롯 (동네/위치 · 영업시간/휴무 · 대표 가격 · 대표 메뉴·프로그램 · 예약 방법 · 주차)
# ---------------------------------------------------------------------------
SLOT_ORDER = ["place", "hours", "price", "menu", "reservation", "parking"]
SLOTS = {
    "place": {"label": "동네/위치", "append": "위치", "hint": "예: 전주 경원동",
              "why": "AI가 지역을 되물을 때 채워 줄 첫 정보"},
    "hours": {"label": "영업시간·휴무", "append": "영업시간", "hint": "예: 오전 7시~오후 8시, 일요일 휴무",
              "why": "AI 답변 768편 중 ‘영업시간·휴무’ 언급은 65편(8.5%) — 연휴 전화가 먼저 묻는 정보"},
    "price": {"label": "대표 가격", "append": "가격", "hint": "예: 콩나물국밥 8,000원",
              "why": "AI 답변 43.4%에 ‘가격·비용’이 나옵니다"},
    "menu": {"label": "대표 메뉴·프로그램", "append": "대표", "hint": "예: 콩나물국밥, 입시미술 수업",
             "why": "손님이 ‘무엇으로 유명한지’ 묻는 질문에 답할 첫 재료"},
    "reservation": {"label": "예약 방법", "append": "예약", "hint": "예: 전화 예약, 네이버 예약",
                    "why": "AI 답변 26.2%에 ‘예약’이 나옵니다"},
    "parking": {"label": "주차", "append": "주차", "hint": "예: 주차 2대 가능",
                "why": "AI 답변 6.4%가 ‘주차’를 말합니다"},
}

# 지역 별칭 — data/region_coords.json (Open-Meteo Geocoding 기반 42개 시·군 별칭)
PLACE_ALIASES = [
    "전주", "경원동", "전북", "전라북도", "덕진", "완산", "삼례", "완주", "익산", "군산", "정읍", "남원", "김제",
    "서울", "강남", "홍대", "마포", "송파", "잠실", "부산", "해운대", "서면", "대구", "동성로", "수성",
    "광주", "수완", "상무", "광산", "대전", "둔산", "유성", "인천", "송도", "부평", "구월", "수원", "영통",
    "인계", "천안", "불당", "아산", "배방", "제주시", "제주도", "제주", "연동", "서귀포", "울산", "삼산",
    "청주", "세종", "창원", "마산", "김해", "포항", "구미", "성남", "분당", "판교", "야탑", "용인", "수지",
    "기흥", "동백", "고양", "일산", "화성", "동탄", "평택", "춘천", "원주", "강릉", "여수", "순천", "목포",
    "진주", "안양", "부천", "안산", "시흥", "파주", "김포", "광명", "하남", "구리", "남양주", "의정부",
]

_PLACE_PATTERNS = [
    re.compile(r"(?:[가-힣]{2,}(?:시|군))(?:\s?[가-힣]{1,4}(?:구|동|읍))?"),
    re.compile(r"[가-힣]{2,}(?:동|읍)"),
    re.compile(r"[가-힣]{1,6}(?:로|길)\s?\d+(?:-\d+)?(?:번길)?"),
    re.compile(r"[가-힣]{2,}역(?:\s?\d+번\s?출구)?"),
    re.compile(r"출구|인근|근처|건너편|맞은편|위치\s?[:：]|주소\s?[:：]"),
]
_PLACE_STOP = {
    "택시", "도시", "실시", "가시", "전시", "제시", "무시", "과시", "감시", "주시", "투시", "정시",
    "매시", "항시", "한시", "일시", "수시", "임시", "야시", "피시", "회식", "해군", "공군", "육군", "장군",
    "수군", "홍군", "미군", "국군", "아동", "운동", "노동", "활동", "이동", "자동", "행동", "공동", "협동",
    "변동", "진동", "감동", "출동", "대동", "소동", "유동", "부동", "태동", "가동", "작동", "합동", "검동",
    "초동", "읍", "동네",
}
_PRICE_RE = re.compile(r"\d[\d,]*\s?(?:만\s?원|천\s?원|원)|무료|가격\s?[:：]|요금\s?[:：]|단가|수강료|이용료|시술\s?가")
_HOURS_RE = re.compile(r"(?:오전|오후|아침|저녁|새벽|밤)?\s?\d{1,2}\s?(?:시|:\d{2})|영업\s?시간|운영\s?시간|"
                       r"휴무|연중\s?무휴|매일\s?(?:영업|오픈)|브레이크\s?타임|라스트\s?오더|오픈\s?\d|24시간")
_RESV_RE = re.compile(r"예약|카톡|온라인\s?예약|네이버\s?예약|전화\s?예약|문자\s?예약")
_PARK_RE = re.compile(r"주차")
_MENU_RE = re.compile(r"메뉴|대표|시그니처|커트|펌|염색|네일|젤|피부|관리|진료|검진|수술|치료|임플란트|수업|과정|프로그램|레슨|청소|인테리어|리모델링|촬영|사진|미용|목욕|국밥|파스타|스테이크|라멘|초밥|고기|빵|커피|아메리카노|라떼|미술|입시|드로잉|디자인|회화|기초|헬스|PT|요가|필라테스|스터디|독서실|증명사진|웨딩|프로필")

_TAIL_PARTICLES = set("은는이가을를도만와과로서의에까터리랑나란")

_BOUNDARY_BEFORE = set(" \t\n([{“\"'·-—/,:；;")
_BOUNDARY_AFTER = set(" \t\n.,!?~…)]}”\"'·")

_COPULA_RE = re.compile(r"^(?:입니다|이에요|예요|이다|이고|이며|이지만|이란|이라는|이라고|이라서|이므로|인데|인지|입니까|인가요|이죠|이네요)")
_PARTICLE_START = re.compile(r"^(?:은|는|이|가|을|를|과|와|도|만|로|으로|에서|에|까지|부터|처럼|보다|마다|이나|이란|랑|나|의|께|한테|에게)")


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def _clause_bounds(text: str, start: int, end: int) -> tuple[int, int]:
    """[start,end)가 속한 문장(마침표·줄바꿈 기준) 경계."""
    a = start
    while a > 0 and text[a - 1] not in ".!?\n":
        a -= 1
    b = end
    while b < len(text) and text[b] not in ".!?\n":
        b += 1
    return a, b


def _segments(text: str, a: int, b: int) -> list[tuple[int, int]]:
    """한 문장을 양보·연결 어미(지만/으나/는데/며,/고,/;)에서 잘라 하위 절 구간 목록을 준다.
    예) ‘최신 장비는 없지만 정성을 다하는 마음으로…’ → ‘최신 장비는 없지만’ / ‘ 정성을 다하는 마음으로…’"""
    clause = text[a:b]
    out, cur = [], 0
    for m in CONCESSION_RE.finditer(clause):
        out.append((a + cur, a + m.end()))
        cur = m.end()
    out.append((a + cur, b))
    return out


def _segment_for(text: str, start: int, end: int) -> tuple[int, int]:
    a, b = _clause_bounds(text, start, end)
    for sa, sb in _segments(text, a, b):
        if start >= sa and end <= sb:
            return sa, sb
    return a, b


def _find_preserved(text: str) -> list[dict]:
    spans = []
    for label, pat in PRESERVE_PATTERNS:
        for m in re.finditer(pat, text):
            if m.end() > m.start():
                spans.append({"start": m.start(), "end": m.end(), "label": label, "text": m.group(0)})
    # 부정·조건문 절: 절 전체를 보존으로 표시 (문장이 너무 길면 자른다)
    pos = 0
    for part in CLAUSE_SPLIT_RE.split(text):
        if part in ".!?\n" or not part.strip():
            pos += len(part)
            continue
        segs = []
        cur = 0
        for m in CONCESSION_RE.finditer(part):
            segs.append((cur, m.end()))
            cur = m.end()
        segs.append((cur, len(part)))
        for sa, sb in segs:
            seg = part[sa:sb]
            if seg.strip() and NEG_CLAUSE_RE.search(seg):
                lead = len(seg) - len(seg.lstrip())
                s = pos + sa + lead
                e = pos + sb - (len(seg) - len(seg.rstrip()))
                spans.append({"start": s, "end": e, "label": "부정·조건문", "text": text[s:e].strip()})
        pos += len(part)
    # 겹침 병합
    spans.sort(key=lambda x: (x["start"], -x["end"]))
    merged = []
    for sp in spans:
        if merged and sp["start"] < merged[-1]["end"]:
            prev = merged[-1]
            if sp["end"] > prev["end"]:
                prev["end"] = sp["end"]
                prev["text"] = text[prev["start"]:prev["end"]]
            continue
        merged.append(dict(sp))
    # 표시용으로 너무 긴 부정·조건문은 40자로 줄인다
    for sp in merged:
        if sp["label"] == "부정·조건문" and len(sp["text"]) > 40:
            sp["text"] = sp["text"][:39].rstrip() + "…"
    return merged


def _overlaps(span: dict, spans: list[dict]) -> bool:
    return any(span["start"] < s["end"] and span["end"] > s["start"] for s in spans)


def _auto_cut_candidates(text: str, preserved: list[dict]) -> tuple[list[dict], list[dict]]:
    """(삭제 확정 후보, 삭제 보류=플래그 승격 후보)"""
    ok, held = [], []
    for term in AUTO_CUT:
        for m in re.finditer(term["pat"], text):
            s, e = m.start(), m.end()
            span = {"start": s, "end": e, "text": m.group(0), "label": term["label"]}
            if _overlaps(span, preserved):
                continue
            reason_hold = _guard_reason(text, s, e)
            if reason_hold:
                held.append({**span, "note": reason_hold})
            else:
                ok.append(span)
    return ok, held


def _guard_reason(text: str, s: int, e: int) -> str:
    """자동 삭제가 문장을 깨뜨릴 수 있으면 이유를 돌려준다. None이면 안전."""
    # 1) 앞 경계: 바로 앞 글자가 한글·영숫자면 단어의 일부
    if s > 0 and text[s - 1] not in _BOUNDARY_BEFORE:
        return "단어의 일부일 수 있어 원문 보존"
    # 2) 뒤 경계: 바로 뒤 글자가 한글·영숫자면 붙은 말(프리미엄급·압도적이다 등)
    if e < len(text) and text[e] not in _BOUNDARY_AFTER:
        if text[e] in _TAIL_PARTICLES or "가" <= text[e] <= "힣":
            return "뒤말과 붙어 있어 원문 보존"
    # 3) 뒤에 남는 내용이 없으면(문장 끝) 삭제 금지
    rest = text[e:]
    rest_ns = rest.lstrip(" \t")
    if not rest_ns or rest_ns[0] in ".,!?~…)]}”\"'":
        return "문장 끝이라 빼면 어색해 원문 보존"
    if _COPULA_RE.match(rest_ns):
        return "서술어와 붙어 있어 원문 보존"
    # 4) 같은 하위 절에 부정·조건 표지가 있으면 보존 (예: ‘최신 장비는 없지만’)
    sa, sb = _segment_for(text, s, e)
    if NEG_CLAUSE_RE.search(text[sa:sb]):
        return "부정·조건 문맥이라 원문 보존"
    # 5) 빼고 난 절에 내용이 2자 미만이면 보존
    a, b = _clause_bounds(text, s, e)
    clause = text[a:b]
    remain = (clause[: s - a] + clause[e - a:])
    remain = re.sub(r"[\s.,!?~…·\-—:;'\"()\[\]]+", "", remain)
    if len(remain) < 2:
        return "빼면 문장이 남지 않아 원문 보존"
    return None


def _flag_candidates(text: str, preserved: list[dict], auto_ok: list[dict], held: list[dict]) -> list[dict]:
    out, seen = [], []
    blocked = preserved + auto_ok
    # 삭제 보류(문장이 깨질 수 있어 원문 보존)를 먼저 플래그로 승격 → 더 긴 표면을 그대로 보여 준다
    for h in held:
        seen.append(dict(h))
    terms = [(lab, pat, REWRITE_NOTE) for lab, pat in RISKY_FLAG_TERMS] + [(lab, pat, FLAG_NOTE) for lab, pat in FLAG_TERMS]
    for label, pat, note in terms:
        for m in re.finditer(pat, text):
            if m.end() <= m.start():
                continue
            span = {"start": m.start(), "end": m.end(), "text": m.group(0), "label": label, "note": note}
            if _overlaps(span, blocked):
                continue
            # 같은 자리 중복 방지
            if any(span["start"] < x["end"] and span["end"] > x["start"] for x in out + seen):
                continue
            # 부정·조건 문맥은 보존 (이미 preserved에 하위 절이 들어가 있어 대개 걸러짐)
            sa, sb = _segment_for(text, span["start"], span["end"])
            if NEG_CLAUSE_RE.search(text[sa:sb]):
                continue
            seen.append(span)
    out.extend(seen)
    out.sort(key=lambda x: (x["start"], x["end"]))
    # 표시용 label 정리: 실제 표면 텍스트를 쓴다
    for x in out:
        x["display"] = x["text"]
    return out


def _splice(text: str, cuts: list[dict]) -> str:
    """삭제 구간을 지우고 주변 공백을 정리한다."""
    if not cuts:
        return text.strip()
    out = []
    cur = 0
    for c in sorted(cuts, key=lambda x: x["start"]):
        out.append((text[cur:c["start"]], c))
        cur = c["end"]
    tail = text[cur:]
    # 뒤에서부터 지운다
    res = text
    for c in sorted(cuts, key=lambda x: x["start"], reverse=True):
        s, e = c["start"], c["end"]
        before = res[:s]
        after = res[e:]
        pre = before.rstrip(" \t")
        post = after.lstrip(" \t")
        if pre.endswith("\n") or not pre:
            res = pre + post
        elif post:
            res = pre + " " + post
        else:
            res = pre
    # 공백 정리 (줄바꿈은 유지)
    lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in res.split("\n")]
    lines = [ln for ln in lines if ln != ""] if all(ln == "" for ln in lines) else lines
    return "\n".join(lines).strip()


def _clean_punct(s: str) -> str:
    s = re.sub(r"\s+([,.!?])", r"\1", s)
    s = re.sub(r"([,.!?])\1+", r"\1", s)
    s = re.sub(r"[,·]\s*(?=[.!?])", "", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def _slot_presence(text: str) -> dict:
    slots = {}
    # place
    ev = None
    for alias in sorted(PLACE_ALIASES, key=len, reverse=True):
        m = re.search(r"(?:[가-힣]{1,5}(?:시|군|구)\s)?" + re.escape(alias), text)
        if m:
            ev = m.group(0).strip()
            break
    if ev is None:
        for rx in _PLACE_PATTERNS:
            for m in rx.finditer(text):
                tok = m.group(0).strip()
                core = tok.strip("0123456789 -~()[]")
                if core in _PLACE_STOP or tok in _PLACE_STOP:
                    continue
                ev = tok
                break
            if ev:
                break
    slots["place"] = {"present": ev is not None, "evidence": ev or ""}
    for key, rx in (("hours", _HOURS_RE), ("price", _PRICE_RE), ("menu", _MENU_RE), ("reservation", _RESV_RE), ("parking", _PARK_RE)):
        m = rx.search(text)
        slots[key] = {"present": m is not None, "evidence": m.group(0).strip() if m else ""}
    return slots


def _slot_context(text: str, ev: str) -> str:
    """슬롯 근거를 같은 문장 안에서 앞뒤로 조금만 잘라 보여 준다(전부 입력 원문)."""
    if not ev:
        return ""
    i = text.find(ev)
    if i < 0:
        return ev
    sa = i
    while sa > 0 and text[sa - 1] not in ".!?\n":
        sa -= 1
    sb = i + len(ev)
    while sb < len(text) and text[sb] not in ".!?\n":
        sb += 1
    a = max(sa, i - 10)
    b = min(sb, i + len(ev) + 12)
    frag = text[a:b].replace("\n", " ").strip()
    if len(frag) > 36:
        frag = frag[:35].rstrip() + "…"
    return frag


def analyze(text: str) -> dict:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    raw = text
    text = text.strip()
    if not text:
        return {
            "input": raw, "completed": "", "pieces": [], "deleted": [], "flagged": [], "preserved": [],
            "slots": {k: {"present": False, "evidence": ""} for k in SLOT_ORDER},
            "filled": 0, "hype_count": 0, "facts_count": 0,
        }

    preserved = _find_preserved(text)
    auto_ok, held = _auto_cut_candidates(text, preserved)
    flagged = _flag_candidates(text, preserved, auto_ok, held)
    deleted = sorted(auto_ok, key=lambda x: x["start"])
    # pieces (표시용)
    marks = []
    for i, c in enumerate(deleted, 1):
        marks.append({**c, "kind": "cut", "no": i})
    for f in flagged:
        marks.append({**f, "kind": "flag"})
    for p in preserved:
        marks.append({**p, "kind": "keep"})
    marks.sort(key=lambda x: (x["start"], -(x["end"] - x["start"])))
    chosen, last = [], 0
    prio = {"cut": 0, "keep": 1, "flag": 2}
    for m in marks:
        if m["start"] >= last:
            chosen.append(m)
            last = m["end"]
    pieces, cur = [], 0
    for m in chosen:
        if m["start"] > cur:
            pieces.append({"kind": "plain", "text": text[cur:m["start"]]})
        pieces.append({"kind": m["kind"], "text": text[m["start"]:m["end"]], "label": m.get("label", ""),
                       **({"no": m["no"]} if m["kind"] == "cut" else {})})
        cur = m["end"]
    if cur < len(text):
        pieces.append({"kind": "plain", "text": text[cur:]})

    completed = _clean_punct(_splice(text, deleted))
    slots = _slot_presence(text)
    # 없어진 빈칸만 보완 대상
    filled = sum(1 for k in SLOT_ORDER if slots[k]["present"])

    return {
        "input": raw,
        "completed": completed,
        "pieces": pieces,
        "deleted": [{"label": d["label"], "text": d["text"], "reason": CUT_REASON} for d in deleted],
        "flagged": [{"label": f.get("label", f["text"]), "text": f["text"], "note": f.get("note") or FLAG_NOTE} for f in flagged],
        "preserved": [{"label": p["label"], "text": p["text"]} for p in preserved],
        "slots": {k: {**slots[k], "context": _slot_context(text, slots[k]["evidence"])} for k in SLOT_ORDER},
        "filled": filled,
        "hype_count": len(deleted) + len(flagged),
        "facts_count": len(preserved),
    }


def completed_with_slots(text: str, slot_values: dict | None) -> str:
    """다듬은 소개글 + 사장님이 직접 채운 빈칸 값만 합친 완성 소개글."""
    res = analyze(text)
    base = res["completed"]
    add = []
    for k in SLOT_ORDER:
        if res["slots"][k]["present"]:
            continue
        v = ((slot_values or {}).get(k) or "").strip()
        if v:
            v_clean = re.sub(r"\s+", " ", v)
            add.append(f"{SLOTS[k]['append']}: {v_clean}")
    if add:
        base = (base.rstrip() + "\n" + " · ".join(add)).strip() if base.strip() else " · ".join(add)
    return base
