import csv
import os
import urllib.parse

INPUT_FILE = "data/itineraries.csv"
OUTPUT_FILE = "data/itineraries_with_urls.csv"

def make_google_url(place_name):
    """
    장소명 → 구글 검색 지도 URL 생성 (API 불필요)
    """
    query = urllib.parse.quote(place_name)
    return f"https://www.google.com/maps/search/?api=1&query={query}"

def extract_places(activity_text):
    """
    '신주쿠;이치란 라멘;오모이데 요코초' → ['신주쿠', '이치란 라멘', ...]
    """
    if not activity_text:
        return []
    return [p.strip() for p in activity_text.split(";") if p.strip()]

def main():
    print("📍 CSV 일정 → 지도 검색 URL 자동 생성 중...")

    if not os.path.exists(INPUT_FILE):
        print("❌ ERROR: data/itineraries.csv 파일이 존재하지 않습니다.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for row in rows:
        all_places = []

        # day1 ~ day30까지 지원
        for i in range(1, 31):
            col = row.get(f"day{i}")
            if col:
                all_places.extend(extract_places(col))

        # 중복 제거
        unique_places = list(dict.fromkeys(all_places))

        # URL 생성
        url_list = [make_google_url(p) for p in unique_places]

        row["map_urls"] = ";".join(url_list)

    # 파일 저장
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f_out:
        writer = csv.DictWriter(f_out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("✅ 완료: data/itineraries_with_urls.csv 생성됨!")

if __name__ == "__main__":
    main()
