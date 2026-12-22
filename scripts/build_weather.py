#!/usr/bin/env python3
"""Open-Meteo 현재 날씨 스냅샷 → data/weather_snapshot.json.

브라우저(part3c_app.js)는 열릴 때마다 Open-Meteo 를 직접 fetch 해 실시간 날씨를 보여 주고,
응답이 없거나 늦으면 이 스냅샷으로 깔끔하게 폴백합니다(콘솔 에러 없음).
data/region_coords.json 의 모든 동네 좌표에 대해 순서대로 1회씩 호출합니다.

실행:
    python scripts/build_weather.py
"""
from __future__ import annotations

import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
REGIONS = os.path.join(DATA, "region_coords.json")
OUT = os.path.join(DATA, "weather_snapshot.json")
ENDPOINT = "https://api.open-meteo.com/v1/forecast"
KST = datetime.timezone(datetime.timedelta(hours=9))


def fetch(lat: float, lon: float) -> dict:
    qs = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "current": "temperature_2m,precipitation,weather_code",
        "timezone": "Asia/Seoul",
    })
    req = urllib.request.Request(ENDPOINT + "?" + qs, headers={"User-Agent": "genrank-0396-weather/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    with open(REGIONS, encoding="utf-8") as f:
        reg = json.load(f)
    now = datetime.datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00")
    out_regions = {}
    ok, failed = [], []
    old = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as f:
                old = json.load(f).get("regions", {})
        except Exception:
            old = {}

    for key, r in reg["regions"].items():
        try:
            data = fetch(r["lat"], r["lon"])
            cur = data.get("current") or {}
            out_regions[key] = {
                "lat": r["lat"], "lon": r["lon"],
                "fetched_at": datetime.datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00"),
                "current": {
                    "time": cur.get("time"),
                    "temperature_2m": cur.get("temperature_2m"),
                    "precipitation": cur.get("precipitation"),
                    "weather_code": cur.get("weather_code"),
                },
                "current_units": data.get("current_units") or {},
            }
            ok.append(key)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{key}: {e}")
            if key in old:
                out_regions[key] = old[key]
        time.sleep(0.12)

    snap = {
        "meta": {
            "source": "Open-Meteo",
            "source_url": "https://open-meteo.com",
            "endpoint": ENDPOINT,
            "fields": "current=temperature_2m,precipitation,weather_code",
            "timezone": "Asia/Seoul",
            "fetched_at": now,
            "ok_regions": len(ok),
            "failed_regions": failed,
            "note": ("Open-Meteo 무료 API(키 없음·CORS 허용)에서 받은 현재 날씨 스냅샷입니다. "
                     "브라우저는 열릴 때마다 같은 엔드포인트를 직접 fetch 하고, 실패·지연 시에만 이 스냅샷으로 폴백합니다."),
        },
        "regions": out_regions,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} — regions ok {len(ok)} / {len(reg['regions'])} · failed {failed[:3]}")
    jj = out_regions.get("전주")
    if jj:
        print("전주 current:", jj["current"])


if __name__ == "__main__":
    main()
