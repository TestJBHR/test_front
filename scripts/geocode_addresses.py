#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV의 '재산 소재지' 주소를 지오코딩하여 data/sites.json으로 내보냅니다.
기본 필터는 다음과 같습니다:
- 재산 소재지에 '대전광역시' 포함
- 유형분류 == '활용'
- 사용여부 == '미사용'

지오코딩 제공자:
- Kakao Local REST API (권장): 환경변수 KAKAO_REST_API_KEY 필요
- (대안) OSM Nominatim: API키 없이 가능(저속/연구·테스트 용도), 1초당 1요청 권장

사용법:
    python scripts/geocode_addresses.py --csv "/path/to/국가철도공단_철도 유휴부지_20240619.csv"
옵션:
    --all            # 필터를 적용하지 않고 전체 주소를 지오코딩
    --provider nominatim|kakao   # 강제로 제공자 선택(기본: kakao 있으면 kakao, 없으면 nominatim)
    --out data/sites.json        # 출력 파일 경로
"""
import os, time, json, argparse, sys
import pandas as pd
import requests
from urllib.parse import urlencode, quote_plus

CACHE_PATH = "data/geocode_cache.json"

def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            return json.load(open(CACHE_PATH, "r", encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_cache(cache):
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

def geocode_kakao(address, api_key):
    headers = {"Authorization": f"KakaoAK {api_key}"}
    url = "https://dapi.kakao.com/v2/local/search/address.json"
    params = {"query": address}
    r = requests.get(url, headers=headers, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()
    if data.get("documents"):
        d = data["documents"][0]
        return float(d["y"]), float(d["x"])  # lat, lng
    return None

def geocode_nominatim(address):
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": address,
        "format": "json",
        "limit": 1,
        "countrycodes": "kr",
        "addressdetails": 1,
    }
    headers = {"User-Agent": "idle-land-prototype/1.0 (contact: example@example.com)"}
    r = requests.get(url, params=params, headers=headers, timeout=20)
    r.raise_for_status()
    arr = r.json()
    if arr:
        item = arr[0]
        return float(item["lat"]), float(item["lon"])
    return None

def detect_encoding(path):
    for enc in ["cp949", "utf-8-sig", "euc-kr"]:
        try:
            pd.read_csv(path, nrows=1, encoding=enc)
            return enc
        except Exception:
            continue
    return "utf-8-sig"

def to_float(x):
    try:
        return float(str(x).replace(",", "").strip())
    except Exception:
        return 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="원본 CSV 파일 경로")
    ap.add_argument("--provider", choices=["kakao", "nominatim"], default=None)
    ap.add_argument("--out", default="data/sites.json")
    ap.add_argument("--all", action="store_true", help="필터 미적용: 전체 주소 지오코딩")
    args = ap.parse_args()

    enc = detect_encoding(args.csv)
    df = pd.read_csv(args.csv, encoding=enc)
    df.columns = [c.strip() for c in df.columns]

    # 기본 필터(대전 + 활용 + 미사용)
    if not args.all:
        mask = (
            df["재산 소재지"].astype(str).str.contains("대전광역시", na=False)
            & (df["유형분류"].astype(str).str.strip() == "활용")
            & (df["사용여부"].astype(str).str.strip() == "미사용")
        )
        df = df[mask].copy()

    provider = args.provider
    api_key = os.getenv("KAKAO_REST_API_KEY")
    if provider is None:
        provider = "kakao" if api_key else "nominatim"

    cache = load_cache()
    sites = []
    count = 0

    for _, row in df.iterrows():
        address = str(row.get("재산 소재지", "")).strip()
        if not address:
            continue
        # 캐시
        if address in cache:
            lat, lng = cache[address]
        else:
            latlng = None
            if provider == "kakao":
                if not api_key:
                    print("[WARN] KAKAO_REST_API_KEY가 없어 nominatim으로 대체합니다.", file=sys.stderr)
                    provider = "nominatim"
                else:
                    try:
                        latlng = geocode_kakao(address, api_key)
                        time.sleep(0.2)  # 카카오는 상대적으로 여유
                    except Exception as e:
                        print(f"[KAKAO] 실패: {address} -> {e}", file=sys.stderr)
            if latlng is None:
                # nominatim fallback
                try:
                    latlng = geocode_nominatim(address)
                    time.sleep(1.1)  # nominatim 1req/s 권장
                except Exception as e:
                    print(f"[NOMINATIM] 실패: {address} -> {e}", file=sys.stderr)

            if latlng is None:
                print(f"[WARN] 지오코딩 실패: {address}", file=sys.stderr)
                continue
            lat, lng = latlng
            cache[address] = [lat, lng]
            save_cache(cache)

        name = f"{row.get('노선명','')} 유휴부지 ({int(row.get('일련번호', len(sites)+1))})".strip()
        desc_parts = []
        for k in ["유형분류","사용여부","24년 용도","향후 사용계획 및 추진사항"]:
            v = row.get(k)
            if pd.notna(v) and str(v).strip():
                desc_parts.append(f"{k}: {v}")
        desc = " · ".join(desc_parts)
        area = to_float(row.get("공부상 면적", 0))

        sites.append({
            "id": len(sites)+1,
            "name": name if name else f"유휴부지 ({len(sites)+1})",
            "address": address,
            "lat": lat, "lng": lng,
            "owner": "국가철도공단",
            "area_m2": area,
            "desc": desc
        })
        count += 1

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(sites, f, ensure_ascii=False, indent=2)

    print(f"[DONE] {count}건 내보냄 → {args.out}")
    if provider == "nominatim":
        print("[INFO] nominatim 사용: 테스트 용도이며 과도한 트래픽을 보내지 마세요. 1req/s 권장.")

if __name__ == "__main__":
    main()
