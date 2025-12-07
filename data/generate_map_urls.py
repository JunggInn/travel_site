import csv
import urllib.parse

# ==============================
# 설정 부분
# ==============================

# 1) 입력 CSV 파일 이름 (기존에 네가 쓰던 파일)
INPUT_FILE = "itineraries.csv"

# 2) 출력 CSV 파일 이름 (지도 URL이 추가된 새로운 파일)
OUTPUT_FILE = "itineraries_with_maps.csv"

# 3) 기본 도시 이름 (검색 정확도를 위해 붙일 단어)
#    도쿄 일정이면 "도쿄", 오사카면 "오사카" 이런 식으로 바꿔도 됨
BASE_CITY = "도쿄"


# ==============================
#  실제 처리 로직
# ==============================

def main():
    # 1) CSV 읽기
    with open(INPUT_FILE, "r", encoding="utf-8", newline="") as f_in:
        reader = csv.DictReader(f_in)
        original_fieldnames = reader.fieldnames

        if original_fieldnames is None:
            raise ValueError("CSV에 헤더(첫 줄 컬럼 이름)가 없습니다.")

        # day1, day2, ... 이런 컬럼들 찾아내기
        day_cols = [c for c in original_fieldnames if c.startswith("day")]

        # 기존 컬럼 + dayX_map 컬럼 추가
        fieldnames = list(original_fieldnames)
        for col in day_cols:
            map_col = col + "_map"   # 예: day1 -> day1_map
            if map_col not in fieldnames:
                fieldnames.append(map_col)

        # 2) 새 CSV에 쓰기 준비
        with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f_out:
            writer = csv.DictWriter(f_out, fieldnames=fieldnames)
            writer.writeheader()

            # 3) 각 행(row) 처리
            for row in reader:
                for col in day_cols:
                    text = (row.get(col) or "").strip()
                    map_col = col + "_map"

                    if not text:
                        # 이 날 일정이 비어있으면 URL도 없음
                        row[map_col] = ""
                        continue

                    # "신주쿠 도착;이치란 라멘;..." 형식 → 리스트로 분리
                    activities = [a.strip() for a in text.split(";") if a.strip()]

                    urls = []
                    for act in activities:
                        # 검색어: "도쿄 신주쿠 도착" 이런 식으로 도시 이름을 앞에 붙여줌
                        query = f"{BASE_CITY} {act}"
                        encoded = urllib.parse.quote_plus(query)
                        url = f"https://www.google.com/maps/search/?api=1&query={encoded}"
                        urls.append(url)

                    # 다시 세미콜론 기준으로 붙여서 저장
                    row[map_col] = ";".join(urls)

                # 처리한 row를 새 CSV에 쓰기
                writer.writerow(row)

    print(f"완료! '{INPUT_FILE}' → '{OUTPUT_FILE}' 로 지도 URL이 추가되었습니다.")


if __name__ == "__main__":
    main()
