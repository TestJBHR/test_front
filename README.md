
# Idle Land Web App — Daejeon filtered
필터: 재산 소재지='대전광역시' 포함, 유형분류='활용', 사용여부='미사용'.

## 로컬 실행
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
# http://127.0.0.1:5000
```

## Render 배포
1) GitHub에 이 폴더 업로드
2) Render → New → Web Service
3) Build: `pip install -r requirements.txt`
4) Start: `gunicorn app:app --bind 0.0.0.0:$PORT`


## 주소 → 좌표(정확 위치)로 바꾸기(지오코딩)
1) CSV 준비(예: 국가철도공단_철도 유휴부지_20240619.csv)
2) (선택) Kakao Local API 키를 발급받아 `.env`에 `KAKAO_REST_API_KEY=...` 입력
3) 실행
```bash
# 가상환경 활성화 후
pip install requests pandas

# 기본(대전·활용·미사용만 지오코딩)
python scripts/geocode_addresses.py --csv "/경로/국가철도공단_철도 유휴부지_20240619.csv"

# 전체 행을 지오코딩하고 싶다면
python scripts/geocode_addresses.py --csv "/경로/파일.csv" --all

# nominatim 강제 사용
python scripts/geocode_addresses.py --csv "/경로/파일.csv" --provider nominatim
```
- 결과는 `data/sites.json`으로 저장되고, 앱을 다시 실행하면 **정확 주소 위치로 마커**가 찍힙니다.
- `data/geocode_cache.json`에 주소별 좌표가 캐시되어, 재실행 시 빠르게 동작합니다.
