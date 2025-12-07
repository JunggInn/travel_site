# app.py — CSV 기반 일정 시스템 + 레거시 UI + 지도 + PDF
import os
import csv
import json
import io

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    send_file,
    abort,
)
from werkzeug.utils import secure_filename

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# ---------------------------------
# 기본 설정
# ---------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "")

# ---------------------------------
# CSV 기반 Itinerary 클래스
# ---------------------------------
class Itinerary:
    def __init__(self, it_id, title, category, audience, days, source_csv):
        self.id = it_id
        self.title = title
        self.category = category
        self.audience = audience
        self.days = days  # [{"day":1,"activities":[...]}]
        self.source_csv = source_csv


ALL_ITINERARIES = []  # 메모리에 모든 일정 저장


def load_all_itineraries():
    """data/ 폴더 안의 모든 CSV를 읽어서 ALL_ITINERARIES 갱신"""
    global ALL_ITINERARIES
    ALL_ITINERARIES = []

    next_id = 1

    # data 폴더 안 CSV 파일 모두 읽기
    for filename in sorted(os.listdir(DATA_DIR)):
        if not filename.lower().endswith(".csv"):
            continue
        path = os.path.join(DATA_DIR, filename)
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    title = row.get("title") or row.get("제목") or "제목 없음"
                    category = row.get("category", "")
                    audience = row.get("audience", "")

                    days = []
                    for i in range(1, 31):  # day1 ~ day30까지 지원
                        col = row.get(f"day{i}")
                        if col and str(col).strip():
                            acts = [
                                x.strip() for x in str(col).split(";") if x.strip()
                            ]
                            days.append({"day": i, "activities": acts})

                    if not days:
                        continue

                    it = Itinerary(
                        it_id=next_id,
                        title=title,
                        category=category,
                        audience=audience,
                        days=days,
                        source_csv=filename,
                    )
                    ALL_ITINERARIES.append(it)
                    next_id += 1

        except Exception as e:
            print(f"[WARN] CSV 읽기 실패: {filename} - {e}")

    print(f"[INFO] 일정 개수: {len(ALL_ITINERARIES)}")


def get_itinerary_or_404(it_id: int) -> Itinerary:
    for it in ALL_ITINERARIES:
        if it.id == it_id:
            return it
    abort(404)


# 서버 시작 시 한 번 CSV 전체 로드
load_all_itineraries()

# ---------------------------------
# Flask 앱 설정
# ---------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "ji_travel_csv_only_secret")


# ---------------------------------
# 레거시 페이지 (기존 UI 유지)
# ---------------------------------
@app.route("/")
def index():
    places = [
        {
            "id": 1,
            "name": "서울",
            "summary": "역사와 현대가 공존하는 도시",
            "images": ["seoul1.jpg", "seoul2.jpg", "seoul3.jpg"],
        },
        {
            "id": 2,
            "name": "제주",
            "summary": "바다와 자연이 아름다운 섬",
            "images": ["jeju1.jpg", "jeju2.jpg"],
        },
        {
            "id": 3,
            "name": "부산",
            "summary": "해운대와 광안리의 해변 도시",
            "images": ["busan1.jpg", "busan2.jpg"],
        },
        {
            "id": 4,
            "name": "강릉",
            "summary": "경포대와 커피거리로 유명",
            "images": ["gangneung1.jpg", "gangneung2.jpg"],
        },
        {
            "id": 5,
            "name": "후쿠오카",
            "summary": "이치란 라멘과 모츠나베가 유명한 도시",
            "images": ["fukuoka1.jpg", "fukuoka2.jpg"],
        },
        {
            "id": 6,
            "name": "도쿄",
            "summary": "일본의 수도, 도쿄타워 야경",
            "images": ["tokyo1.jpg", "tokyo2.jpg"],
        },
    ]
    return render_template("index.html", places=places)


@app.route("/destinations")
def destinations():
    traveler_type = request.args.get("type")
    data = {
        "서울": {
            "places": ["남산타워", "경복궁", "홍대 카페"],
            "type": "도시",
            "images": ["seoul1.jpg", "seoul2.jpg", "seoul3.jpg"],
        },
        "제주": {
            "places": ["성산일출봉", "협재해수욕장", "우도"],
            "type": "자연",
            "images": ["jeju1.jpg", "jeju2.jpg", "jeju3.jpg"],
        },
        "부산": {
            "places": ["해운대", "광안리", "기장 카페"],
            "type": "해변",
            "images": ["busan1.jpg", "busan2.jpg"],
        },
        "강릉": {
            "places": ["경포대", "안목해변 커피거리"],
            "type": "해변",
            "images": ["gangneung1.jpg", "gangneung2.jpg"],
        },
        "후쿠오카": {
            "places": ["텐진", "유후인"],
            "type": "도시",
            "images": ["fukuoka1.jpg", "fukuoka2.jpg"],
        },
        "도쿄": {
            "places": ["디즈니랜드", "시부야"],
            "type": "도시",
            "images": ["tokyo1.jpg", "tokyo2.jpg"],
        },
    }
    categories = ["가족 여행", "커플 여행", "혼자", "비즈니스", "저예산", "럭셔리"]
    return render_template(
        "destinations.html", data=data, categories=categories, traveler_type=traveler_type
    )


@app.route("/place/<int:place_id>")
def place_detail(place_id):
    places_data = {
        1: {
            "name": "서울",
            "summary": "역사와 현대가 공존하는 도시",
            "tags": ["추천", "인기", "가족여행"],
            "images": ["seoul1.jpg", "seoul2.jpg", "seoul3.jpg"],
        },
        2: {
            "name": "제주",
            "summary": "바다와 자연이 아름다운 섬",
            "tags": ["추천", "자연", "힐링"],
            "images": ["jeju1.jpg", "jeju2.jpg", "jeju3.jpg"],
        },
        3: {
            "name": "부산",
            "summary": "해운대와 광안리의 해변 도시",
            "tags": ["추천", "해변"],
            "images": ["busan1.jpg", "busan2.jpg"],
        },
        4: {
            "name": "강릉",
            "summary": "경포대와 커피거리로 유명",
            "tags": ["추천", "카페"],
            "images": ["gangneung1.jpg", "gangneung2.jpg"],
        },
        5: {
            "name": "후쿠오카",
            "summary": "이치란 라멘과 모츠나베가 유명한 도시",
            "tags": ["추천", "맛집"],
            "images": ["fukuoka1.jpg", "fukuoka2.jpg"],
        },
        6: {
            "name": "도쿄",
            "summary": "도쿄타워 야경과 디즈니랜드",
            "tags": ["추천", "맛집"],
            "images": ["tokyo1.jpg", "tokyo2.jpg"],
        },
    }

    place = places_data.get(place_id)
    if not place:
        return "없는 여행지입니다", 404

    place["id"] = place_id
    return render_template("place_detail.html", place=place)


@app.route("/itinerary/<int:days>")
def legacy_itinerary(days):
    plans = {
        1: ["대표 명소 1곳 + 맛집 1곳"],
        2: ["도시 투어", "바다/힐링 코스"],
        3: ["카페 투어", "맛집 투어", "야경 코스"],
        4: ["테마파크", "액티비티", "도시 산책", "맛집"],
        5: ["힐링", "먹방", "카페", "액티비티", "자유 일정"],
    }
    plan = plans.get(days, [])
    return render_template("itinerary.html", days=days, plan=plan)


@app.route("/booking")
def booking():
    partners = [
        {"name": "Booking.com", "url": "https://www.booking.com"},
        {"name": "Agoda", "url": "https://www.agoda.com"},
        {"name": "Skyscanner", "url": "https://www.skyscanner.com"},
        {"name": "Klook", "url": "https://www.klook.com"},
    ]
    return render_template("booking.html", partners=partners)


@app.route("/magazine")
def magazine():
    posts = [
        {"title": "도쿄 3일 여행 일정", "category": "도시별 모음"},
        {"title": "부산 맛집 BEST 10", "category": "맛집"},
        {"title": "혼자 여행 꿀팁", "category": "여행 팁"},
        {"title": "유럽 카페 투어 추천 도시", "category": "카페 투어"},
    ]
    return render_template("magazine.html", posts=posts)


@app.route("/templates")
def templates_page():
    files = [
        {
            "name": "PDF 여행 일정표 양식",
            "desc": "2박 3일 / 3박 4일 등 일정표를 손으로 채울 수 있는 기본 양식",
            "url": url_for("download_itinerary_template"),
        },
        {
            "name": "여행 짐싸기 체크리스트",
            "desc": "의류, 세면도구, 전자기기, 서류 등 체크박스가 있는 짐 리스트",
            "url": url_for("download_packing_template"),
        },
        {
            "name": "노션 여행 계획 템플릿 안내",
            "desc": "노션에 그대로 옮겨 적을 수 있는 섹션 구성 예시 PDF",
            "url": url_for("download_notion_template"),
        },
        {
            "name": "지도 PIN 템플릿 양식",
            "desc": "출력해서 사용할 수 있는 장소 메모 + PIN 라벨 양식",
            "url": url_for("download_map_pin_template"),
        },
    ]
    return render_template("templates_page.html", files=files)



# ---------------------------------
# CSV 기반 일정 목록
#   /itineraries
# ---------------------------------
@app.route("/itineraries")
def list_itineraries():
    q_text = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "").strip().lower()
    audience = request.args.get("audience", "").strip().lower()

    filtered = []
    for it in ALL_ITINERARIES:
        if category and category not in (it.category or "").lower():
            continue
        if audience and audience not in (it.audience or "").lower():
            continue

        if q_text:
            text = (it.title or "") + " "
            for d in it.days:
                for act in d.get("activities", []):
                    text += " " + act
            if q_text not in text.lower():
                continue

        filtered.append(it)

    return render_template(
        "itineraries.html",
        items=filtered,
        q_text=q_text,
        category=category,
        audience=audience,
    )


# ---------------------------------
# 일정 상세 + 지도용 키 전달
#   /detail/<id>
# ---------------------------------
@app.route("/detail/<int:it_id>")
def detail(it_id):
    it = get_itinerary_or_404(it_id)
    days = it.days

    return render_template(
        "itinerary_detail.html",
        it=it,
        days=days,
        google_api_key=GOOGLE_MAPS_API_KEY,
    )

# ---------------------------------
# 프로필 JSON 저장 기능
# ---------------------------------

PROFILE_FILE = os.path.join(BASE_DIR, "profiles.json")

def load_profiles():
    if not os.path.exists(PROFILE_FILE):
        return []
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_profile(data):
    profiles = load_profiles()
    profiles.append(data)
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)


# ---------------------------------
# 프로필 작성 페이지 (POST 저장 가능)
# ---------------------------------
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if request.method == "POST":
        name = request.form.get("name")
        age = request.form.get("age")
        style = request.form.get("style")
        bio = request.form.get("bio")

        save_profile({
            "name": name,
            "age": age,
            "style": style,
            "bio": bio
        })

        flash("프로필이 저장되었습니다!")
        return redirect(url_for("profiles_list"))

    return render_template("profile.html")

# ---------------------------------
# 저장된 프로필 목록 페이지
# ---------------------------------
@app.route("/profiles")
def profiles_list():
    profiles = load_profiles()
    return render_template("profiles_list.html", profiles=profiles)


# ---------------------------------
# CSV 업로드 (여러 파일 계속 추가)
#   /upload_csv
# ---------------------------------
@app.route("/upload_csv", methods=["GET", "POST"])
def upload_csv():
    if request.method == "POST":
        f = request.files.get("file") or request.files.get("csv_file")
        if not f:
            flash("CSV 파일을 선택하세요.")
            return redirect(request.url)

        filename = secure_filename(f.filename)
        if not filename.lower().endswith(".csv"):
            flash("CSV 파일만 업로드할 수 있습니다.")
            return redirect(request.url)

        save_path = os.path.join(DATA_DIR, filename)
        try:
            f.save(save_path)
        except Exception as e:
            flash("파일 저장 실패: " + str(e))
            return redirect(request.url)

        # 새로 저장된 CSV 포함해서 전체 다시 로드
        load_all_itineraries()
        flash(f"{filename} 업로드 완료! 일정 목록에 반영되었습니다.")
        return redirect(url_for("list_itineraries"))

    return render_template("upload_csv.html")


# ---------------------------------
# AI 사용: 현재는 안내만 (에러 방지)
#   /customize/<id>
# ---------------------------------
@app.route("/customize/<int:it_id>", methods=["POST"])
def customize(it_id):
    # CSV 기반에서는 persistent하게 저장하기 까다롭고,
    # OpenAI 요금/쿼터 문제도 있어서 일단 안내만 띄우도록 할게.
    flash("현재 AI 일정 수정 기능은 잠시 비활성화되어 있습니다. (CSV 기반 버전)")
    return redirect(url_for("detail", it_id=it_id))


# ---------------------------------
# 일정 PDF 다운로드
#   /itinerary/<id>/pdf
# ---------------------------------
@app.route("/itinerary/<int:it_id>/pdf")
def pdf_download(it_id):
    it = get_itinerary_or_404(it_id)
    days = it.days

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, it.title or "여행 일정")
    y -= 30
    pdf.setFont("Helvetica", 11)

    for day in days:
        if y < 80:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 11)

        pdf.drawString(50, y, f"Day {day.get('day')}")
        y -= 20

        for act in day.get("activities", []):
            if y < 60:
                pdf.showPage()
                y = height - 50
                pdf.setFont("Helvetica", 11)
            pdf.drawString(70, y, f"- {act}")
            y -= 18

        y -= 10

    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    filename = f"itinerary_{it.id}.pdf"
    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf",
    )


# ---------------------------------
# static files
# ---------------------------------
@app.route("/static/<path:filename>")
def custom_static(filename):
    return send_from_directory("static", filename)


# ---------------------------------
# 템플릿 PDF 생성 라우트
# ---------------------------------

@app.route("/templates/itinerary")
def download_itinerary_template():
    """여행 일정표 양식 PDF 생성"""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 40
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "여행 일정표 양식")
    y -= 30

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, y, "여행 이름: _______________________________")
    y -= 20
    pdf.drawString(50, y, "여행 기간: ______년 __월 __일  ~  ______년 __월 __일")
    y -= 30

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, "Day")
    pdf.drawString(90, y, "시간")
    pdf.drawString(160, y, "일정 / 장소")
    pdf.drawString(380, y, "메모")
    y -= 15
    pdf.line(45, y, width - 45, y)
    y -= 10

    pdf.setFont("Helvetica", 10)
    for day in range(1, 6):
        pdf.drawString(50, y, f"Day {day}")
        y -= 15
        for _ in range(4):
            pdf.drawString(90, y, "__________")
            pdf.drawString(160, y, "_____________________________________________")
            pdf.drawString(380, y, "________________")
            y -= 15
        y -= 10
        if y < 80:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 10)

    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="여행_일정표_양식.pdf",
        mimetype="application/pdf",
    )


@app.route("/templates/packing")
def download_packing_template():
    """여행 짐싸기 체크리스트 PDF 생성"""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 40
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "여행 짐싸기 체크리스트")
    y -= 30

    pdf.setFont("Helvetica", 11)
    sections = [
        ("👕 의류", ["상의", "하의", "속옷/양말", "잠옷", "외투", "신발"]),
        ("🧴 세면/위생용품", ["칫솔/치약", "세안제", "샴푸/린스", "바디워시", "수건", "화장품"]),
        ("📱 전자기기", ["휴대폰", "충전기", "보조배터리", "노트북/태블릿", "멀티어댑터"]),
        ("📄 서류/기타", ["여권", "신분증", "티켓/예약확인서", "현금/카드", "필기도구", "기타"]),
    ]

    for title, items in sections:
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(50, y, title)
        y -= 18
        pdf.setFont("Helvetica", 11)
        for item in items:
            pdf.drawString(60, y, f"☐ {item}")
            y -= 16
        y -= 10
        if y < 80:
            pdf.showPage()
            y = height - 50

    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="여행_짐싸기_체크리스트.pdf",
        mimetype="application/pdf",
    )


@app.route("/templates/notion")
def download_notion_template():
    """노션 여행 계획 템플릿 구성 예시 PDF"""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 40
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "노션 여행 계획 템플릿 구성 예시")
    y -= 30

    pdf.setFont("Helvetica", 11)
    lines = [
        "아래 섹션 제목을 노션 페이지에 그대로 만들어서 사용해 보세요.",
        "",
        "1. 기본 정보",
        "   - 여행 이름",
        "   - 여행 기간",
        "   - 동행 인원 / 연락처",
        "",
        "2. 전체 일정 개요 (Day 1 ~ Day N)",
        "   - Day 1 : 주요 이동 / 숙소 / 핵심 일정",
        "   - Day 2 : ...",
        "",
        "3. 상세 일정 (각 Day별 페이지 or 테이블)",
        "   - 시간 / 장소 / 예약 정보 / 메모",
        "",
        "4. 체크리스트",
        "   - 짐싸기 체크리스트",
        "   - 해야 할 일 (환전, 유심, 교통패스 등)",
        "",
        "5. 예산 관리",
        "   - 항공 / 숙소 / 식비 / 교통 / 관광 / 쇼핑",
        "",
        "6. 참고 링크",
        "   - 맛집 블로그 / 지도 링크 / 예약 페이지",
    ]

    for line in lines:
        pdf.drawString(50, y, line)
        y -= 16
        if y < 80:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 11)

    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="노션_여행_계획_템플릿_구성.pdf",
        mimetype="application/pdf",
    )


@app.route("/templates/map-pin")
def download_map_pin_template():
    """지도 PIN 템플릿 양식 PDF"""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 40
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, "지도 PIN 템플릿 양식")
    y -= 25
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, y, "여행 지도에 붙일 PIN 라벨로 사용할 수 있는 양식입니다.")
    y -= 25

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "PIN 라벨")
    y -= 18
    pdf.setFont("Helvetica", 11)

    for i in range(10):
        pdf.rect(50, y - 35, width - 100, 30)
        pdf.drawString(60, y - 15, "장소명: __________________________")
        pdf.drawString(300, y - 15, "메모: ____________________")
        y -= 40
        if y < 80:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 11)

    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="지도_PIN_템플릿.pdf",
        mimetype="application/pdf",
    )

# ---------------------------------
# 실행
# ---------------------------------
if __name__ == "__main__":
    app.run(debug=True)