from flask_sqlalchemy import SQLAlchemy
import json

# SQLAlchemy 객체 생성
db = SQLAlchemy()

# -----------------------------
# 1) 일정(Itinerary) 모델 정의
# -----------------------------
class Itinerary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)       # 일정 제목
    category = db.Column(db.String(100))                    # 카테고리(가족, 커플, 친구 등)
    audience = db.Column(db.String(100))                    # 추천 대상
    days_json = db.Column(db.Text, nullable=False)          # DAY별 일정(문자열 형태의 JSON)

    def get_days(self):
        """days_json 문자열을 실제 리스트로 변환"""
        try:
            return json.loads(self.days_json)
        except:
            return []


# -----------------------------------------------------
# 2) 샘플 일정 데이터를 DB에 자동 생성하는 함수
#   (DB가 비어있을 때 최초 1회만 사용)
# -----------------------------------------------------
def sample_data(db):
    if Itinerary.query.count() > 0:
        return  # 이미 데이터 있음 → 추가 X

    sample = Itinerary(
        title="도쿄 2박 3일 기본 코스",
        category="도시 여행",
        audience="전체",
        days_json=json.dumps([
            {"day": 1, "activities": ["신주쿠 도착", "점심: 이치란 라멘", "가부키초 구경"]},
            {"day": 2, "activities": ["츠키지 시장", "긴자 산책", "시부야 야경"]},
            {"day": 3, "activities": ["아사쿠사 센소지", "공항 이동"]}
        ], ensure_ascii=False)
    )

    db.session.add(sample)
    db.session.commit()
