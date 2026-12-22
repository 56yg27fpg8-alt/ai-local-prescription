#!/usr/bin/env python3
"""「오늘의 조건어」 — 실시간 날씨(Open-Meteo) × 한국 요일·월말·방학·공휴일 규칙.

src/part3c_app.js 의 pickDaily() 와 같은 규칙을 Python 정적 빌드(첫 HTML)에서도 계산합니다.
지어낸 문구가 아니라
  · data/region_coords.json        — 동네 이름 → 실제 좌표(기본 전주 35.8242, 127.1480)
  · data/kr_season_calendar.json   — 공휴일·방학·연말·월말·요일 규칙 + 업종별 조건어
  · data/weather_snapshot.json     — Open-Meteo 현재 날씨 스냅샷(실시간 fetch 실패 시 폴백)
세 파일만 읽어 "오늘(날짜·요일·기온·날씨)에 딱 붙는 조건어 1개"를 고릅니다.

실행 예:
    python scripts/daily_condition.py            # 오늘(전주 · 미술학원) 조건어 출력
    python scripts/daily_condition.py 서울 식당   # 동네·업종 지정
"""
from __future__ import annotations

import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")

REGIONS_PATH = os.path.join(DATA, "region_coords.json")
CALENDAR_PATH = os.path.join(DATA, "kr_season_calendar.json")
WEATHER_PATH = os.path.join(DATA, "weather_snapshot.json")

KST = datetime.timezone(datetime.timedelta(hours=9))
WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"]

# WMO weather code (Open-Meteo) → 한국어 라벨
WEATHER_LABELS = {
    0: "맑음",
    1: "대체로 맑음",
    2: "구름 조금",
    3: "흐림",
    45: "안개",
    48: "서리 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "짙은 이슬비",
    56: "어는 이슬비",
    57: "어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "어는 비",
    67: "어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "진눈깨비",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "우박 동반 뇌우",
    99: "우박 동반 뇌우",
}
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}


def load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_regions() -> dict:
    return load_json(REGIONS_PATH)


def load_calendar() -> dict:
    return load_json(CALENDAR_PATH)


def load_weather() -> dict:
    if os.path.exists(WEATHER_PATH):
        return load_json(WEATHER_PATH)
    return {"meta": {}, "regions": {}}


def kst_now() -> datetime.datetime:
    return datetime.datetime.now(KST)


def weather_label(code) -> str:
    try:
        return WEATHER_LABELS.get(int(code), "날씨 정보 없음")
    except (TypeError, ValueError):
        return "날씨 정보 없음"


def _norm(s: str) -> str:
    return "".join((s or "").split())


def resolve_region(dong: str, regions: dict | None = None) -> tuple[str, dict]:
    """동네 문자열에서 가장 먼저 일치하는 별칭의 좌표를 찾는다. 없으면 기본 전주."""
    if regions is None:
        regions = load_regions()
    meta = regions.get("meta", {})
    default_key = meta.get("default", "전주")
    text = _norm(dong)
    best = None
    if text:
        for key, r in regions.get("regions", {}).items():
            for alias in r.get("aliases", []):
                a = _norm(alias)
                if a and a in text:
                    cand = (len(a), key)
                    if best is None or cand[0] > best[0]:
                        best = cand
    if best:
        key = best[1]
        return key, regions["regions"][key]
    r = regions["regions"][default_key]
    return default_key, r


def weather_slot(temp: float | None, precip: float | None, code: int | None) -> str | None:
    if temp is None:
        return None
    try:
        t = float(temp)
        p = float(precip or 0.0)
        c = int(code) if code is not None else -1
    except (TypeError, ValueError):
        return None
    if c in SNOW_CODES or (p > 0 and t <= 1.5):
        return "snow"
    if c in RAIN_CODES or p >= 1:
        return "rain"
    if t <= 0:
        return "cold"
    if t >= 28:
        return "hot"
    return None


def _in_period(date_str: str, period: dict) -> bool:
    return bool(period.get("start")) and period["start"] <= date_str <= period.get("end", "9999-12-31")


def holiday_for(date_str: str, cal: dict) -> dict | None:
    for h in cal.get("holidays", []):
        if h.get("date") == date_str:
            return h
    return None


def period_for(date_str: str, cal: dict, pid: str) -> dict | None:
    for p in cal.get("periods", []):
        if p.get("id") == pid:
            return p
    return None


def calendar_slot(dt: datetime.datetime, cal: dict) -> str:
    """요일·월말·방학·공휴일 규칙(우선순위: 공휴일 → 주말 전날(목·금) → 월요일 오전 → 주말 → 연말 → 월말 → 방학 → 평일)."""
    meta = cal.get("meta", {})
    date_str = dt.strftime("%Y-%m-%d")
    dow = dt.weekday()  # Mon=0 .. Sun=6
    py_dow = (dow + 1) % 7  # JS getUTCDay() 와 같게 Sun=0
    hour = dt.hour
    if holiday_for(date_str, cal):
        return "holiday"
    if py_dow in (meta.get("weekend_eve_days") or [4, 5]):
        return "weekend_eve"
    if py_dow == 1 and hour < int(meta.get("monday_hour_before") or 12):
        return "monday"
    if py_dow in (0, 6):
        return "weekend"
    if _in_period(date_str, period_for(date_str, cal, "year_end") or {}):
        return "year_end"
    import calendar as _cal

    days_in_month = _cal.monthrange(dt.year, dt.month)[1]
    if dt.day > days_in_month - int(meta.get("month_end_days") or 5):
        return "month_end"
    if _in_period(date_str, period_for(date_str, cal, "winter_vacation") or {}):
        return "winter_vacation"
    if _in_period(date_str, period_for(date_str, cal, "summer_vacation") or {}):
        return "summer_vacation"
    return "default"


def pick_condition(cat_key: str, slot: str, dt: datetime.datetime, cal: dict) -> tuple[str, int, int]:
    """업종별 조건어 — 리스트면 날짜(일)로 매일 순환."""
    by_cat = cal.get("by_cat", {}).get(cat_key) or {}
    vals = by_cat.get(slot)
    if vals is None:
        vals = by_cat.get("default") or ""
    if isinstance(vals, list):
        if not vals:
            return "", 0, 0
        idx = (dt.day - 1) % len(vals)
        return vals[idx], idx, len(vals)
    return str(vals), 0, 1


def slot_reason(slot: str, dt: datetime.datetime, cal: dict) -> str:
    date_str = dt.strftime("%Y-%m-%d")
    h = holiday_for(date_str, cal)
    if slot == "holiday" and h:
        return f"공휴일({h['name']})"
    if slot == "weekend_eve":
        return f"{WEEKDAYS[(dt.weekday() + 1) % 7]}요일 — 주말 전날"
    if slot == "monday":
        return "월요일 오전"
    if slot == "weekend":
        return f"{WEEKDAYS[(dt.weekday() + 1) % 7]}요일 — 주말"
    if slot == "year_end":
        p = period_for(date_str, cal, "year_end") or {}
        return f"연말({_md(p.get('start'))}~{_md(p.get('end'))})"
    if slot == "month_end":
        return "월말"
    if slot in ("winter_vacation", "summer_vacation"):
        p = period_for(date_str, cal, slot) or {}
        return f"{p.get('label', slot)}({_md(p.get('start'))}~{_md(p.get('end'))})"
    if slot in ("snow", "rain", "cold", "hot"):
        return (cal.get("slots", {}).get(slot) or {}).get("label", slot)
    return "평일"


def _md(date_str: str | None) -> str:
    if not date_str:
        return ""
    return f"{int(date_str[5:7])}/{int(date_str[8:10])}"


def pick(cat_key: str = "services-education-art", dong: str | None = None,
         dt: datetime.datetime | None = None, weather: dict | None = None,
         source: str = "snapshot", regions: dict | None = None, cal: dict | None = None,
         snap: dict | None = None, with_next: bool = True) -> dict:
    """오늘의 조건어 1개 + 근거.

    weather 를 주지 않으면 weather_snapshot.json 의 해당 동네 현재 날씨를 씁니다.
    source: 'live'(브라우저 실시간 fetch) | 'snapshot'(저장 스냅샷)
    """
    if regions is None:
        regions = load_regions()
    if cal is None:
        cal = load_calendar()
    if snap is None:
        snap = load_weather()
    if dt is None:
        dt = kst_now()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=KST)
    dt = dt.astimezone(KST)
    if not dong:
        dong = regions.get("meta", {}).get("default_dong", "전주 경원동")
    region_key, region = resolve_region(dong, regions)

    if weather is None:
        rs = (snap.get("regions") or {}).get(region_key)
        if rs and rs.get("current"):
            weather = rs["current"]
        else:
            # 기본 지역(전주) 스냅샷으로 폴백
            dk = regions.get("meta", {}).get("default", "전주")
            rs = (snap.get("regions") or {}).get(dk) or {}
            weather = rs.get("current") or {}
            region_key = dk
            region = regions["regions"][dk]

    temp = weather.get("temperature_2m")
    precip = weather.get("precipitation")
    code = weather.get("weather_code")
    captured = weather.get("time") or ""
    wlabel = weather_label(code)

    wslot = weather_slot(temp, precip, code)
    if wslot:
        slot = wslot
    else:
        slot = calendar_slot(dt, cal)

    cond, idx, nvar = pick_condition(cat_key, slot, dt, cal)
    date_str = dt.strftime("%Y-%m-%d")
    wd = WEEKDAYS[(dt.weekday() + 1) % 7]
    hm = dt.strftime("%H:%M")
    s = cal.get("slots", {}).get(slot) or {}
    slot_label = s.get("label", slot)
    temp_txt = "—" if temp is None else f"{float(temp):.1f}℃"
    precip_txt = ""
    if precip not in (None, 0, 0.0):
        precip_txt = f" · 강수 {float(precip):.1f}mm"

    reason = slot_reason(slot, dt, cal)
    src_label = "Open-Meteo 실시간" if source == "live" else (
        f"Open-Meteo 스냅샷 {captured[5:10].replace('-', '/')} {captured[11:16]}" if captured else "Open-Meteo 스냅샷")

    ctx = f"{dong} · {date_str} ({wd}) · {temp_txt} · {wlabel} · {hm} KST"
    why = f"왜: {wd}요일 · {temp_txt} {wlabel}{precip_txt} · {reason} — {src_label}"
    badge = ("날씨: " + ("Open-Meteo 실시간" if source == "live" else "스냅샷 폴백") +
             (f" ({captured[11:16]})" if captured else ""))

    out = {
        "date": date_str,
        "weekday": wd,
        "time": hm,
        "dong": dong,
        "region_key": region_key,
        "region_name": region.get("name", region_key),
        "lat": region.get("lat"),
        "lon": region.get("lon"),
        "temp": temp,
        "precip": precip,
        "code": code,
        "weather": wlabel,
        "slot": slot,
        "slot_label": slot_label,
        "reason": reason,
        "condition": cond,
        "variant": idx + 1,
        "variants": nvar,
        "source": source,
        "source_label": src_label,
        "captured": captured,
        "ctx": ctx,
        "why": why,
        "badge": badge,
    }
    if with_next:
        nxt = dt + datetime.timedelta(days=1)
        ndate = nxt.strftime("%Y-%m-%d")
        nwd = WEEKDAYS[(nxt.weekday() + 1) % 7]
        # 내일은 달력 규칙만으로 미리 봅니다(내일 날씨는 아직 모름).
        nslot = calendar_slot(nxt, cal)
        ncond, _, _ = pick_condition(cat_key, nslot, nxt, cal)
        nreason = slot_reason(nslot, nxt, cal)
        out["next"] = {
            "date": ndate,
            "weekday": nwd,
            "slot": nslot,
            "condition": ncond,
            "reason": nreason,
        }
    return out


def main() -> None:
    cat = "services-education-art"
    dong = "전주 경원동"
    if len(sys.argv) > 1:
        dong = sys.argv[1]
    if len(sys.argv) > 2:
        cat = sys.argv[2]
    p = pick(cat, dong)
    print(json.dumps(p, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
