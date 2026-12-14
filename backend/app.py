from flask import Flask, render_template, request, jsonify, session, redirect
from flask_cors import CORS
from dotenv import load_dotenv
from openai import OpenAI
from werkzeug.security import generate_password_hash, check_password_hash

from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
    options_to_json,
    base64url_to_bytes
)

from webauthn.helpers.structs import (
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement
)

from PIL import Image
from pillow_heif import register_heif_opener

register_heif_opener()

import sqlite3
import os
import json
import base64
import requests
from datetime import datetime, timedelta
import secrets
import base64
import uuid

# ======================
# ENV
# ======================

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

SERVER_API_KEY = os.getenv("SERVER_API_KEY", "dev-key")

# ======================
# Flask
# ======================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
FRONTEND_DIR = os.path.join(PROJECT_DIR, "frontend")

app = Flask(
    __name__,
    template_folder=os.path.join(FRONTEND_DIR, "templates"),
    static_folder=os.path.join(FRONTEND_DIR, "static"),
    static_url_path="/static"
)

app.secret_key = "algomeokja-secret-key"

passkey_challenges = {}

CORS(app)

DB_PATH = os.path.join(BASE_DIR, "fridge.db")
print("실제 DB 경로:", DB_PATH)

# ======================
# DB
# ======================


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    
    # ======================
    # users 테이블
    # ======================

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            nickname TEXT,
            age_group TEXT,
            height REAL,
            weight REAL,
            activity_level TEXT,
            meal_count INTEGER,
            cooking_time INTEGER,
            cooking_appliances TEXT,
            dietary_restrictions TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # 기존 users 테이블에 새 컬럼 추가
    user_columns = conn.execute("""
        PRAGMA table_info(users)
    """).fetchall()

    user_column_names = [column["name"] for column in user_columns]

    if "favorite_food" not in user_column_names:
        conn.execute("""
            ALTER TABLE users
            ADD COLUMN favorite_food TEXT
        """)

    if "spicy_level" not in user_column_names:
        conn.execute("""
            ALTER TABLE users
            ADD COLUMN spicy_level TEXT
        """)
        
    if "pin_hash" not in user_column_names:
        conn.execute("""
            ALTER TABLE users
            ADD COLUMN pin_hash TEXT
        """)

    # 기존 테이블 확인
    table_exists = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        AND name='ingredient'
    """).fetchone()

    if not table_exists:
        conn.execute("""
            CREATE TABLE ingredient (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                expiration_date TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

    else:
        columns = conn.execute(
            "PRAGMA table_info(ingredient)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        # 예전 DB에는 created_at이 없기 때문에
        # 기존 데이터를 유지하면서 새로운 구조로 변경
        if "created_at" not in column_names:

            conn.execute("""
                ALTER TABLE ingredient
                RENAME TO ingredient_old
            """)

            conn.execute("""
                CREATE TABLE ingredient (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    expiration_date TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)

            old_rows = conn.execute("""
                SELECT id, name, expiration_date
                FROM ingredient_old
            """).fetchall()

            now = datetime.now().isoformat()

            for row in old_rows:
                conn.execute("""
                    INSERT INTO ingredient
                    (id, name, expiration_date, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    row["id"],
                    row["name"],
                    row["expiration_date"] or "",
                    now
                ))

            conn.execute("DROP TABLE ingredient_old")

    conn.commit()
    conn.close()


init_db()

# ======================
# 날짜 계산
# ======================


def days_left(expiration_date):

    if not expiration_date:
        return None

    try:
        today = datetime.now().date()

        expiration = datetime.strptime(
            expiration_date,
            "%Y-%m-%d"
        ).date()

        return (expiration - today).days

    except Exception:
        return None


def get_status(days):

    if days is None:
        return "unknown"

    if days < 0:
        return "expired"

    if days <= 3:
        return "urgent"

    if days <= 7:
        return "warning"

    return "fresh"

# ======================
# recipes.json
# ======================


def load_recipes():

    path = os.path.join(
        BASE_DIR,
        "recipes_all.json"
    )

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)

# ======================
# 외부 레시피 저장
# ======================


def save_external_recipes(recipes):

    path = os.path.join(
        BASE_DIR,
        "recipes_external.json"
    )

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            recipes,
            f,
            ensure_ascii=False,
            indent=2
        )

    print(
        f"외부 레시피 {len(recipes)}개 저장 완료"
    )

# ======================
# TheMealDB 재료 → 한국어
# ======================


INGREDIENT_KO = {

    # =========================
    # 계란 / 유제품
    # =========================

    "egg": "계란",
    "eggs": "계란",
    "egg yolk": "계란",
    "egg yolks": "계란",

    "milk": "우유",

    "cheese": "치즈",
    "cheddar": "치즈",
    "cheddar cheese": "치즈",
    "mozzarella": "치즈",
    "mozzarella cheese": "치즈",

    "yogurt": "요거트",
    "natural yoghurt": "요거트",
    "yoghurt": "요거트",

    "butter": "버터",

    "cream": "생크림",
    "heavy cream": "생크림",
    "whipping cream": "생크림",

    # =========================
    # 닭고기
    # =========================

    "chicken": "닭",
    "chicken breast": "닭",
    "chicken breasts": "닭",
    "chicken thigh": "닭",
    "chicken thighs": "닭",
    "chicken leg": "닭",
    "chicken legs": "닭",
    "chicken wing": "닭",
    "chicken wings": "닭",

    # =========================
    # 소고기
    # =========================

    "beef": "소고기",
    "ground beef": "소고기",
    "minced beef": "소고기",
    "beef mince": "소고기",
    "mixed beef cuts": "소고기",
    "beef steak": "소고기",
    "steak": "소고기",

    # =========================
    # 돼지고기
    # =========================

    "pork": "돼지고기",
    "pork tenderloin": "돼지고기",
    "minced pork": "돼지고기",
    "ground pork": "돼지고기",

    # =========================
    # 해산물
    # =========================

    "salmon": "연어",
    "smoked salmon": "연어",

    "tuna": "참치",

    "prawn": "새우",
    "prawns": "새우",
    "shrimp": "새우",
    "shrimps": "새우",

    "fish": "생선",
    "cod": "생선",

    "squid": "오징어",

    "octopus": "문어",

    "mussel": "홍합",
    "mussels": "홍합",

    "clam": "조개",
    "clams": "조개",

    # =========================
    # 채소
    # =========================

    "tomato": "토마토",
    "tomatoes": "토마토",
    "cherry tomato": "토마토",
    "cherry tomatoes": "토마토",

    "onion": "양파",
    "onions": "양파",
    "red onion": "양파",

    "garlic": "마늘",
    "garlic clove": "마늘",
    "garlic cloves": "마늘",

    "ginger": "생강",

    "carrot": "당근",
    "carrots": "당근",

    "potato": "감자",
    "potatoes": "감자",

    "sweet potato": "고구마",
    "sweet potatoes": "고구마",

    "cucumber": "오이",
    "cucumbers": "오이",

    "broccoli": "브로콜리",

    "cabbage": "양배추",

    "mushroom": "버섯",
    "mushrooms": "버섯",

    "spinach": "시금치",

    "pumpkin": "호박",
    "zucchini": "호박",

    "corn": "옥수수",
    "sweetcorn": "옥수수",
    "sweet corn": "옥수수",

    "bean sprouts": "콩나물",

    "bean": "콩",
    "beans": "콩",

    "pea": "완두콩",
    "peas": "완두콩",

    "lettuce": "상추",

    # =========================
    # 고추
    # =========================

    "chili": "고추",
    "chilli": "고추",
    "green chili": "고추",
    "green chilli": "고추",
    "red chili": "고추",
    "red chilli": "고추",

    # =========================
    # 파프리카 / 피망
    # =========================

    "bell pepper": "파프리카",
    "bell peppers": "파프리카",
    "red pepper": "파프리카",
    "green pepper": "파프리카",
    "yellow pepper": "파프리카",
    "romano pepper": "파프리카",

    # =========================
    # 파
    # =========================

    "spring onion": "파",
    "spring onions": "파",
    "green onion": "파",
    "green onions": "파",
    "scallion": "파",
    "scallions": "파",

    # =========================
    # 과일
    # =========================

    "apple": "사과",
    "apples": "사과",

    "banana": "바나나",
    "bananas": "바나나",

    "strawberry": "딸기",
    "strawberries": "딸기",

    "lemon": "레몬",
    "lemons": "레몬",

    "orange": "오렌지",
    "oranges": "오렌지",

    "pear": "배",
    "pears": "배",

    "pineapple": "파인애플",
    "pineapples": "파인애플",

    "grape": "포도",
    "grapes": "포도",

    "peach": "복숭아",
    "peaches": "복숭아",

    "kiwi": "키위",
    "kiwis": "키위",

    "watermelon": "수박",

    "melon": "멜론",
    "melons": "멜론",

    "lime": "라임",

    # =========================
    # 곡물 / 밥 / 면
    # =========================

    "rice": "밥",
    "sushi rice": "밥",
    "cooked rice": "밥",

    "noodles": "면",

    "udon": "우동",

    "pasta": "파스타",
    "spaghetti": "파스타",

    "flour": "밀가루",

    # =========================
    # 빵
    # =========================

    "bread": "식빵",
    "white bread": "식빵",
    "baguette": "바게트",

    # =========================
    # 두부 / 콩
    # =========================

    "tofu": "두부",
    "silken tofu": "순두부",

    # =========================
    # 햄 / 소시지
    # =========================

    "ham": "햄",

    "sausage": "소시지",
    "sausages": "소시지",

    # =========================
    # 김 / 김치 / 해조류
    # =========================

    "nori": "김",

    "kimchi": "김치",

    "seaweed": "미역",

    # =========================
    # 장류 / 소스
    # =========================

    "soy bean paste": "된장",
    "soybean paste": "된장",

    "soy sauce": "간장",

    "gochujang": "고추장",

    "ketchup": "케첩",

    "mayonnaise": "마요네즈",

    "vinegar": "식초",

    # =========================
    # 조미료
    # =========================

    "salt": "소금",

    "sugar": "설탕",

    "black pepper": "후추",
    "ground black pepper": "후추",

    # =========================
    # 기름
    # =========================

    "oil": "식용유",
    "vegetable oil": "식용유",

    "olive oil": "올리브유",

    "sesame oil": "참기름",

    "perilla oil": "들기름",

    # =========================
    # 기타
    # =========================

    "lemon juice": "레몬즙",

    "honey": "꿀",

    "water": "물",

    "mint": "민트",
    "dried mint": "민트",

    "paprika powder": "파프리카가루",

    "curry powder": "카레가루",

    "sesame": "참깨",

    "starch": "전분"
}


def translate_ingredient(name):

    if not name:
        return None

    name = name.strip().lower()

    # 정확히 일치하는 경우
    if name in INGREDIENT_KO:
        return INGREDIENT_KO[name]

    # 일부 문자열이 포함된 경우
    for english, korean in INGREDIENT_KO.items():

        if english in name:
            return korean

    return None

# ======================
# TheMealDB 레시피 변환
# ======================


def convert_meal(meal):

    ingredients = []

    for i in range(1, 21):

        ingredient = meal.get(
            f"strIngredient{i}",
            ""
        )

        if not ingredient:
            continue

        ingredient = ingredient.strip()

        if not ingredient:
            continue

        korean = translate_ingredient(
            ingredient
        )

        if korean and korean not in ingredients:
            ingredients.append(korean)

    # 재료가 하나도 한국어로 변환되지 않는 경우
    if not ingredients:
        return None

    return {
        "name": meal.get(
            "strMeal",
            "이름 없음"
        ),

        "ingredients": ingredients,

        "youtube_link": meal.get(
            "strYoutube",
            ""
        ),

        "image": meal.get(
            "strMealThumb",
            ""
        ),

        "category": meal.get(
            "strCategory",
            ""
        ),

        "area": meal.get(
            "strArea",
            ""
        ),

        "instructions": meal.get(
            "strInstructions",
            ""
        )
    }

# ======================
# 처리된 외부 레시피
# ======================


@app.route(
    "/api/recipes/processed",
    methods=["GET"]
)
def get_processed_recipes():

    try:

        base_url = (
            "https://www.themealdb.com/"
            "api/json/v1/1/"
        )

        # ==========================================
        # 카테고리
        # ==========================================

        categories = [
            "Chicken",
            "Beef",
            "Pork",
            "Seafood",
            "Vegetarian",
            "Pasta",
            "Dessert",
            "Breakfast",
            "Side",
            "Miscellaneous"
        ]

        all_meals = {}

        # ==========================================
        # 카테고리마다 10개씩 가져오기
        # ==========================================

        for category in categories:

            print(
                f"[레시피 수집] {category} 시작..."
            )

            url = (
                base_url
                +"filter.php?c="
                +category
            )

            response = requests.get(
                url,
                timeout=10
            )

            response.raise_for_status()

            data = response.json()

            meals = data.get(
                "meals"
            ) or []

            # 최대 10개만 사용
            meals = meals[:10]

            # ======================================
            # 상세 정보 가져오기
            # ======================================

            for meal in meals:

                meal_id = meal.get(
                    "idMeal"
                )

                if not meal_id:
                    continue

                if meal_id in all_meals:
                    continue

                detail_url = (
                    base_url
                    +"lookup.php?i="
                    +meal_id
                )

                detail_response = requests.get(
                    detail_url,
                    timeout=10
                )

                detail_response.raise_for_status()

                detail_data = (
                    detail_response.json()
                )

                detail_meals = (
                    detail_data.get("meals")
                    or []
                )

                if not detail_meals:
                    continue

                all_meals[meal_id] = (
                    detail_meals[0]
                )

            print(
                f"[레시피 수집 완료] "
                f"{category} → {len(meals)}개"
            )

        # ==========================================
        # 우리 앱 형식으로 변환
        # ==========================================

        recipes = []

        for meal in all_meals.values():

            recipe = convert_meal(
                meal
            )

            if recipe:

                recipes.append(
                    recipe
                )

        # ==========================================
        # 이름 기준 중복 제거
        # ==========================================

        unique_recipes = {}

        for recipe in recipes:

            name = recipe.get(
                "name",
                ""
            ).strip().lower()

            if not name:
                continue

            if name not in unique_recipes:

                unique_recipes[name] = recipe

        recipes = list(
            unique_recipes.values()
        )

        # ==========================================
        # 결과
        # ==========================================

        print(
            f"[완료] 총 {len(recipes)}개 레시피"
        )

        # ======================
        # JSON 파일에 저장
        # ======================

        save_external_recipes(
            recipes
        )

        return jsonify({

            "count": len(recipes),

            "recipes": recipes

        })

    except requests.RequestException as e:

        print(
            "TheMealDB API ERROR:",
            e
        )

        return jsonify({

            "error":
                "TheMealDB API 요청 실패",

            "detail":
                str(e)

        }), 500

    except Exception as e:

        print(
            "RECIPE ERROR:",
            e
        )

        return jsonify({

            "error":
                "레시피 처리 중 오류가 발생했습니다.",

            "detail":
                str(e)

        }), 500

# ======================
# 추천 알고리즘
# ======================


def recommend(user_ingredients):

    recipes = load_recipes()

    user_set = set(user_ingredients)

    scored = []

    for recipe in recipes:

        recipe_set = set(
            recipe["ingredients"]
        )

        match = len(
            user_set & recipe_set
        )

        score = match / len(recipe_set)

        if match == 0:
            score = 0.01

        scored.append(
            (score, recipe)
        )

    scored.sort(
        reverse=True,
        key=lambda x: x[0]
    )

    return [
        recipe
        for _, recipe in scored[:5]
    ]

# ======================
# API KEY
# ======================


def check_api_key():

    auth_header = request.headers.get(
        "Authorization"
    )

    if not auth_header:
        return False, "No API key"

    token = auth_header.replace(
        "Bearer ",
        ""
    )

    if token != SERVER_API_KEY:
        return False, "Invalid API key"

    return True, None

# ======================
# IMAGE UPLOAD
# ======================


@app.route("/upload", methods=["POST"])
def upload():

    ok, error = check_api_key()

    if not ok:
        return jsonify({
            "error": error
        }), 401

    if "image" not in request.files:
        return jsonify({
            "error": "no image"
        }), 400

    image = request.files["image"]

    img_bytes = image.read()

    if not img_bytes:
        return jsonify({
            "error": "empty image"
        }), 400

    base64_img = base64.b64encode(
        img_bytes
    ).decode("utf-8")

    try:

        # 오늘 날짜
        today = datetime.now().date()

        # ======================
        # OpenAI Vision
        # ======================

        response = client.responses.create(

            model="gpt-4.1-mini",

            input=[{
                "role": "user",

                "content": [

                    {
                        "type": "input_text",

                        "text": f"""
사진 속 식재료를 찾아주세요.

오늘 날짜는 {today.strftime("%Y-%m-%d")}입니다.

각 식재료에 대해 다음 JSON 형식으로만 반환하세요.

[
  {{
    "name": "파프리카",
    "quantity": 2,
    "expiration_date": "2026-09-10"
    
  }}
]

규칙:
1. 식재료 이름은 한국어로 작성하세요.

2. 같은 종류의 식재료는 색상이나 크기가 달라도
   하나의 대표 이름으로 통일하세요.

3. 예를 들어:
   - 빨간 파프리카 → "파프리카"
   - 노란 파프리카 → "파프리카"
   - 초록 파프리카 → "파프리카"
   - 빨간 사과 → "사과"
   - 초록 사과 → "사과"
   - 큰 토마토 → "토마토"
   - 작은 토마토 → "토마토"

4. 색상은 식재료 이름에 포함하지 마세요.
   예: "빨간 파프리카", "노란 파프리카"라고 하지 말고
   모두 "파프리카"로 작성하세요.

5. 단, 실제로 다른 종류의 식재료는 구분하세요.
   예:
   - 토마토 → "토마토"
   - 방울토마토 → "방울토마토"
   - 양파 → "양파"
   - 대파 → "대파"

6. expiration_date는 오늘({today.strftime("%Y-%m-%d")}) 구매했다고 가정한 예상 유통기한입니다.

7. 일반적인 냉장 보관 기준을 사용하여 예상하세요.

8. 과거 날짜를 절대로 사용하지 마세요.

9. 반드시 오늘 날짜 이후의 날짜만 반환하세요.

10. 식재료마다 적절한 보관 기간을 다르게 적용하세요.

11. 날짜는 반드시 YYYY-MM-DD 형식으로 작성하세요.

12. 사진에서 실제 포장지의 유통기한을 읽을 수 있다면 그 날짜를 우선 사용하세요.

13. 사진에서 식재료를 확실하게 식별할 수 없는 경우
    임의의 식재료를 만들어내지 마세요.

14. 설명하지 말고 JSON 배열만 반환하세요.

15. 사진에 보이는 각 식재료의 개수를 세어
    "quantity"에 정수로 작성하세요.

16. 같은 종류의 식재료가 여러 개 있으면
    개수를 합쳐서 하나의 항목으로 반환하세요.

    예:
    - 사과 3개 → "name": "사과", "quantity": 3
    - 토마토 2개 → "name": "토마토", "quantity": 2

17. 색상이 다른 같은 종류의 식재료는
    하나로 합쳐서 개수를 계산하세요.

    예:
    - 빨간 파프리카 1개
    - 노란 파프리카 2개

    → "name": "파프리카", "quantity": 3

18. 식재료가 하나만 보이면
    "quantity": 1로 반환하세요.

19. quantity는 반드시 1 이상의 정수로 반환하세요.

20. 사진에서 실제로 확인할 수 있는 개수만 세세요.
    보이지 않는 식재료의 개수를 임의로 추정하지 마세요.
"""
                    },

                    {
                        "type": "input_image",

                        "image_url":
                            f"data:image/jpeg;base64,{base64_img}"
                    }

                ]
            }]
        )

        # ======================
        # GPT 응답
        # ======================

        content = response.output_text.strip()

        print("GPT 응답:")
        print(content)

        # ======================
        # JSON 파싱
        # ======================

        try:

            ai_items = json.loads(content)

            if not isinstance(
                ai_items,
                list
            ):
                raise ValueError()

        except Exception:

            ai_items = []

        # ======================
        # DB 저장
        # ======================
        
        if "user_id" not in session:
            return jsonify({
                "error": "로그인이 필요합니다."
            }), 401

        user_id = session["user_id"]

        conn = get_db()

        saved_items = []

        for item in ai_items:

            if not isinstance(
                item,
                dict
            ):
                continue

            name = str(
                item.get("name", "")
            ).strip()

            expiration_date = str(
                item.get(
                    "expiration_date",
                    ""
                )
            ).strip()
            
            try:
                quantity = int(
                    item.get("quantity", 1)
                )
            except (TypeError, ValueError):
                quantity = 1

            if quantity < 1:
                quantity = 1

            if not name:
                continue

            # 같은 이름 + 같은 유통기한이면
            # 중복 저장하지 않음
            existing = conn.execute("""
                SELECT id
                FROM ingredient
                WHERE user_id = ?
                AND name = ?
                AND expiration_date = ?
            """, (
                user_id,
                name,
                expiration_date
            )).fetchone()

            if existing:
                continue

            created_at = datetime.now().isoformat()

            cursor = conn.execute("""
                INSERT INTO ingredient
                (user_id, name, quantity, expiration_date, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                user_id,
                name,
                quantity,
                expiration_date,
                created_at
            ))

            saved_items.append({
                "id": cursor.lastrowid,
                "name": name,
                "quantity": quantity,
                "expiration_date": expiration_date
            })

        conn.commit()
        conn.close()

        return jsonify({
            "ingredients": saved_items
        })

    except Exception as e:

        print("AI ERROR:", e)

        return jsonify({
            "error": "AI processing failed",
            "detail": str(e)
        }), 500

# ==========================================
# 유통기한 사진 분석
# ==========================================

# ==========================================
# 유통기한 사진 분석 API
# ==========================================


@app.route("/api/expiration/analyze", methods=["POST"])
def analyze_expiration():

    try:

        data = request.get_json()

        if not data or not data.get("image"):
            return jsonify({
                "success": False,
                "message": "사진이 없습니다."
            }), 400

        image_data = data["image"]

        # ======================
        # Base64 이미지 분리
        # ======================

        # ======================
        # Base64 이미지 분리 및 JPEG 변환
        # ======================

        import base64
        from io import BytesIO

        if "," in image_data:
            header, base64_img = image_data.split(",", 1)
        else:
            header = "Base64 only"
            base64_img = image_data

        # Base64 데이터를 실제 이미지 파일로 변환
        image_bytes = base64.b64decode(base64_img)

        # HEIC, PNG, JPEG 등 원본 형식으로 이미지 열기
        image = Image.open(BytesIO(image_bytes))

        # OpenAI에서 사용할 수 있도록 JPEG로 실제 변환
        image = image.convert("RGB")

        output = BytesIO()
        image.save(output, format="JPEG", quality=95)

        # 변환된 JPEG를 Base64로 인코딩
        jpeg_base64 = base64.b64encode(
            output.getvalue()
        ).decode("utf-8")

        mime_type = "image/jpeg"

        print("📷 원본 이미지 헤더:", header)
        print("📷 변환된 이미지 형식:", mime_type)
        print("📷 변환된 Base64 길이:", len(jpeg_base64))

        # ======================
        # 현재 날짜
        # ======================

        today = datetime.now().date()

        current_date = today.strftime("%Y-%m-%d")
        current_year = today.strftime("%Y")

        print("📅 현재 날짜:", current_date)

        # ======================
        # OpenAI Vision (수정된 표준 규격 방식)
        # ======================

        prompt_text = f"""
이 사진에서 식품의 유통기한 또는 소비기한 날짜를 찾아주세요.

현재 날짜: {current_date}
현재 연도: {current_year}

사진을 자세히 살펴보고, 포장에 실제로 인쇄된 날짜 중
유통기한 또는 소비기한으로 보이는 날짜를 찾아주세요.

[찾아야 하는 표시]
- 유통기한
- 소비기한
- 까지
- EXP
- EXPIRY
- USE BY
- BEST BEFORE
- BB

또한 위 문구가 바로 옆에 없어도,
포장에 날짜가 유통기한/소비기한으로 명확하게 표시되어 있다면 인식하세요.

[날짜 형식]
다음 형식을 모두 인식하세요.

2026.09.20
2026-09-20
2026/09/20
26.09.20
26-09-20
26/09/20
09.20
09-20
09/20

예:
사진에 "소비기한 2026.09.20"이 있으면 date는 "2026-09-20"
사진에 "2026.09.20까지"가 있으면 date는 "2026-09-20"
사진에 "EXP 2026.09.20"이 있으면 date는 "2026-09-20"

현재 연도가 {current_year}이고 사진에 "09.20"이 유통기한으로 명확하게 표시되어 있다면 "{current_year}-09-20"으로 변환하세요.

[중요]
사진에 숫자가 여러 개 있어도 제품명, 가격, 중량, 바코드, LOT 번호, 제조번호, 영양성분, 전화번호, 주소, 시간 등은 유통기한으로 선택하지 마세요.
제조일자와 유통기한이 둘 다 있다면 유통기한/소비기한 날짜를 선택하세요.
제조일자만 있고 유통기한을 알 수 없다면 found는 false로 하세요.

[사진이 조금 어려운 경우]
사진이 완벽하지 않아도 날짜의 숫자와 위치를 충분히 읽을 수 있다면 가능한 한 실제로 보이는 날짜를 인식하세요.
하지만 날짜를 전혀 읽을 수 없거나 숫자를 추측해야 하는 경우에는 found를 false로 하세요.
절대로 사진에 없는 날짜를 만들어내지 마세요.

[시간]
예: 09.20 21:44 -> 여기서 09.20은 날짜이고 21:44는 시간입니다. 시간을 날짜로 사용하지 마세요.

[반환]
반드시 JSON 하나만 반환하세요.

찾았으면:
{{
    "found": true,
    "date": "YYYY-MM-DD",
    "label": "유통기한 또는 소비기한",
    "confidence": 0.95
}}

찾지 못했으면:
{{
    "found": false,
    "date": "",
    "label": "",
    "confidence": 0
}}

confidence는 0~1 사이입니다.
날짜가 매우 명확하면 0.95 이상, 읽을 수 있지만 조금 불확실하면 0.70~0.90, 확실하지 않으면 0으로 설정하세요.
설명하지 말고 JSON만 반환하세요.
"""

        # client.chat.completions.create로 SDK 정식 규격 호출
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt_text
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{jpeg_base64}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=300
        )

        # ======================
        # GPT 응답
        # ======================

        content = response.choices[0].message.content.strip()

        print("📅 유통기한 GPT 응답:")
        print(content)

        # ======================
        # JSON 파싱
        # ======================

        try:

            result = json.loads(content)

        except Exception as e:

            print(
                "📅 JSON 파싱 오류:",
                e
            )

            return jsonify({
                "success": False,
                "message": "AI 응답을 읽을 수 없습니다."
            }), 500

        # ======================
        # 날짜 찾음
        # ======================

        if result.get("found"):

            date = str(
                result.get("date", "")
            ).strip()

            label = str(
                result.get("label", "")
            ).strip()

            try:

                confidence = float(
                    result.get(
                        "confidence",
                        0
                    )
                )

            except (
                TypeError,
                ValueError
            ):

                confidence = 0

            print("📅 인식된 날짜:", date)
            print("📅 날짜 종류:", label)
            print("📅 신뢰도:", confidence)

            return jsonify({

                "success": True,

                "found": True,

                "date": date,

                "label": label,

                "confidence": confidence

            })

        # ======================
        # 날짜를 찾지 못함
        # ======================

        print(
            "📅 유통기한을 확인하지 못했습니다."
        )

        return jsonify({

            "success": True,

            "found": False,

            "date": "",

            "label": "",

            "confidence": 0,

            "message":
                "사진에서 유통기한을 확인하지 못했습니다."

        })

    except Exception as e:

        print(
            "📅 유통기한 분석 오류:",
            e
        )

        return jsonify({

            "success": False,

            "message":
                "유통기한 분석에 실패했습니다.",

            "detail":
                str(e)

        }), 500

# ==========================================
# AI 먼저 먹을 재료 추천 이유
# ==========================================


@app.route("/api/ingredients/urgent-reason", methods=["POST"])
def urgent_reason():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "입력 데이터가 없습니다."
            }), 400

        ingredients = data.get("ingredients", [])

        if not ingredients:
            return jsonify({
                "reason": "먼저 사용할 재료가 없습니다."
            })

        # AI에게 전달할 재료 정보
        ingredient_text = []

        for ingredient in ingredients:

            name = ingredient.get(
                "name",
                ""
            )

            days = ingredient.get(
                "days_left"
            )

            quantity = ingredient.get(
                "quantity",
                1
            )

            if not name:
                continue

            ingredient_text.append(
                f"- {name}: 유통기한 {days}일 남음, 수량 {quantity}개"
            )

        prompt = f"""
냉장고에서 먼저 먹어야 하는 재료를 사용자에게 추천해주세요.

현재 재료:
{chr(10).join(ingredient_text)}

다음 규칙을 지켜주세요.

1. 유통기한이 가장 적게 남은 재료를 우선적으로 고려하세요.
2. 오늘까지인 재료가 여러 개라면 모두 언급하세요.
3. 왜 먼저 먹어야 하는지 간단하게 설명하세요.
4. 음식물 쓰레기를 줄이는 관점도 포함하세요.
5. 한국어로 자연스럽게 작성하세요.
6. 너무 긴 설명은 하지 마세요.
7. 1~2문장으로 작성하세요.
8. 이모지는 최대 1개만 사용하세요.
9. JSON이나 제목을 사용하지 말고 문장만 반환하세요.
"""

        response = client.responses.create(

            model="gpt-4.1-mini",

            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt
                        }
                    ]
                }
            ]
        )

        reason = response.output_text.strip()

        return jsonify({
            "reason": reason
        })

    except Exception as e:

        print(
            "AI 먼저 먹을 재료 추천 오류:",
            e
        )

        return jsonify({
            "error": "AI 추천을 생성하지 못했습니다.",
            "detail": str(e)
        }), 500

# ======================
# GET INGREDIENTS
# ======================


@app.route(
    "/ingredients",
    methods=["GET"]
)
def get_ingredients():

    conn = get_db()

    rows = conn.execute("""
        SELECT *
        FROM ingredient
        WHERE user_id = ?
        ORDER BY
            CASE
                WHEN expiration_date = '' THEN 1
                ELSE 0
            END,
            expiration_date ASC,
            id DESC
    """, (get_current_user_id(),)).fetchall()

    conn.close()

    # ======================
    # 같은 재료끼리 묶기
    # ======================

    grouped = {}

    for row in rows:

        item = dict(row)

        name = item["name"]

        if name not in grouped:
            grouped[name] = {
                "id": item["id"],
                "ids": [],
                "name": name,
                "quantity": 0,
                "batches": []
            }

        # 전체 재료의 ID
        grouped[name]["ids"].append(item["id"])

        # 전체 수량
        quantity = int(
            item.get("quantity", 1)
        )

        grouped[name]["quantity"] += quantity

        # ======================
        # 구매 기록 저장
        # ======================

        grouped[name]["batches"].append({
            "id": item["id"],
            "quantity": quantity,
            "expiration_date": item["expiration_date"],
            "created_at": item["created_at"]
        })

    # ======================
    # 화면에 보낼 데이터
    # ======================

    result = []

    for item in grouped.values():

        batches = item["batches"]

        # 유통기한이 있는 구매 기록만 찾기
        valid_dates = [
            batch["expiration_date"]
            for batch in batches
            if batch["expiration_date"]
        ]

        # 가장 가까운 유통기한
        if valid_dates:
            expiration_date = min(valid_dates)
        else:
            expiration_date = ""

        # 가장 가까운 유통기한 기준 남은 날짜
        days = days_left(expiration_date)

        result.append({
            "id": item["id"],
            "ids": item["ids"],
            "name": item["name"],
            "quantity": item["quantity"],

            # ⭐ 구매 기록별 정보
            "batches": batches,

            # 가장 임박한 유통기한
            "expiration_date": expiration_date,
            "days_left": days,
            "status": get_status(days)
        })

    return jsonify(result)


@app.route("/ingredients", methods=["POST"])
def add_ingredient():
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "입력 데이터가 없습니다."
            }), 400

        name = str(data.get("name", "")).strip()
        expiration_date = str(
            data.get("expiration_date", "")
        ).strip()

        quantity = int(data.get("quantity", 1))

        # 재료 이름 확인
        if not name:
            return jsonify({
                "error": "재료 이름을 입력해주세요."
            }), 400

        # 유통기한 확인
        if not expiration_date:
            return jsonify({
                "error": "유통기한을 입력해주세요."
            }), 400

        # 수량 확인
        if quantity < 1:
            return jsonify({
                "error": "수량은 1개 이상이어야 합니다."
            }), 400
            
        user_id = get_current_user_id()

        if not user_id:
            return jsonify({
                "error": "로그인이 필요합니다."
            }), 401

        conn = get_db()

        # 입력한 수량만큼 DB에 저장
        for _ in range(quantity):
            conn.execute(
                """
                INSERT INTO ingredient
                (name, expiration_date, created_at, user_id)
                VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    expiration_date,
                    datetime.now().isoformat(),
                    user_id
                )
            )

        conn.commit()
        conn.close()

        return jsonify({
            "message": "재료가 추가되었습니다.",
            "name": name,
            "expiration_date": expiration_date,
            "quantity": quantity
        }), 201

    except ValueError:
        return jsonify({
            "error": "수량은 숫자로 입력해주세요."
        }), 400

    except Exception as e:
        print("재료 추가 오류:", e)

        return jsonify({
            "error": "재료 추가에 실패했습니다.",
            "detail": str(e)
        }), 500

# ======================
# DELETE INGREDIENT
# ======================


@app.route(
    "/ingredients/<int:ingredient_id>",
    methods=["DELETE"]
)
def delete_ingredient(
    ingredient_id
):

    conn = get_db()

    row = conn.execute("""

        SELECT *

        FROM ingredient

        WHERE id = ?

        AND user_id = ?

    """, (

        ingredient_id,
        get_current_user_id(),

    )).fetchone()

    if not row:

        conn.close()

        return jsonify({
            "error": "재료를 찾을 수 없습니다."
        }), 404

    conn.execute("""

        DELETE FROM ingredient

        WHERE id = ?

        AND user_id = ?

    """, (

        ingredient_id,
        get_current_user_id(),

    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "재료가 삭제되었습니다."
    })


@app.route(
    "/ingredients/<int:ingredient_id>/decrease",
    methods=["PATCH"]
)
def decrease_ingredient(ingredient_id):

    user_id = get_current_user_id()

    if not user_id:
        return jsonify({
            "error": "로그인이 필요합니다."
        }), 401

    conn = get_db()

    row = conn.execute("""
        SELECT quantity
        FROM ingredient
        WHERE id = ?
        AND user_id = ?
    """, (
        ingredient_id,
        user_id
    )).fetchone()

    if not row:

        conn.close()

        return jsonify({
            "error": "구매 기록을 찾을 수 없습니다."
        }), 404

    quantity = int(
        row["quantity"]
    )

    # 수량이 1개라면 해당 구매 기록 삭제
    if quantity <= 1:

        conn.execute("""
            DELETE FROM ingredient
            WHERE id = ?
            AND user_id = ?
        """, (
            ingredient_id,
            user_id
        ))

    else:

        conn.execute("""
            UPDATE ingredient
            SET quantity = quantity - 1
            WHERE id = ?
            AND user_id = ?
        """, (
            ingredient_id,
            user_id
        ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "수량이 1개 감소했습니다."
    })


@app.route("/api/recipes/recommend", methods=["GET", "POST"])
def recommend_recipes():
    try:
        user_id = get_current_user_id()
        
        # -------------------------------------
        # GET 요청 시: DB에서 로그인한 사용자의 재료를 직접 조회
        # -------------------------------------
        if request.method == "GET":
            if not user_id:
                return jsonify({"count": 0, "recipes": []})
            
            conn = get_db()
            rows = conn.execute("""
                SELECT name, expiration_date, quantity
                FROM ingredient
                WHERE user_id = ? AND quantity > 0
            """, (user_id,)).fetchall()
            conn.close()
            
            fridge_ingredients = []
            for row in rows:
                days = days_left(row["expiration_date"])
                fridge_ingredients.append({
                    "name": row["name"],
                    "days_left": days,
                    "quantity": row["quantity"]
                })
            
            cuisine = request.args.get("cuisine", "all")
            category = request.args.get("category", "all")

        # -------------------------------------
        # POST 요청 시: body JSON 데이터를 사용
        # -------------------------------------
        else:
            data = request.get_json() or {}
            fridge_ingredients = data.get("ingredients", [])
            cuisine = data.get("cuisine", "all")
            category = data.get("category", "all")

        if not fridge_ingredients:
            return jsonify({
                "count": 0,
                "recipes": []
            })

        # (이하 기존 레시피 추천 및 계산 로직 동일 유지)
        # ...

        # =====================================
        # 2. 한국어 ↔ 영어 재료 매칭
        # =====================================
        ingredient_mapping = {

            # =========================
            # 계란 / 유제품
            # =========================

            "계란": "egg",
            "달걀": "egg",
            "egg": "egg",
            "eggs": "egg",
            "egg yolk": "egg",
            "egg yolks": "egg",

            "우유": "milk",
            "우유류": "milk",
            "milk": "milk",

            "치즈": "cheese",
            "cheese": "cheese",
            "cheddar": "cheese",
            "cheddar cheese": "cheese",
            "mozzarella": "cheese",
            "mozzarella cheese": "cheese",

            "요거트": "yogurt",
            "요구르트": "yogurt",
            "yogurt": "yogurt",
            "yoghurt": "yogurt",
            "natural yoghurt": "yogurt",

            "버터": "butter",
            "butter": "butter",

            "생크림": "cream",
            "크림": "cream",
            "cream": "cream",
            "heavy cream": "cream",
            "whipping cream": "cream",

            # =========================
            # 닭고기
            # =========================

            "닭": "chicken",
            "닭고기": "chicken",
            "닭가슴살": "chicken",
            "닭 가슴살": "chicken",
            "닭다리": "chicken",
            "닭다리살": "chicken",
            "닭 다리살": "chicken",
            "닭날개": "chicken",
            "닭날개살": "chicken",
            "chicken": "chicken",
            "chicken breast": "chicken",
            "chicken breasts": "chicken",
            "chicken thigh": "chicken",
            "chicken thighs": "chicken",
            "chicken leg": "chicken",
            "chicken legs": "chicken",
            "chicken wing": "chicken",
            "chicken wings": "chicken",

            # =========================
            # 소고기
            # =========================

            "소고기": "beef",
            "쇠고기": "beef",
            "불고기용 소고기": "beef",
            "소고기 다짐육": "beef",
            "다진 소고기": "beef",
            "소고기 다진 것": "beef",
            "beef": "beef",
            "ground beef": "beef",
            "minced beef": "beef",
            "beef mince": "beef",
            "mixed beef cuts": "beef",
            "beef steak": "beef",
            "steak": "beef",

            # =========================
            # 돼지고기
            # =========================

            "돼지고기": "pork",
            "돼지 고기": "pork",
            "삼겹살": "pork",
            "돼지 삼겹살": "pork",
            "목살": "pork",
            "돼지목살": "pork",
            "앞다리살": "pork",
            "돼지 앞다리살": "pork",
            "뒷다리살": "pork",
            "돼지 뒷다리살": "pork",
            "돼지고기 다짐육": "pork",
            "다진 돼지고기": "pork",
            "pork": "pork",
            "pork tenderloin": "pork",
            "minced pork": "pork",
            "ground pork": "pork",

            # =========================
            # 생선 / 해산물
            # =========================

            "연어": "salmon",
            "연어살": "salmon",
            "salmon": "salmon",
            "smoked salmon": "salmon",

            "참치": "tuna",
            "참치캔": "tuna",
            "통조림 참치": "tuna",
            "tuna": "tuna",

            "새우": "shrimp",
            "대하": "shrimp",
            "새우살": "shrimp",
            "shrimp": "shrimp",
            "shrimps": "shrimp",
            "prawn": "shrimp",
            "prawns": "shrimp",

            "생선": "fish",
            "fish": "fish",
            "cod": "fish",
            "대구": "fish",

            "오징어": "squid",
            "squid": "squid",

            "문어": "octopus",
            "octopus": "octopus",

            "홍합": "mussel",
            "mussel": "mussel",
            "mussels": "mussel",

            "조개": "clam",
            "clam": "clam",
            "clams": "clam",

            # =========================
            # 토마토
            # =========================

            "토마토": "tomato",
            "방울토마토": "tomato",
            "대추방울토마토": "tomato",
            "tomato": "tomato",
            "tomatoes": "tomato",
            "cherry tomato": "tomato",
            "cherry tomatoes": "tomato",

            # =========================
            # 양파
            # =========================

            "양파": "onion",
            "적양파": "onion",
            "빨간 양파": "onion",
            "red onion": "onion",
            "onion": "onion",
            "onions": "onion",

            # =========================
            # 마늘 / 생강
            # =========================

            "마늘": "garlic",
            "다진 마늘": "garlic",
            "garlic": "garlic",
            "garlic clove": "garlic",
            "garlic cloves": "garlic",

            "생강": "ginger",
            "다진 생강": "ginger",
            "ginger": "ginger",

            # =========================
            # 감자 / 고구마
            # =========================

            "감자": "potato",
            "감자알": "potato",
            "potato": "potato",
            "potatoes": "potato",

            "고구마": "sweet potato",
            "sweet potato": "sweet potato",
            "sweet potatoes": "sweet potato",

            # =========================
            # 채소
            # =========================

            "당근": "carrot",
            "carrot": "carrot",
            "carrots": "carrot",

            "오이": "cucumber",
            "cucumber": "cucumber",
            "cucumbers": "cucumber",

            "양배추": "cabbage",
            "cabbage": "cabbage",

            "상추": "lettuce",
            "lettuce": "lettuce",

            "시금치": "spinach",
            "spinach": "spinach",

            "브로콜리": "broccoli",
            "broccoli": "broccoli",

            "버섯": "mushroom",
            "표고버섯": "mushroom",
            "양송이버섯": "mushroom",
            "느타리버섯": "mushroom",
            "새송이버섯": "mushroom",
            "mushroom": "mushroom",
            "mushrooms": "mushroom",

            "호박": "pumpkin",
            "애호박": "pumpkin",
            "pumpkin": "pumpkin",
            "zucchini": "pumpkin",

            "옥수수": "corn",
            "sweetcorn": "corn",
            "sweet corn": "corn",
            "corn": "corn",

            "콩나물": "bean sprouts",
            "숙주": "bean sprouts",
            "숙주나물": "bean sprouts",
            "bean sprouts": "bean sprouts",

            "콩": "bean",
            "콩류": "bean",
            "bean": "bean",
            "beans": "bean",

            "완두콩": "pea",
            "pea": "pea",
            "peas": "pea",

            "시금치": "spinach",
            "spinach": "spinach",

            # =========================
            # 고추
            # =========================
            # ※ 후추 / 파프리카와 분리

            "고추": "chili",
            "청고추": "chili",
            "홍고추": "chili",
            "청양고추": "chili",
            "풋고추": "chili",
            "매운 고추": "chili",

            "chili": "chili",
            "chilli": "chili",
            "green chili": "chili",
            "green chilli": "chili",
            "red chili": "chili",
            "red chilli": "chili",

            # =========================
            # 파프리카 / 피망
            # =========================

            "파프리카": "bell pepper",
            "빨간 파프리카": "bell pepper",
            "노란 파프리카": "bell pepper",
            "초록 파프리카": "bell pepper",
            "피망": "bell pepper",

            "bell pepper": "bell pepper",
            "bell peppers": "bell pepper",
            "red pepper": "bell pepper",
            "green pepper": "bell pepper",
            "yellow pepper": "bell pepper",
            "romano pepper": "bell pepper",

            # =========================
            # 파
            # =========================

            "파": "spring onion",
            "대파": "spring onion",
            "쪽파": "spring onion",
            "실파": "spring onion",

            "spring onion": "spring onion",
            "spring onions": "spring onion",
            "green onion": "spring onion",
            "green onions": "spring onion",
            "scallion": "spring onion",
            "scallions": "spring onion",

            # =========================
            # 과일
            # =========================

            "사과": "apple",
            "apple": "apple",
            "apples": "apple",

            "바나나": "banana",
            "banana": "banana",
            "bananas": "banana",

            "딸기": "strawberry",
            "strawberry": "strawberry",
            "strawberries": "strawberry",

            "레몬": "lemon",
            "lemon": "lemon",
            "lemons": "lemon",

            "오렌지": "orange",
            "orange": "orange",
            "oranges": "orange",

            "배": "pear",
            "pear": "pear",
            "pears": "pear",

            "파인애플": "pineapple",
            "pineapple": "pineapple",
            "pineapples": "pineapple",

            "포도": "grape",
            "grape": "grape",
            "grapes": "grape",

            "복숭아": "peach",
            "peach": "peach",
            "peaches": "peach",

            "키위": "kiwi",
            "kiwi": "kiwi",
            "kiwis": "kiwi",

            "수박": "watermelon",
            "watermelon": "watermelon",

            "멜론": "melon",
            "melon": "melon",
            "melons": "melon",

            # =========================
            # 쌀 / 면 / 곡물
            # =========================

            "밥": "rice",
            "쌀": "rice",
            "쌀밥": "rice",
            "rice": "rice",
            "sushi rice": "rice",
            "cooked rice": "rice",

            "면": "noodles",
            "라면": "noodles",
            "국수": "noodles",
            "소면": "noodles",
            "중면": "noodles",
            "noodles": "noodles",

            "우동": "udon",
            "udon": "udon",

            "파스타": "pasta",
            "pasta": "pasta",
            "스파게티": "pasta",
            "spaghetti": "pasta",

            "밀가루": "flour",
            "flour": "flour",

            # =========================
            # 빵
            # =========================

            "식빵": "bread",
            "빵": "bread",
            "bread": "bread",
            "white bread": "bread",

            "바게트": "bread",
            "baguette": "bread",

            # =========================
            # 두부 / 콩
            # =========================

            "두부": "tofu",
            "tofu": "tofu",

            "순두부": "silken tofu",
            "연두부": "silken tofu",
            "silken tofu": "silken tofu",

            # =========================
            # 햄 / 소시지
            # =========================

            "햄": "ham",
            "ham": "ham",

            "소시지": "sausage",
            "비엔나소시지": "sausage",
            "sausage": "sausage",
            "sausages": "sausage",

            # =========================
            # 김 / 김치 / 해조류
            # =========================

            "김": "nori",
            "김밥김": "nori",
            "nori": "nori",
            "seaweed": "seaweed",

            "김치": "kimchi",
            "배추김치": "kimchi",
            "kimchi": "kimchi",

            "미역": "seaweed",
            "미역국": "seaweed",
            "seaweed": "seaweed",

            # =========================
            # 장류 / 소스
            # =========================

            "된장": "soy bean paste",
            "된장소스": "soy bean paste",
            "soy bean paste": "soy bean paste",
            "soybean paste": "soy bean paste",

            "간장": "soy sauce",
            "진간장": "soy sauce",
            "양조간장": "soy sauce",
            "soy sauce": "soy sauce",

            "고추장": "gochujang",
            "gochujang": "gochujang",

            "케첩": "ketchup",
            "케찹": "ketchup",
            "ketchup": "ketchup",

            "마요네즈": "mayonnaise",
            "mayonnaise": "mayonnaise",

            "식초": "vinegar",
            "vinegar": "vinegar",

            # =========================
            # 소금 / 설탕 / 후추
            # =========================

            "설탕": "sugar",
            "설탕가루": "sugar",
            "sugar": "sugar",

            "소금": "salt",
            "salt": "salt",

            "후추": "black pepper",
            "후춧가루": "black pepper",
            "후추가루": "black pepper",
            "black pepper": "black pepper",
            "ground black pepper": "black pepper",

            # ※ pepper 단독은 후추로 처리하지 않음
            # ※ 파프리카 / 고추와 충돌 방지

            # =========================
            # 기름
            # =========================

            "식용유": "oil",
            "식용 기름": "oil",
            "oil": "oil",
            "vegetable oil": "oil",

            "올리브유": "olive oil",
            "올리브 오일": "olive oil",
            "olive oil": "olive oil",

            "참기름": "sesame oil",
            "sesame oil": "sesame oil",

            "들기름": "perilla oil",
            "perilla oil": "perilla oil",

            # =========================
            # 기타 자주 사용되는 재료
            # =========================

            "레몬즙": "lemon juice",
            "lemon juice": "lemon juice",

            "라임": "lime",
            "lime": "lime",

            "꿀": "honey",
            "honey": "honey",

            "물": "water",
            "water": "water",

            "민트": "mint",
            "dried mint": "mint",
            "mint": "mint",

            "파프리카가루": "paprika powder",
            "파프리카 파우더": "paprika powder",
            "paprika": "paprika powder",
            "paprika powder": "paprika powder",

            "카레가루": "curry powder",
            "카레": "curry powder",
            "curry powder": "curry powder",

            "참깨": "sesame",
            "깨": "sesame",
            "sesame": "sesame",

            "전분": "starch",
            "감자전분": "starch",
            "옥수수전분": "starch",
            "cornstarch": "starch",
            "starch": "starch",
            
            # =========================
            # 외국식 허브 / 향신료
            # =========================
            "고수": "coriander",
            "고수잎": "coriander",
            "coriander": "coriander",
            "fresh coriander": "coriander",
            "coriander leaves": "coriander",
            "cilantro": "coriander",
            "cilantro leaves": "coriander",

            "파슬리": "parsley",
            "parsley": "parsley",
            "fresh parsley": "parsley",
            "dried parsley": "parsley",

            "바질": "basil",
            "basil": "basil",
            "fresh basil": "basil",
            "dried basil": "basil",

            "오레가노": "oregano",
            "oregano": "oregano",
            "dried oregano": "oregano",

            "타임": "thyme",
            "thyme": "thyme",
            "fresh thyme": "thyme",
            "dried thyme": "thyme",

            "로즈마리": "rosemary",
            "rosemary": "rosemary",
            "fresh rosemary": "rosemary",
            "dried rosemary": "rosemary",

            "세이지": "sage",
            "sage": "sage",

            "딜": "dill",
            "dill": "dill",

            "차이브": "chives",
            "chives": "chives",

            "월계수잎": "bay leaf",
            "월계수잎": "bay leaf",
            "bay leaf": "bay leaf",
            "bay leaves": "bay leaf",

            "큐민": "cumin",
            "큐민씨": "cumin",
            "cumin": "cumin",
            "cumin seeds": "cumin",
            "ground cumin": "cumin",

            "카다멈": "cardamom",
            "cardamom": "cardamom",
            "cardamom pods": "cardamom",
            "ground cardamom": "cardamom",

            "강황": "turmeric",
            "강황가루": "turmeric",
            "turmeric": "turmeric",
            "turmeric powder": "turmeric",

            "카이엔페퍼": "cayenne pepper",
            "cayenne pepper": "cayenne pepper",
            "cayenne": "cayenne pepper",

            "계피": "cinnamon",
            "cinnamon": "cinnamon",
            "cinnamon stick": "cinnamon",
            "cinnamon sticks": "cinnamon",

            "육두구": "nutmeg",
            "nutmeg": "nutmeg",
            "ground nutmeg": "nutmeg",

            "정향": "cloves",
            "clove": "cloves",
            "cloves": "cloves",

            # =========================
            # 외국식 소스 / 식초
            # =========================

            "액젓": "fish sauce",
            "fish sauce": "fish sauce",

            "굴소스": "oyster sauce",
            "oyster sauce": "oyster sauce",

            "호이신 소스": "hoisin sauce",
            "hoisin sauce": "hoisin sauce",

            "데리야끼 소스": "teriyaki sauce",
            "teriyaki sauce": "teriyaki sauce",

            "우스터소스": "worcestershire sauce",
            "worcestershire sauce": "worcestershire sauce",

            "핫소스": "hot sauce",
            "hot sauce": "hot sauce",

            "칠리소스": "chili sauce",
            "chili sauce": "chili sauce",

            "스위트 칠리소스": "sweet chili sauce",
            "sweet chili sauce": "sweet chili sauce",

            "스리라차": "sriracha",
            "sriracha": "sriracha",

            "토마토소스": "tomato sauce",
            "tomato sauce": "tomato sauce",

            "토마토 페이스트": "tomato paste",
            "tomato paste": "tomato paste",

            "페스토": "pesto",
            "pesto": "pesto",
            "pesto sauce": "pesto",

            "머스터드": "mustard",
            "mustard": "mustard",

            "디종 머스터드": "dijon mustard",
            "dijon mustard": "dijon mustard",

            "쌀식초": "rice vinegar",
            "rice vinegar": "rice vinegar",

            "발사믹 식초": "balsamic vinegar",
            "balsamic vinegar": "balsamic vinegar",

            "사과식초": "apple cider vinegar",
            "apple cider vinegar": "apple cider vinegar",

            "레드와인 식초": "red wine vinegar",
            "red wine vinegar": "red wine vinegar",

            "화이트와인 식초": "white wine vinegar",
            "white wine vinegar": "white wine vinegar",

            # =========================
            # 외국식 밀가루 / 면
            # =========================

            "밀가루": "flour",
            "plain flour": "flour",
            "plain flower": "flour",
            "all purpose flour": "flour",
            "all-purpose flour": "flour",
            "중력분": "flour",

            "강력분": "bread flour",
            "bread flour": "bread flour",

            "박력분": "cake flour",
            "cake flour": "cake flour",

            "통밀가루": "whole wheat flour",
            "whole wheat flour": "whole wheat flour",
            "wholemeal flour": "whole wheat flour",

            "쌀가루": "rice flour",
            "rice flour": "rice flour",

            "옥수수가루": "corn flour",
            "corn flour": "corn flour",
            "cornmeal": "corn flour",

            "쌀국수": "rice noodles",
            "rice noodles": "rice noodles",
            "rice vermicelli": "rice noodles",

            "계란면": "egg noodles",
            "egg noodles": "egg noodles",

            "쿠스쿠스": "couscous",
            "couscous": "couscous",

            # =========================
            # 외국식 빵
            # =========================

            "피타빵": "pita bread",
            "pita bread": "pita bread",
            "pita": "pita bread",

            "난": "naan",
            "naan": "naan",
            "naan bread": "naan",

            "토르티야": "tortilla",
            "tortilla": "tortilla",
            "tortilla wrap": "tortilla",

            "플랫브레드": "flatbread",
            "flatbread": "flatbread",

            "치아바타": "ciabatta",
            "ciabatta": "ciabatta",

            "사워도우": "sourdough",
            "sourdough": "sourdough",

            "빵가루": "breadcrumbs",
            "breadcrumbs": "breadcrumbs",
            "bread crumbs": "breadcrumbs",
            "panko": "breadcrumbs",

            # =========================
            # 외국식 유제품
            # =========================

            "그릭요거트": "greek yogurt",
            "greek yogurt": "greek yogurt",
            "greek yoghurt": "greek yogurt",

            "플레인 요거트": "plain yogurt",
            "plain yogurt": "plain yogurt",
            "plain yoghurt": "plain yogurt",

            "사워크림": "sour cream",
            "sour cream": "sour cream",

            "크림치즈": "cream cheese",
            "cream cheese": "cream cheese",

            "파마산 치즈": "parmesan",
            "parmesan": "parmesan",
            "parmesan cheese": "parmesan",

            "페타치즈": "feta",
            "feta": "feta",
            "feta cheese": "feta",

            # =========================
            # 육수
            # =========================

            "닭육수": "chicken stock",
            "chicken stock": "chicken stock",
            "chikken stock": "chicken stock",
            "chicken broth": "chicken stock",

            "소고기 육수": "beef stock",
            "beef stock": "beef stock",
            "beef broth": "beef stock",

            "채소 육수": "vegetable stock",
            "vegetable stock": "vegetable stock",
            "vegetable broth": "vegetable stock",

            "생선 육수": "fish stock",
            "fish stock": "fish stock",

            # =========================
            # 견과류 / 콩
            # =========================

            "병아리콩": "chickpeas",
            "chickpeas": "chickpeas",
            "chickpea": "chickpeas",

            "렌틸콩": "lentils",
            "lentils": "lentils",

            "강낭콩": "kidney beans",
            "kidney beans": "kidney beans",

            "검은콩": "black beans",
            "black beans": "black beans",

            "땅콩": "peanuts",
            "peanuts": "peanuts",
            "peanut": "peanuts",

            "땅콩버터": "peanut butter",
            "peanut butter": "peanut butter",

            "아몬드": "almonds",
            "almonds": "almonds",
            "almond": "almonds",

            "호두": "walnuts",
            "walnuts": "walnuts",
            "walnut": "walnuts",

            "캐슈넛": "cashews",
            "cashews": "cashews",
            "cashew": "cashews",

            "피스타치오": "pistachios",
            "pistachios": "pistachios",
            "pistachio": "pistachios",

            # =========================
            # 말린 과일
            # =========================

            "건포도": "raisins",
            "raisins": "raisins",
            "raisin": "raisins",
            "sultanas": "raisins",

            "대추야자": "dates",
            "dates": "dates",
            "date": "dates",

            "말린 살구": "dried apricots",
            "dried apricots": "dried apricots",

            "말린 크랜베리": "dried cranberries",
            "dried cranberries": "dried cranberries",

            # =========================
            # 인도 / 중동식
            # =========================

            "가람 마살라": "garam masala",
            "garam masala": "garam masala",

            "탄두리 마살라": "tandoori masala",
            "tandoori masala": "tandoori masala",

            "카브사 향신료": "kabsa spice",
            "kabsa spice": "kabsa spice",
            "kabsa spices": "kabsa spice",
            "kabsa spicy": "kabsa spice",
            "spicy kabsa": "kabsa spice",

            "자타르": "zaatar",
            "zaatar": "zaatar",
            "za'atar": "zaatar",

            "하리사": "harissa",
            "harissa": "harissa",
            "harissa paste": "harissa",

            "타히니": "tahini",
            "tahini": "tahini",
            "tahini paste": "tahini",

            "코코넛밀크": "coconut milk",
            "coconut milk": "coconut milk",

            "코코넛크림": "coconut cream",
            "coconut cream": "coconut cream",

            # =========================
            # 추가 채소
            # =========================

            "가지": "eggplant",
            "eggplant": "eggplant",
            "aubergine": "eggplant",

            "셀러리": "celery",
            "celery": "celery",
            "celery stalk": "celery",
            "celery stalks": "celery",

            "리크": "leek",
            "leek": "leek",
            "leeks": "leek",

            "비트": "beetroot",
            "beetroot": "beetroot",
            "beet": "beetroot",

            "아스파라거스": "asparagus",
            "asparagus": "asparagus",

            "루꼴라": "arugula",
            "arugula": "arugula",
            "rocket": "arugula",

            "그린빈": "green beans",
            "green beans": "green beans",
            "green bean": "green beans",

            # =========================
            # 과일 추가
            # =========================

            "망고": "mango",
            "mango": "mango",
            "mangoes": "mango",

            "아보카도": "avocado",
            "avocado": "avocado",
            "avocados": "avocado",

            "블루베리": "blueberries",
            "blueberries": "blueberries",
            "blueberry": "blueberries",

            "라즈베리": "raspberries",
            "raspberries": "raspberries",
            "raspberry": "raspberries",

            "블랙베리": "blackberries",
            "blackberries": "blackberries",
            "blackberry": "blackberries",

            "코코넛": "coconut",
            "coconut": "coconut",

            "패션프루트": "passion fruit",
            "passion fruit": "passion fruit",

            "석류": "pomegranate",
            "pomegranate": "pomegranate",

            "무화과": "fig",
            "fig": "fig",
            "figs": "fig",

            "살구": "apricot",
            "apricot": "apricot",
            "apricots": "apricot",

            "자두": "plum",
            "plum": "plum",
            "plums": "plum",

            # =========================
            # 베이킹
            # =========================

            "흑설탕": "brown sugar",
            "brown sugar": "brown sugar",

            "슈가파우더": "powdered sugar",
            "powdered sugar": "powdered sugar",
            "icing sugar": "powdered sugar",

            "메이플 시럽": "maple syrup",
            "maple syrup": "maple syrup",

            "바닐라": "vanilla",
            "vanilla": "vanilla",

            "바닐라 익스트랙": "vanilla extract",
            "vanilla extract": "vanilla extract",

            "베이킹파우더": "baking powder",
            "baking powder": "baking powder",

            "베이킹소다": "baking soda",
            "baking soda": "baking soda",

            "이스트": "yeast",
            "yeast": "yeast",
            "dry yeast": "yeast",

            "코코아가루": "cocoa powder",
            "cocoa powder": "cocoa powder",

            "초콜릿": "chocolate",
            "chocolate": "chocolate",
            "다크 초콜릿": "dark chocolate",
            "dark chocolate": "dark chocolate"
        }

        # =====================================
        # 3. 재료 정규화
        # =====================================
        def normalize_ingredient(name):

            name = str(name).strip().lower()

            if name in ingredient_mapping:
                return ingredient_mapping[name]

            return name
        
        # =====================================
        # 영어 재료 → 한국어 표시 이름
        # =====================================

        ingredient_display_ko = {
            
            # =========================
            # 외국식 기본 재료
            # =========================

            # 허브
            "coriander": "고수",
            "fresh coriander": "고수",
            "coriander leaves": "고수잎",
            "cilantro": "고수",
            "cilantro leaves": "고수잎",
            "parsley": "파슬리",
            "fresh parsley": "파슬리",
            "dried parsley": "말린 파슬리",
            "basil": "바질",
            "fresh basil": "바질",
            "dried basil": "말린 바질",
            "oregano": "오레가노",
            "dried oregano": "말린 오레가노",
            "thyme": "타임",
            "fresh thyme": "타임",
            "dried thyme": "말린 타임",
            "rosemary": "로즈마리",
            "fresh rosemary": "로즈마리",
            "dried rosemary": "말린 로즈마리",
            "sage": "세이지",
            "tarragon": "타라곤",
            "dill": "딜",
            "chives": "차이브",
            "bay leaf": "월계수잎",
            "bay leaves": "월계수잎",

            # 향신료
            "cumin": "큐민",
            "cumin seeds": "큐민씨",
            "ground cumin": "큐민가루",
            "coriander seeds": "고수씨",
            "ground coriander": "고수씨가루",
            "cardamom": "카다멈",
            "cardamom pods": "카다멈",
            "ground cardamom": "카다멈가루",
            "cinnamon": "계피",
            "cinnamon stick": "계피스틱",
            "cinnamon sticks": "계피스틱",
            "nutmeg": "육두구",
            "ground nutmeg": "육두구가루",
            "cloves": "정향",
            "clove": "정향",
            "allspice": "올스파이스",
            "star anise": "팔각",
            "anise": "아니스",
            "fennel": "펜넬",
            "fennel seeds": "펜넬씨",
            "mustard seeds": "겨자씨",
            "mustard powder": "겨자가루",
            "saffron": "사프란",
            "turmeric": "강황",
            "turmeric powder": "강황가루",
            "paprika": "파프리카가루",
            "paprika powder": "파프리카가루",
            "smoked paprika": "훈제 파프리카가루",
            "cayenne pepper": "카이엔페퍼",
            "cayenne": "카이엔페퍼",
            "chili powder": "고춧가루",
            "chilli powder": "고춧가루",
            "red pepper flakes": "고춧가루",
            "chili flakes": "고춧가루",
            "chilli flakes": "고춧가루",
            "black pepper": "후추",
            "ground black pepper": "후춧가루",
            "white pepper": "백후추",
            "ground white pepper": "백후춧가루",

            # 소스 / 액체 조미료
            "fish sauce": "액젓",
            "oyster sauce": "굴소스",
            "hoisin sauce": "호이신 소스",
            "teriyaki sauce": "데리야끼 소스",
            "worcestershire sauce": "우스터소스",
            "hot sauce": "핫소스",
            "chili sauce": "칠리소스",
            "sweet chili sauce": "스위트 칠리소스",
            "sriracha": "스리라차 소스",
            "tomato sauce": "토마토소스",
            "tomato paste": "토마토 페이스트",
            "tomato puree": "토마토 퓨레",
            "passata": "토마토 파사타",
            "pesto": "페스토",
            "pesto sauce": "페스토 소스",
            "mustard": "머스터드",
            "dijon mustard": "디종 머스터드",
            "mayonnaise": "마요네즈",
            "ketchup": "케첩",

            # 식초
            "rice vinegar": "쌀식초",
            "white vinegar": "화이트 식초",
            "red wine vinegar": "레드와인 식초",
            "white wine vinegar": "화이트와인 식초",
            "apple cider vinegar": "사과식초",
            "balsamic vinegar": "발사믹 식초",
            "malt vinegar": "맥아 식초",

            # 오일
            "sunflower oil": "해바라기유",
            "canola oil": "카놀라유",
            "rapeseed oil": "유채유",
            "vegetable oil": "식용유",
            "corn oil": "옥수수유",
            "coconut oil": "코코넛오일",
            "avocado oil": "아보카도오일",
            "grapeseed oil": "포도씨유",
            "sesame oil": "참기름",
            "olive oil": "올리브유",
            "extra virgin olive oil": "엑스트라 버진 올리브유",

            # 밀가루 / 곡물
            "plain flour": "밀가루",
            "plain flower": "밀가루",
            "all purpose flour": "중력분",
            "all-purpose flour": "중력분",
            "self raising flour": "베이킹파우더가 들어간 밀가루",
            "self-rising flour": "베이킹파우더가 들어간 밀가루",
            "bread flour": "강력분",
            "cake flour": "박력분",
            "whole wheat flour": "통밀가루",
            "wholemeal flour": "통밀가루",
            "rice flour": "쌀가루",
            "corn flour": "옥수수가루",
            "cornmeal": "옥수수 가루",
            "corn starch": "옥수수전분",
            "cornstarch": "옥수수전분",
            "potato starch": "감자전분",
            "tapioca starch": "타피오카전분",
            "tapioca flour": "타피오카가루",

            # 면
            "rice noodles": "쌀국수",
            "rice vermicelli": "쌀국수",
            "vermicelli": "당면",
            "egg noodles": "계란면",
            "instant noodles": "라면",
            "ramen noodles": "라면",
            "spaghetti": "스파게티",
            "spaghetti noodles": "스파게티",
            "linguine": "링귀네",
            "fettuccine": "페투치네",
            "penne": "펜네",
            "macaroni": "마카로니",
            "lasagne": "라자냐",
            "lasagna": "라자냐",
            "couscous": "쿠스쿠스",

            # 빵
            "pita": "피타빵",
            "pita bread": "피타빵",
            "naan": "난",
            "naan bread": "난",
            "tortilla": "토르티야",
            "tortilla wrap": "토르티야",
            "flatbread": "플랫브레드",
            "baguette": "바게트",
            "ciabatta": "치아바타",
            "sourdough": "사워도우",
            "breadcrumbs": "빵가루",
            "bread crumbs": "빵가루",
            "panko": "빵가루",
            "croutons": "크루통",

            # 유제품
            "greek yogurt": "그릭요거트",
            "greek yoghurt": "그릭요거트",
            "plain yogurt": "플레인 요거트",
            "plain yoghurt": "플레인 요거트",
            "natural yogurt": "플레인 요거트",
            "natural yoghurt": "플레인 요거트",
            "sour cream": "사워크림",
            "double cream": "더블크림",
            "heavy cream": "생크림",
            "whipping cream": "휘핑크림",
            "cream cheese": "크림치즈",
            "parmesan": "파마산 치즈",
            "parmesan cheese": "파마산 치즈",
            "mozzarella": "모짜렐라 치즈",
            "mozzarella cheese": "모짜렐라 치즈",
            "cheddar": "체다치즈",
            "cheddar cheese": "체다치즈",
            "feta": "페타치즈",
            "feta cheese": "페타치즈",

            # 육수
            "chicken stock": "닭육수",
            "chikken stock": "닭육수",
            "chicken broth": "닭육수",
            "beef stock": "소고기 육수",
            "beef broth": "소고기 육수",
            "vegetable stock": "채소 육수",
            "vegetable broth": "채소 육수",
            "fish stock": "생선 육수",

            # 콩 / 견과류
            "chickpeas": "병아리콩",
            "chickpea": "병아리콩",
            "kidney beans": "강낭콩",
            "black beans": "검은콩",
            "white beans": "흰콩",
            "red beans": "팥",
            "lentils": "렌틸콩",
            "green lentils": "녹색 렌틸콩",
            "red lentils": "붉은 렌틸콩",
            "split peas": "완두콩",
            "peanuts": "땅콩",
            "peanut": "땅콩",
            "peanut butter": "땅콩버터",
            "almonds": "아몬드",
            "almond": "아몬드",
            "almond flour": "아몬드가루",
            "cashews": "캐슈넛",
            "cashew": "캐슈넛",
            "walnuts": "호두",
            "walnut": "호두",
            "pistachios": "피스타치오",
            "pistachio": "피스타치오",

            # 말린 과일
            "raisins": "건포도",
            "raisin": "건포도",
            "sultanas": "건포도",
            "dates": "대추야자",
            "date": "대추야자",
            "dried apricots": "말린 살구",
            "dried cranberries": "말린 크랜베리",
            "dried fruit": "말린 과일",

            # 카레 / 인도·중동 재료
            "curry powder": "카레가루",
            "curry paste": "카레 페이스트",
            "garam masala": "가람 마살라",
            "tandoori masala": "탄두리 마살라",
            "kabsa spice": "카브사 향신료",
            "kabsa spices": "카브사 향신료",
            "kabsa spicy": "카브사 향신료",
            "spicy kabsa": "매운 카브사 향신료",
            "za'atar": "자타르",
            "zaatar": "자타르",
            "harissa": "하리사",
            "harissa paste": "하리사 페이스트",
            "tahini": "타히니",
            "tahini paste": "타히니",
            "coconut milk": "코코넛밀크",
            "coconut cream": "코코넛크림",

            # 동남아시아
            "soybean sprouts": "콩나물",
            "bean sprouts": "숙주나물",
            "lime leaves": "라임잎",
            "kaffir lime leaves": "카피르 라임잎",
            "lemongrass": "레몬그라스",
            "galangal": "갈랑갈",
            "thai basil": "태국 바질",
            "thai chili": "태국 고추",

            # 중동 / 지중해
            "hummus": "후무스",
            "pita": "피타빵",
            "olives": "올리브",
            "olive": "올리브",
            "capers": "케이퍼",
            "capers in brine": "소금물에 절인 케이퍼",
            "artichoke": "아티초크",
            "artichokes": "아티초크",
            "sun-dried tomatoes": "말린 토마토",
            "sun dried tomatoes": "말린 토마토",

            # 채소 추가
            "eggplant": "가지",
            "aubergine": "가지",
            "bell pepper": "파프리카",
            "red bell pepper": "빨간 파프리카",
            "green bell pepper": "초록 파프리카",
            "yellow bell pepper": "노란 파프리카",
            "celery": "셀러리",
            "celery stalk": "셀러리",
            "celery stalks": "셀러리",
            "leek": "리크",
            "leeks": "리크",
            "beetroot": "비트",
            "beet": "비트",
            "radish": "무",
            "radishes": "무",
            "turnip": "순무",
            "sweetcorn": "옥수수",
            "green beans": "그린빈",
            "green bean": "그린빈",
            "peas": "완두콩",
            "pea": "완두콩",
            "asparagus": "아스파라거스",
            "artichoke hearts": "아티초크",
            "rocket": "루꼴라",
            "arugula": "루꼴라",

            # 과일 추가
            "mango": "망고",
            "mangoes": "망고",
            "avocado": "아보카도",
            "avocados": "아보카도",
            "blueberries": "블루베리",
            "blueberry": "블루베리",
            "raspberries": "라즈베리",
            "raspberry": "라즈베리",
            "blackberries": "블랙베리",
            "blackberry": "블랙베리",
            "coconut": "코코넛",
            "passion fruit": "패션프루트",
            "pomegranate": "석류",
            "pomegranate seeds": "석류씨",
            "fig": "무화과",
            "figs": "무화과",
            "apricot": "살구",
            "apricots": "살구",
            "plum": "자두",
            "plums": "자두",

            # 당류 / 베이킹
            "brown sugar": "흑설탕",
            "caster sugar": "고운 설탕",
            "icing sugar": "슈가파우더",
            "powdered sugar": "슈가파우더",
            "maple syrup": "메이플 시럽",
            "golden syrup": "골든 시럽",
            "molasses": "당밀",
            "vanilla": "바닐라",
            "vanilla extract": "바닐라 익스트랙",
            "baking powder": "베이킹파우더",
            "baking soda": "베이킹소다",
            "yeast": "이스트",
            "dry yeast": "드라이 이스트",
            "active dry yeast": "드라이 이스트",
            "cocoa powder": "코코아가루",
            "cocoa": "코코아",
            "chocolate": "초콜릿",
            "dark chocolate": "다크 초콜릿",
            "milk chocolate": "밀크 초콜릿",

            # 달걀 관련
            "egg white": "계란 흰자",
            "egg whites": "계란 흰자",
            "egg yolk": "계란 노른자",
            "egg yolks": "계란 노른자",

            # 기타
            "stock cube": "육수 큐브",
            "chicken bouillon": "치킨 부용",
            "beef bouillon": "소고기 부용",
            "vegetable bouillon": "채소 부용",
            "pickles": "피클",
            "pickle": "피클",
            "gherkin": "오이피클",
            "gherkins": "오이피클",
            "coconut flakes": "코코넛 플레이크",
            "sesame seeds": "참깨",
            "sunflower seeds": "해바라기씨",
            "pumpkin seeds": "호박씨",

            # 계란 / 유제품
            "egg": "계란",
            "milk": "우유",
            "cheese": "치즈",
            "yogurt": "요거트",
            "butter": "버터",
            "cream": "생크림",

            # 고기
            "chicken": "닭",
            "beef": "소고기",
            "pork": "돼지고기",

            # 생선 / 해산물
            "salmon": "연어",
            "tuna": "참치",
            "shrimp": "새우",
            "fish": "생선",
            "squid": "오징어",
            "octopus": "문어",
            "mussel": "홍합",
            "clam": "조개",

            # 채소
            "tomato": "토마토",
            "onion": "양파",
            "garlic": "마늘",
            "ginger": "생강",
            "potato": "감자",
            "sweet potato": "고구마",
            "carrot": "당근",
            "cucumber": "오이",
            "cabbage": "양배추",
            "lettuce": "상추",
            "spinach": "시금치",
            "broccoli": "브로콜리",
            "mushroom": "버섯",
            "pumpkin": "호박",
            "corn": "옥수수",
            "bean sprouts": "콩나물",
            "bean": "콩",
            "pea": "완두콩",

            # 고추 / 파프리카
            "chili": "고추",
            "bell pepper": "파프리카",
            "spring onion": "대파",

            # 과일
            "apple": "사과",
            "banana": "바나나",
            "strawberry": "딸기",
            "lemon": "레몬",
            "orange": "오렌지",
            "pear": "배",
            "pineapple": "파인애플",
            "grape": "포도",
            "peach": "복숭아",
            "kiwi": "키위",
            "watermelon": "수박",
            "melon": "멜론",

            # 곡물 / 면
            "rice": "쌀밥",
            "noodles": "면",
            "udon": "우동",
            "pasta": "파스타",
            "flour": "밀가루",

            # 빵
            "bread": "빵",

            # 두부
            "tofu": "두부",
            "silken tofu": "순두부",

            # 가공육
            "ham": "햄",
            "sausage": "소시지",

            # 김 / 김치 / 해조류
            "nori": "김",
            "kimchi": "김치",
            "seaweed": "미역",

            # 소스
            "soy bean paste": "된장",
            "soy sauce": "간장",
            "gochujang": "고추장",
            "ketchup": "케첩",
            "mayonnaise": "마요네즈",
            "vinegar": "식초",

            # 조미료
            "sugar": "설탕",
            "salt": "소금",
            "black pepper": "후추",

            # 기름
            "oil": "식용유",
            "olive oil": "올리브유",
            "sesame oil": "참기름",
            "perilla oil": "들기름",

            # 기타
            "lemon juice": "레몬즙",
            "lime": "라임",
            "honey": "꿀",
            "water": "물",
            "mint": "민트",
            "paprika powder": "파프리카 가루",
            "curry powder": "카레가루",
            "sesame": "참깨",
            "starch": "전분"
        }

        def to_korean_ingredient(name):

            original = str(name).strip()

            if not original:
                return original

            # 먼저 정규화
            normalized = normalize_ingredient(original)

            # 정규화된 영어 이름을 한국어로 변환
            if normalized in ingredient_display_ko:
                return ingredient_display_ko[normalized]

            # 원래 이름도 확인
            lower_name = original.lower()

            if lower_name in ingredient_display_ko:
                return ingredient_display_ko[lower_name]

            # 매핑되지 않은 것은 원래 이름 유지
            return original

        # =====================================
        # 4. 냉장고 재료 정규화 + 유통기한 정보
        # =====================================

        fridge = {}

        for ingredient in fridge_ingredients:

            # 새 형식:
            # {
            #     "name": "토마토",
            #     "quantity": 5,
            #     "days_left": 2,
            #     "status": "urgent",
            #     "batches": [...]
            # }

            if isinstance(ingredient, dict):

                ingredient_name = ingredient.get(
                    "name",
                    ""
                )

                days_left_value = ingredient.get(
                    "days_left"
                )

            else:

                # 기존 문자열 형식도 안전하게 처리
                ingredient_name = ingredient
                days_left_value = None

            normalized = normalize_ingredient(
                ingredient_name
            )

            if normalized:

                fridge[normalized] = {
                    "name": ingredient_name,
                    "days_left": days_left_value
                }

        # =====================================
        # 5. 레시피 종류 판별
        # =====================================

        def is_korean_recipe(recipe):

            cuisine = str(
                recipe.get("cuisine") or ""
            ).strip().lower()

            if cuisine == "korean":
                return True

            return False

        # =====================================
        # 6. recipes_all.json 읽기
        # =====================================

        recipes_path = os.path.join(
            os.path.dirname(__file__),
            "recipes_all.json"
        )

        with open(
            recipes_path,
            "r",
            encoding="utf-8"
        ) as f:

            all_data = json.load(f)

        # =====================================
        # 7. JSON 형태 확인
        # =====================================

        if isinstance(all_data, list):

            all_recipes = all_data

        elif isinstance(all_data, dict):

            all_recipes = all_data.get(
                "recipes",
                []
            )

        else:

            all_recipes = []

        # =====================================
        # 8. 레시피 비교
        # =====================================

        recommended = []

        # 냉장고에 있는 전체 재료 개수
        total_fridge_ingredients = len(fridge)

        # 냉장고에서 3일 이내 유통기한이 남은 재료 개수
        total_urgent_ingredients = sum(
            1
            for item in fridge.values()
            if item["days_left"] is not None
            and 0 <= item["days_left"] <= 3
        )

        for recipe in all_recipes:

            # ---------------------------------
            # 한식 / 외국식 필터
            # ---------------------------------

            korean = is_korean_recipe(
                recipe
            )

            if cuisine == "korean" and not korean:
                continue

            if cuisine == "foreign" and korean:
                continue
            
            # ---------------------------------
            # 음식 카테고리 필터
            # ---------------------------------

            if category != "all" and recipe.get("category") != category:
                continue

            # ---------------------------------
            # 레시피 재료
            # ---------------------------------

            original_ingredients = recipe.get(
                "ingredients",
                []
            )

            ingredient_map = {}

            for ingredient in original_ingredients:

                normalized = normalize_ingredient(
                    ingredient
                )

                if normalized:

                    ingredient_map[normalized] = (
                        ingredient
                    )

            recipe_ingredients = set(
                ingredient_map.keys()
            )

            if not recipe_ingredients:
                continue

            # ---------------------------------
            # 보유 재료
            # ---------------------------------

            matched = (
                set(fridge.keys())
                .intersection(
                    recipe_ingredients
                )
            )

            # ---------------------------------
            # 부족한 재료
            # ---------------------------------

            missing = (
                recipe_ingredients
                -set(fridge.keys())
            )

            # ---------------------------------
            # 일치율
            # ---------------------------------

            # ---------------------------------
            # 일치율
            # ---------------------------------

            match_ratio = (
                len(matched)
                / 
                len(recipe_ingredients)
            )

            # ---------------------------------
            # 추천 기준
            # 냉장고 재료 일치율 50% 이상만 추천
            # ---------------------------------

            if not matched or match_ratio < 0.5:
                continue

            result = dict(recipe)

            # ---------------------------------
            # 화면에 표시할 재료
            # ---------------------------------

            # 전체 재료도 한국어로 표시
            result["ingredients"] = [
                to_korean_ingredient(item)
                for item in original_ingredients
            ]

            # 냉장고에 있는 재료
            result["matched_ingredients"] = sorted(
                to_korean_ingredient(
                    ingredient_map[item]
                )
                for item in matched
            )

            # 추가로 필요한 재료
            result["missing_ingredients"] = sorted(
                to_korean_ingredient(
                    ingredient_map[item]
                )
                for item in missing
            )

            result["match_ratio"] = round(
                match_ratio,
                2
            )

            # =================================
            # 유통기한 임박 점수
            # =================================

            urgency_score = 0

            for item in matched:

                days = fridge[item]["days_left"]

                if days is None:
                    continue

                # 이미 지난 재료
                if days < 0:

                    urgency_score += 5

                # 오늘 ~ 3일
                elif days <= 3:

                    urgency_score += 4

                # 4 ~ 7일
                elif days <= 7:

                    urgency_score += 2

                # 8일 이상
                else:

                    urgency_score += 0

            result["urgency_score"] = (
                urgency_score
            )

            # =================================
            # 임박 재료 해결 개수
            # =================================

            urgent_matched_count = 0

            for item in matched:

                days = fridge[item]["days_left"]

                if days is not None and 0 <= days <= 3:
                    urgent_matched_count += 1

            result["urgent_matched_count"] = (
                urgent_matched_count
            )

            # =================================
            # 추천 점수 계산
            # =================================

            # 냉장고 재료 활용도
            if total_fridge_ingredients > 0:
                fridge_utilization = (
                    len(matched)
                    / 
                    total_fridge_ingredients
                )
            else:
                fridge_utilization = 0

            # 임박 재료 활용도
            if total_urgent_ingredients > 0:
                urgent_utilization = (
                    urgent_matched_count
                    / 
                    total_urgent_ingredients
                )
            else:
                urgent_utilization = 0

            # 최종 추천 점수
            recommendation_score = (
                match_ratio * 0.60
                +
                fridge_utilization * 0.25
                +
                urgent_utilization * 0.15
            )

            result["recommendation_score"] = round(
                recommendation_score,
                4
            )

            # ---------------------------------
            # 추천 상태
            # ---------------------------------

            if len(missing) == 0:

                result["recommendation_status"] = (
                    "바로 만들 수 있어요"
                )

            elif len(missing) == 1:

                result["recommendation_status"] = (
                    "재료 1개만 더 필요해요"
                )

            else:

                result["recommendation_status"] = (
                    f"재료 {len(missing)}개가 더 필요해요"
                )

            recommended.append(
                result
            )

        # =====================================
        # 9. 추천 순위
        # =====================================

        recommended.sort(
            key=lambda x: (
                x["recommendation_score"],
                x["match_ratio"],
                len(x["matched_ingredients"]),
                x["urgent_matched_count"],
                -len(x["missing_ingredients"])
            ),
            reverse=True
        )

        # =====================================
        # 10. 최대 10개
        # =====================================
        # recommended = recommended[:10]

        # =====================================
        # 11. 반환
        # =====================================
        return jsonify({
            "count": len(recommended),
            "cuisine": cuisine,
            "recipes": recommended
        })

    except Exception as e:

        return jsonify({
            "error": "레시피 추천 중 오류가 발생했습니다.",
            "detail": str(e)
        }), 500
        
# =====================================
# 전체 레시피 조회 API
# =====================================


@app.route("/api/recipes/all", methods=["GET"])
def get_all_recipes():

    try:

        # =================================
        # recipes_all.json 읽기
        # =================================

        recipes_path = os.path.join(
            os.path.dirname(__file__),
            "recipes_all.json"
        )

        with open(
            recipes_path,
            "r",
            encoding="utf-8"
        ) as f:

            all_data = json.load(f)

        # =================================
        # JSON 형태 확인
        # =================================

        if isinstance(all_data, list):

            all_recipes = all_data

        elif isinstance(all_data, dict):

            all_recipes = all_data.get(
                "recipes",
                []
            )

        else:

            all_recipes = []

        # =================================
        # 필터
        # =================================

        cuisine = request.args.get(
            "cuisine",
            "all"
        )

        category = request.args.get(
            "category",
            "all"
        )

        filtered_recipes = []

        for recipe in all_recipes:

            # ---------------------------------
            # 한식 / 외국식
            # ---------------------------------

            recipe_cuisine = recipe.get(
                "cuisine",
                ""
            )

            if cuisine == "korean":

                # 한식만
                if recipe_cuisine != "korean":
                    continue

            elif cuisine == "foreign":
                if recipe_cuisine != "foreign":
                    continue

            # ---------------------------------
            # 음식 카테고리
            # ---------------------------------

            if (
                category != "all"
                and recipe.get("category") != category
            ):
                continue

            # ---------------------------------
            # 복사
            # ---------------------------------

            result = dict(recipe)

            # ---------------------------------
            # 화면에서 사용할 재료
            # ---------------------------------

            if "ingredients" not in result:

                ingredients_raw = result.get(
                    "ingredients_raw",
                    ""
                )

                result["ingredients"] = []

                if ingredients_raw:

                    lines = (
                        ingredients_raw
                        .split("\n")
                    )

                    for line in lines:

                        line = line.strip()

                        if line:
                            result["ingredients"].append(
                                line
                            )

            filtered_recipes.append(
                result
            )

        # =================================
        # 반환
        # =================================

        return jsonify({

            "count": len(
                filtered_recipes
            ),

            "cuisine": cuisine,

            "category": category,

            "recipes": filtered_recipes

        })

    except Exception as e:

        print(
            "📚 전체 레시피 조회 오류:"
        )

        print(e)

        return jsonify({

            "success": False,

            "message":
                "전체 레시피를 불러오지 못했습니다.",

            "detail":
                str(e)

        }), 500

# ======================
# 레시피 검색
# ======================

# ======================
# 레시피 검색
# ======================


@app.route("/api/recipes/search", methods=["GET"])
def search_recipes():
    try:
        keyword = request.args.get("q", "").strip().lower()

        if not keyword:
            return jsonify({
                "count": 0,
                "recipes": []
            })

        # ==========================================
        # 검색용 재료 매칭
        # ==========================================
        search_mapping = {
            # 고기
            "닭": "chicken",
            "닭고기": "chicken",
            "닭가슴살": "chicken",
            "chicken": "chicken",

            "소고기": "beef",
            "쇠고기": "beef",
            "beef": "beef",

            "돼지고기": "pork",
            "pork": "pork",

            "삼겹살": "pork",
            "목살": "pork",

            # 계란 / 유제품
            "계란": "egg",
            "달걀": "egg",
            "egg": "egg",

            "우유": "milk",
            "milk": "milk",

            "치즈": "cheese",
            "cheese": "cheese",

            "버터": "butter",
            "butter": "butter",

            "생크림": "cream",
            "크림": "cream",
            "cream": "cream",

            # 채소
            "양파": "onion",
            "onion": "onion",

            "마늘": "garlic",
            "garlic": "garlic",

            "토마토": "tomato",
            "tomato": "tomato",

            "감자": "potato",
            "potato": "potato",

            "당근": "carrot",
            "carrot": "carrot",

            "파": "spring onion",
            "대파": "spring onion",
            "쪽파": "spring onion",
            "green onion": "spring onion",
            "spring onion": "spring onion",

            "고추": "chili",
            "청양고추": "chili",
            "chili": "chili",

            "파프리카": "bell pepper",
            "피망": "bell pepper",
            "bell pepper": "bell pepper",

            # 김치 / 두부
            "김치": "kimchi",
            "kimchi": "kimchi",

            "두부": "tofu",
            "tofu": "tofu",

            # 해산물
            "새우": "shrimp",
            "shrimp": "shrimp",

            "연어": "salmon",
            "salmon": "salmon",

            "참치": "tuna",
            "tuna": "tuna",

            "오징어": "squid",
            "squid": "squid",

            # 탄수화물
            "밥": "rice",
            "쌀": "rice",
            "rice": "rice",

            "면": "noodles",
            "국수": "noodles",
            "라면": "noodles",
            "noodles": "noodles",

            "파스타": "pasta",
            "스파게티": "pasta",
            "pasta": "pasta",

            "밀가루": "flour",
            "flour": "flour",

            # 양념
            "소금": "salt",
            "salt": "salt",

            "설탕": "sugar",
            "sugar": "sugar",

            "후추": "black pepper",
            "black pepper": "black pepper",

            "간장": "soy sauce",
            "soy sauce": "soy sauce",

            "고추장": "gochujang",
            "gochujang": "gochujang",

            "된장": "soy bean paste",
            "soy bean paste": "soy bean paste",

            "식용유": "oil",
            "oil": "oil",

            "올리브유": "olive oil",
            "olive oil": "olive oil",

            "참기름": "sesame oil",
            "sesame oil": "sesame oil",

            # 과일
            "사과": "apple",
            "apple": "apple",

            "바나나": "banana",
            "banana": "banana",

            "오렌지": "orange",
            "orange": "orange",

            "배": "pear",
            "pear": "pear",

            "파인애플": "pineapple",
            "pineapple": "pineapple",

            "딸기": "strawberry",
            "strawberry": "strawberry",
        }

        # ==========================================
        # 영어 → 한국어 표시
        # ==========================================
        display_mapping = {
            "chicken": "닭",
            "beef": "소고기",
            "pork": "돼지고기",
            "egg": "계란",
            "milk": "우유",
            "cheese": "치즈",
            "butter": "버터",
            "cream": "생크림",
            "onion": "양파",
            "garlic": "마늘",
            "tomato": "토마토",
            "potato": "감자",
            "carrot": "당근",
            "spring onion": "대파",
            "chili": "고추",
            "bell pepper": "파프리카",
            "kimchi": "김치",
            "tofu": "두부",
            "shrimp": "새우",
            "salmon": "연어",
            "tuna": "참치",
            "squid": "오징어",
            "rice": "밥",
            "noodles": "면",
            "pasta": "파스타",
            "flour": "밀가루",
            "salt": "소금",
            "sugar": "설탕",
            "black pepper": "후추",
            "soy sauce": "간장",
            "gochujang": "고추장",
            "soy bean paste": "된장",
            "oil": "식용유",
            "olive oil": "올리브유",
            "sesame oil": "참기름",
            "apple": "사과",
            "banana": "바나나",
            "orange": "오렌지",
            "pear": "배",
            "pineapple": "파인애플",
            "strawberry": "딸기",
        }

        def normalize_search_ingredient(name):
            name = str(name).strip().lower()

            if name in search_mapping:
                return search_mapping[name]

            return name

        def to_korean_search_ingredient(name):
            original = str(name).strip()

            normalized = normalize_search_ingredient(
                original
            )

            if normalized in display_mapping:
                return display_mapping[normalized]

            return original

        # ==========================================
        # 냉장고 재료 가져오기
        # ==========================================
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT name, expiration_date, quantity
            FROM ingredient
            WHERE quantity > 0
        """).fetchall()

        conn.close()

        fridge = {}

        for row in rows:
            ingredient_name = row["name"]

            normalized = normalize_search_ingredient(
                ingredient_name
            )

            if normalized:
                fridge[normalized] = {
                    "name": ingredient_name,
                    "days_left": days_left(
                        row["expiration_date"]
                    )
                }

        # ==========================================
        # 레시피 불러오기
        # ==========================================
        recipes_path = os.path.join(
            os.path.dirname(__file__),
            "recipes_all.json"
        )

        with open(
            recipes_path,
            "r",
            encoding="utf-8"
        ) as f:
            all_data = json.load(f)

        if isinstance(all_data, list):
            all_recipes = all_data

        elif isinstance(all_data, dict):
            all_recipes = all_data.get(
                "recipes",
                []
            )

        else:
            all_recipes = []

        results = []

        # ==========================================
        # 검색 + 냉장고 재료 일치율 계산
        # ==========================================
        for recipe in all_recipes:

            recipe_name = str(
                recipe.get("name", "")
            )

            # 레시피 이름 검색
            if keyword not in recipe_name.lower():
                continue

            original_ingredients = recipe.get(
                "ingredients",
                []
            )

            ingredient_map = {}

            for ingredient in original_ingredients:

                normalized = normalize_search_ingredient(
                    ingredient
                )

                if normalized:
                    ingredient_map[normalized] = ingredient

            recipe_ingredients = set(
                ingredient_map.keys()
            )

            # 재료가 없는 레시피
            if not recipe_ingredients:
                continue

            # 냉장고와 일치하는 재료
            matched = (
                set(fridge.keys())
                .intersection(recipe_ingredients)
            )

            # 냉장고에 없는 재료
            missing = (
                recipe_ingredients
                -set(fridge.keys())
            )

            # ---------------------------------
            # 일치율
            # ---------------------------------

            match_ratio = (
                len(matched)
                / 
                len(recipe_ingredients)
            )

            # ---------------------------------
            # 추천 기준
            # 냉장고 재료 일치율 50% 이상만 추천
            # ---------------------------------

            if not matched or match_ratio < 0.5:
                continue

            result = dict(recipe)

            # ======================================
            # 재료 한국어 표시
            # ======================================
            result["ingredients"] = [
                to_korean_search_ingredient(item)
                for item in original_ingredients
            ]

            # ======================================
            # 냉장고에 있는 재료
            # ======================================
            result["matched_ingredients"] = sorted([
                to_korean_search_ingredient(
                    ingredient_map[item]
                )
                for item in matched
            ])

            # ======================================
            # 없는 재료
            # ======================================
            result["missing_ingredients"] = sorted([
                to_korean_search_ingredient(
                    ingredient_map[item]
                )
                for item in missing
            ])

            # ======================================
            # 일치율
            # ======================================
            result["match_ratio"] = round(
                match_ratio,
                2
            )

            # ======================================
            # 추천 상태
            # ======================================
            if len(missing) == 0:
                result["recommendation_status"] = (
                    "바로 만들 수 있어요"
                )

            elif len(missing) == 1:
                result["recommendation_status"] = (
                    "재료 1개만 더 필요해요"
                )

            else:
                result["recommendation_status"] = (
                    f"재료 {len(missing)}개가 더 필요해요"
                )

            # ======================================
            # 임박 재료 개수
            # ======================================
            urgent_matched_count = 0
            urgency_score = 0

            for item in matched:

                days = fridge[item]["days_left"]

                if days is None:
                    continue

                if days < 0:
                    urgency_score += 5

                elif days <= 3:
                    urgency_score += 4
                    urgent_matched_count += 1

                elif days <= 7:
                    urgency_score += 2

            result["urgent_matched_count"] = (
                urgent_matched_count
            )

            result["urgency_score"] = (
                urgency_score
            )

            results.append(result)

        # ==========================================
        # 정렬
        # 1. 냉장고 일치율
        # 2. 임박 재료
        # 3. 매칭된 재료 수
        # ==========================================
        results.sort(
            key=lambda x: (
                x["match_ratio"],
                x["urgent_matched_count"],
                x["urgency_score"],
                len(x["matched_ingredients"])
            ),
            reverse=True
        )

        return jsonify({
            "count": len(results),
            "recipes": results
        })

    except Exception as e:

        return jsonify({
            "error": "레시피 검색 중 오류가 발생했습니다.",
            "detail": str(e)
        }), 500

# ======================
# RECOMMEND
# ======================


@app.route(
    "/recommend",
    methods=["POST"]
)
def recommend_api():

    data = request.get_json() or {}

    ingredients = data.get(
        "ingredients",
        []
    )

    if not ingredients:

        return jsonify([])

    result = recommend(
        ingredients
    )

    return jsonify(result)


@app.route("/api/recipes/instructions", methods=["POST"])
def generate_recipe_instructions():

    try:

        data = request.get_json() or {}

        name = str(
            data.get("name", "")
        ).strip()

        ingredients = data.get(
            "ingredients",
            []
        )

        if not name:

            return jsonify({
                "error": "레시피 이름이 필요합니다."
            }), 400

        if not ingredients:

            return jsonify({
                "error": "재료 정보가 필요합니다."
            }), 400

        # =====================================
        # 1. AI 조리법 저장 파일
        # =====================================

        cache_path = os.path.join(
            BASE_DIR,
            "recipe_instructions.json"
        )

        # 파일이 없으면 빈 객체로 시작
        if os.path.exists(cache_path):

            with open(
                cache_path,
                "r",
                encoding="utf-8"
            ) as f:

                instruction_cache = json.load(f)

        else:

            instruction_cache = {}

        # =====================================
        # 2. 이미 저장된 한국어 조리법 확인
        # =====================================

        if name in instruction_cache:

            print(
                f"✅ 저장된 조리법 사용: {name}"
            )

            return jsonify({
                "instructions":
                    instruction_cache[name]
            })

        # =====================================
        # 3. recipes_all.json에서 원본 레시피 찾기
        # =====================================

        recipes_path = os.path.join(
            BASE_DIR,
            "recipes_all.json"
        )

        with open(
            recipes_path,
            "r",
            encoding="utf-8"
        ) as f:

            all_data = json.load(f)

        if isinstance(all_data, list):

            all_recipes = all_data

        elif isinstance(all_data, dict):

            all_recipes = all_data.get(
                "recipes",
                []
            )

        else:

            all_recipes = []

        original_instructions = ""

        recipe_found = None

        for recipe in all_recipes:

            recipe_name = str(
                recipe.get("name", "")
            ).strip()

            if recipe_name == name:

                recipe_found = recipe

                original_instructions = str(
                    recipe.get(
                        "instructions",
                        ""
                    )
                ).strip()

                break

        # =====================================
        # 4. AI 요청 내용 결정
        # =====================================

        ingredient_text = ", ".join(
            str(item)
            for item in ingredients
        )

        # -------------------------------------
        # 외국식:
        # 원래 영어 조리법이 존재하는 경우
        # -------------------------------------

        if original_instructions:

            prompt = f"""
음식 이름:
{name}

재료:
{ingredient_text}

원래 레시피의 조리법:
{original_instructions}

위의 원래 조리법을 바탕으로
한국인 사용자가 이해하기 쉽도록
자연스러운 한국어 조리법으로 번역해주세요.

중요:
- 원래 조리법의 내용을 최대한 정확하게 유지하세요.
- 원래 조리법에 없는 조리 과정을 임의로 추가하지 마세요.
- 재료와 조리 순서를 바꾸지 마세요.
- 영어 문장을 그대로 남기지 마세요.
- 반드시 한국어로 작성하세요.
- STEP 1, STEP 2 등의 구조가 있다면 자연스러운 한국어 번호 형식으로 유지하세요.
- 원래 조리법이 번호 없이 문단으로 되어 있다면 이해하기 좋은 단계로 나누어도 됩니다.

조건:
- 각 단계에 번호를 붙이세요.
- 초보자도 이해하기 쉽게 작성하세요.
- 불의 세기와 조리 시간이 원문에 있다면 반드시 유지하세요.
- 온도 정보도 원문에 있다면 유지하세요.
- 설명이나 인사말은 하지 말고 조리 단계만 작성하세요.
"""

        # -------------------------------------
        # 한식:
        # 원래 조리법이 없는 경우
        # -------------------------------------

        else:

            prompt = f"""
음식 이름:
{name}

재료:
{ingredient_text}

위 음식의 실제 조리 방법을
한국어로 작성해주세요.

조건:
- 5~8단계로 작성
- 각 단계에 번호를 붙이기
- 각 단계는 이해하기 쉽게 간결하게 작성
- 제공된 재료를 최대한 활용
- 초보자도 따라 할 수 있도록 작성
- 불의 세기나 대략적인 조리 시간을 필요하면 포함
- 설명이나 인사말은 하지 말고 조리 단계만 작성
"""

        # =====================================
        # 5. OpenAI 호출
        # =====================================

        print(
            f"🤖 AI 조리법 생성/번역: {name}"
        )

        response = client.responses.create(

            model="gpt-4.1-mini",

            input=prompt
        )

        instructions = (
            response.output_text
            .strip()
        )

        # =====================================
        # 6. 결과 저장
        # =====================================

        instruction_cache[name] = instructions

        with open(
            cache_path,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                instruction_cache,
                f,
                ensure_ascii=False,
                indent=2
            )

        print(
            f"💾 조리법 저장 완료: {name}"
        )

        # =====================================
        # 7. 결과 반환
        # =====================================

        return jsonify({
            "instructions": instructions
        })

    except Exception as e:

        print(
            "❌ AI 조리법 생성 오류:",
            e
        )

        return jsonify({
            "error": str(e)
        }), 500
        

def login_required():
    return "user_id" in session


def get_current_user_id():
    return session.get("user_id")

# ======================
# WEB
# ======================

# ======================
# WEB
# ======================


@app.route("/")
def home():

    if "user_id" not in session:
        return render_template("welcome.html")

    return render_template("index.html")


@app.route("/welcome")
def welcome_page():
    return render_template("welcome.html")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/fridge")
def fridge():

    if not login_required():
        return redirect("/login")

    return render_template("fridge.html")


@app.route("/recipe")
def recipe():
    return render_template("recipes.html")


@app.route("/recipes-all")
def recipes_all():
    return render_template("recipes_all.html")


@app.route("/upload", methods=["GET"])
def upload_page():
    return render_template("upload.html")


@app.route("/barcode-test")
def barcode_test():
    return render_template("barcode_test.html")


@app.route("/expiration-test")
def expiration_test():
    return render_template("expiration_test.html")


@app.route("/barcode-expiration-test")
def barcode_expiration_test():
    return render_template("barcode_expiration_test.html")

# ======================
# 바코드 → 제품명 조회
# ======================

# ==========================================
# 바코드 → 식품안전나라 제품명 조회
# ==========================================

# ==========================================
# 바코드 → 식품안전나라 제품명 조회
# ==========================================


@app.route("/api/barcode/<barcode>")
def get_product_by_barcode(barcode):

    try:

        # .env에서 인증키 가져오기
        api_key = os.getenv("FOOD_SAFETY_API_KEY")

        if not api_key:

            return jsonify({
                "success": False,
                "message": "식품안전나라 API 인증키가 없습니다."
            }), 500

        # ==========================================
        # 식품안전나라 C005 API
        # ==========================================

        url = (
            f"http://openapi.foodsafetykorea.go.kr/api/"
            f"{api_key}/C005/json/1/1/"
            f"BAR_CD={barcode}"
        )

        print("📦 식품안전나라 요청 URL:")
        print(url.replace(api_key, "********"))

        response = requests.get(
            url,
            timeout=10
        )

        print("📦 HTTP 상태:", response.status_code)

        print("📦 식품안전나라 응답:")
        print(response.text)

        # ==========================================
        # JSON 확인
        # ==========================================

        if not response.text.strip():

            return jsonify({
                "success": False,
                "message": "식품안전나라에서 빈 응답을 받았습니다.",
                "barcode": barcode
            }), 500

        data = response.json()

        # ==========================================
        # C005 데이터 가져오기
        # ==========================================

        c005 = data.get("C005", {})

        rows = c005.get("row", [])

        # ==========================================
        # 제품을 찾지 못한 경우
        # ==========================================

        if not rows:

            return jsonify({

                "success": False,

                "message":
                    "해당 바코드의 제품을 찾지 못했습니다.",

                "barcode": barcode

            })

        # 첫 번째 제품
        product = rows[0]

        # ==========================================
        # 제품 정보
        # ==========================================

        product_name = (
            product.get("PRDLST_NM")
            or ""
        ).strip()

        manufacturer = (
            product.get("BSSH_NM")
            or ""
        ).strip()

        food_type = (
            product.get("PRDLST_DCNM")
            or ""
        ).strip()

        expiration_info = (
            product.get("POG_DAYCNT")
            or ""
        ).strip()

        # ==========================================
        # 제품명 확인
        # ==========================================

        if not product_name:

            return jsonify({

                "success": False,

                "message":
                    "제품 이름을 확인하지 못했습니다.",

                "barcode": barcode

            })

        # ==========================================
        # 성공
        # ==========================================

        return jsonify({

            "success": True,

            "barcode": barcode,

            "product_name": product_name,

            "manufacturer": manufacturer,

            "food_type": food_type,

            "expiration_info": expiration_info

        })

    except requests.exceptions.RequestException as e:

        print("📦 식품안전나라 네트워크 오류:")
        print(e)

        return jsonify({

            "success": False,

            "message":
                "식품안전나라 서버에 연결하지 못했습니다."

        }), 500

    except ValueError as e:

        print("📦 JSON 변환 오류:")
        print(e)

        print("📦 실제 응답:")
        print(response.text if "response" in locals() else "")

        return jsonify({

            "success": False,

            "message":
                "식품안전나라에서 올바른 데이터를 받지 못했습니다.",

            "detail": str(e)

        }), 500

    except Exception as e:

        print("📦 바코드 제품 조회 오류:")
        print(e)

        return jsonify({

            "success": False,

            "message":
                "제품 정보를 가져오지 못했습니다.",

            "detail": str(e)

        }), 500


@app.route("/api/product-to-ingredient", methods=["POST"])
def product_to_ingredient():

    try:

        data = request.get_json()

        if not data or not data.get("product_name"):
            return jsonify({
                "success": False,
                "message": "상품명이 없습니다."
            }), 400

        product_name = data["product_name"]

        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": f"""
당신은 식품 상품명을 냉장고에서 관리하기 좋은
'식재료 이름'으로 변환하는 AI입니다.

상품명:
{product_name}

규칙:

1. 브랜드명은 제거하세요.
2. 제품의 광고 문구는 제거하세요.
3. 용량은 제거하세요.
4. 맛이나 색상 등의 불필요한 수식어는 제거하세요.
5. 생산중단, 한정판 등의 문구는 제거하세요.
6. 같은 종류의 제품은 하나의 일반적인 식재료명으로 통일하세요.
7. 냉장고와 레시피 추천에 사용할 수 있는 짧은 한국어 이름을 사용하세요.
8. 음식이 아닌 상품이면 가장 가까운 식품 재료 또는 식품 종류를 선택하세요.
9. 식재료 이름은 가능한 한 1~3단어로 작성하세요.
10. 제품명을 그대로 복사하지 마세요.
11. 확실하지 않은 경우에도 가장 적절한 식재료/식품 종류를 선택하세요.

예시:

남양 맛있는 우유(생산중단) → 우유
서울우유 1L → 우유
매일 저지방 우유 → 우유
농심 신라면 → 라면
오뚜기 진라면 → 라면
비비고 왕교자 → 만두
동원참치 → 참치
델몬트 오렌지 → 오렌지
제주 감귤 → 귤
청정원 고추장 → 고추장
오뚜기 케첩 → 케첩
삼립 우유식빵 → 식빵
서울우유 체다치즈 → 치즈
매일 연유 → 연유
해찬들 된장 → 된장
백설 식용유 → 식용유

반드시 아래 JSON 형식으로만 답하세요.

{{
    "ingredient_name": "식재료명"
}}
"""
                        }
                    ]
                }
            ]
        )

        content = response.output_text.strip()

        result = json.loads(content)

        ingredient_name = str(
            result.get("ingredient_name", "")
        ).strip()

        if not ingredient_name:

            return jsonify({
                "success": False,
                "message": "식재료명을 확인하지 못했습니다."
            }), 500

        return jsonify({
            "success": True,
            "product_name": product_name,
            "ingredient_name": ingredient_name
        })

    except Exception as e:

        print("🧠 상품명 → 식재료명 변환 오류:")
        print(e)

        return jsonify({
            "success": False,
            "message": "상품명을 식재료명으로 변환하지 못했습니다.",
            "detail": str(e)
        }), 500
        
        
@app.route("/api/recipes/korean-test")
def korean_recipe_test():

    try:
        api_key = os.getenv("FOOD_SAFETY_API_KEY")

        if not api_key:
            return jsonify({
                "success": False,
                "message": "식품안전나라 API 인증키가 없습니다."
            }), 500

        url = (
            f"http://openapi.foodsafetykorea.go.kr/api/"
            f"{api_key}/COOKRCP01/json/1/5"
        )

        response = requests.get(
            url,
            timeout=10
        )

        print("🍚 한식 레시피 API 응답:")
        print(response.text)

        data = response.json()

        return jsonify({
            "success": True,
            "data": data
        })

    except Exception as e:

        print("🍚 한식 레시피 API 오류:")
        print(e)

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


@app.route("/profile")
def profile():
    return render_template("profile.html")


@app.route("/signup")
def signup():
    return render_template("signup.html")

# ======================
# PROFILE
# ======================


@app.route("/api/profile", methods=["POST"])
def save_profile():

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "입력 데이터가 없습니다."
            }), 400

        nickname = str(
            data.get("nickname", "")
        ).strip()

        age_group = str(
            data.get("age_group", "")
        ).strip()

        dietary_restrictions = str(
            data.get("dietary_restrictions", "")
        ).strip()

        favorite_food = str(
            data.get("favorite_food", "")
        ).strip()

        spicy_level = str(
            data.get("spicy_level", "")
        ).strip()
        
        pin = str(
            data.get("pin", "")
        ).strip()
        
        if not pin.isdigit() or len(pin) != 6:
            return jsonify({
                "error": "PIN은 숫자 6자리로 입력해주세요."
            }), 400
            
        user_id = get_current_user_id()

        if not user_id:
            return jsonify({
                "error": "로그인이 필요합니다."
            }), 401

        conn = get_db()

        conn.execute("""
            UPDATE users
            SET
                nickname = ?,
                age_group = ?,
                dietary_restrictions = ?,
                favorite_food = ?,
                spicy_level = ?,
                pin_hash = ?
            WHERE id = ?
        """, (
                nickname,
                age_group,
                dietary_restrictions,
                favorite_food,
                spicy_level,
                generate_password_hash(pin),
                user_id
            ))

        conn.commit()
        conn.close()

        return jsonify({
            "message": "프로필이 저장되었습니다."
        }), 200

    except Exception as e:

        print("프로필 저장 오류:", e)

        return jsonify({
            "error": "프로필 저장에 실패했습니다.",
            "detail": str(e)
        }), 500
        
        
@app.route("/api/onboarding", methods=["POST"])
def save_onboarding():

    try:

        # 현재 로그인한 사용자 확인
        user_id = get_current_user_id()

        if not user_id:
            return jsonify({
                "error": "로그인한 사용자를 찾을 수 없습니다."
            }), 401

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "입력 데이터가 없습니다."
            }), 400

        age_group = str(
            data.get("age_group", "")
        ).strip()

        dietary_restrictions = str(
            data.get("dietary_restrictions", "")
        ).strip()

        favorite_food = str(
            data.get("favorite_food", "")
        ).strip()

        spicy_level = str(
            data.get("spicy_level", "")
        ).strip()

        conn = get_db()

        conn.execute("""
            UPDATE users
            SET
                age_group = ?,
                dietary_restrictions = ?,
                favorite_food = ?,
                spicy_level = ?
            WHERE id = ?
        """, (
            age_group,
            dietary_restrictions,
            favorite_food,
            spicy_level,
            user_id
        ))

        conn.commit()
        conn.close()

        return jsonify({
            "message": "맞춤 설정이 저장되었습니다."
        }), 200

    except Exception as e:

        print("개인화 설정 저장 오류:", e)

        return jsonify({
            "error": "개인화 설정 저장에 실패했습니다.",
            "detail": str(e)
        }), 500

        
@app.route("/onboarding")
def onboarding():

    if not login_required():
        return redirect("/login")

    return render_template("onboarding.html")


@app.route("/api/signup", methods=["POST"])
def signup_user():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "입력 데이터가 없습니다."
            }), 400

        nickname = str(
            data.get("nickname", "")
        ).strip()

        pin = str(
            data.get("pin", "")
        ).strip()

        if not nickname:
            return jsonify({
                "error": "닉네임을 입력해주세요."
            }), 400

        if not pin.isdigit() or len(pin) != 6:
            return jsonify({
                "error": "PIN은 숫자 6자리로 입력해주세요."
            }), 400

        username = "user_" + uuid.uuid4().hex[:8]

        conn = get_db()

        conn.execute("""
            INSERT INTO users (
                username,
                nickname,
                pin_hash,
                created_at
            )
            VALUES (?, ?, ?, datetime('now'))
        """, (
            username,
            nickname,
            generate_password_hash(pin)
        ))

        conn.commit()

        user_id = conn.execute("""
            SELECT id
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()["id"]

        session["signup_user_id"] = user_id

        conn.close()

        return jsonify({
            "message": "회원가입이 완료되었습니다.",
            "user_id": user_id
        }), 201

    except Exception as e:

        print("회원가입 오류:", e)

        return jsonify({
            "error": "회원가입에 실패했습니다.",
            "detail": str(e)
        }), 500

# ======================
# PASSKEY REGISTER
# ======================


@app.route("/api/passkey/register/options", methods=["POST"])
def passkey_register_options():

    try:

        conn = get_db()

        user_id = session.get("signup_user_id")

        if not user_id:
            return jsonify({
                "error": "회원가입한 사용자를 찾을 수 없습니다."
            }), 400

        user = conn.execute("""
            SELECT id, username, nickname
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        conn.close()

        if not user:
            return jsonify({
                "error": "사용자를 찾을 수 없습니다."
            }), 404

        options = generate_registration_options(
            rp_id="seekers-yang-meyer-but.trycloudflare.com",
            rp_name="알고먹자",
            user_id=str(user["id"]).encode(),
            user_name=user["username"],
            user_display_name=user["nickname"] or user["username"]
        )
        
        passkey_challenges[user_id] = options.challenge

        return jsonify({
            "message": "Passkey 등록 옵션이 생성되었습니다.",
            "options": options_to_json(options)
        })

    except Exception as e:

        print("Passkey 등록 옵션 오류:", e)

        return jsonify({
            "error": "Passkey 등록 옵션 생성에 실패했습니다.",
            "detail": str(e)
        }), 500 

        
@app.route("/api/passkey/login/options", methods=["POST"])
def passkey_login_options():

    try:

        options = generate_authentication_options(
            rp_id="seekers-yang-meyer-but.trycloudflare.com",
            user_verification=UserVerificationRequirement.PREFERRED
        )

        # 로그인용 challenge 저장
        passkey_challenges["login"] = options.challenge

        return jsonify({
            "message": "로그인 옵션이 생성되었습니다.",
            "options": options_to_json(options)
        })

    except Exception as e:

        print("Passkey 로그인 옵션 오류:", e)

        return jsonify({
            "error": "로그인 옵션 생성에 실패했습니다.",
            "detail": str(e)
        }), 500

        
@app.route("/api/passkey/login/complete", methods=["POST"])
def passkey_login_complete():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "로그인 데이터가 없습니다."
            }), 400

        # 로그인 challenge 가져오기
        challenge = passkey_challenges.get("login")

        if not challenge:
            return jsonify({
                "error": "로그인 challenge를 찾을 수 없습니다."
            }), 400

        # 브라우저가 보낸 credential ID
        credential_id = base64url_to_bytes(
            data.get("rawId")
        )

        if not credential_id:
            return jsonify({
                "error": "Credential ID가 없습니다."
            }), 400

        conn = get_db()

        # credential ID로 사용자를 찾음
        passkey = conn.execute("""
            SELECT
                passkeys.id AS passkey_id,
                passkeys.user_id,
                passkeys.credential_id,
                passkeys.public_key,
                passkeys.sign_count
            FROM passkeys
            WHERE passkeys.credential_id = ?
        """, (credential_id,)).fetchone()

        conn.close()

        if not passkey:
            return jsonify({
                "error": "등록된 생체인증 정보를 찾을 수 없습니다."
            }), 404

        print("로그인 credential id:", data.get("id"))
        print("로그인 rawId:", credential_id)
        print("DB credential id:", passkey["credential_id"])

        verification = verify_authentication_response(
            credential=data,
            expected_challenge=challenge,
            expected_rp_id="seekers-yang-meyer-but.trycloudflare.com",
            expected_origin="https://seekers-yang-meyer-but.trycloudflare.com",
            credential_public_key=passkey["public_key"],
            credential_current_sign_count=passkey["sign_count"],
            require_user_verification=False
        )

        print("Passkey 로그인 검증 성공!")

        # 새로운 sign_count 저장
        conn = get_db()

        conn.execute("""
            UPDATE passkeys
            SET sign_count = ?
            WHERE id = ?
        """, (
            verification.new_sign_count,
            passkey["passkey_id"]
        ))

        conn.commit()
        conn.close()

        # 사용한 challenge 삭제
        passkey_challenges.pop("login", None)

        # 인증된 실제 사용자 ID 저장
        session["user_id"] = passkey["user_id"]

        return jsonify({
            "message": "Face ID 로그인이 성공했습니다.",
            "user_id": passkey["user_id"]
        }), 200

    except Exception as e:

        print("Passkey 로그인 검증 오류:", e)

        return jsonify({
            "error": "Face ID 로그인에 실패했습니다.",
            "detail": str(e)
        }), 500


@app.route("/api/pin/login", methods=["POST"])
def pin_login():

    try:

        data = request.get_json()

        pin = str(
            data.get("pin", "")
        ).strip()

        user_id = data.get("user_id")

        if not pin.isdigit() or len(pin) != 6:
            return jsonify({
                "error": "PIN은 숫자 6자리여야 합니다."
            }), 400

        if not user_id:
            return jsonify({
                "error": "사용자 정보를 찾을 수 없습니다."
            }), 400

        conn = get_db()

        user = conn.execute("""
            SELECT id, nickname, pin_hash
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        conn.close()

        if not user or not user["pin_hash"]:
            return jsonify({
                "error": "등록된 PIN이 없습니다."
            }), 400

        if not check_password_hash(
            user["pin_hash"],
            pin
        ):
            return jsonify({
                "error": "PIN이 올바르지 않습니다."
            }), 401

        session["user_id"] = user["id"]

        return jsonify({
            "message": "PIN 로그인 성공",
            "nickname": user["nickname"]
        }), 200

    except Exception as e:

        print("PIN 로그인 오류:", e)

        return jsonify({
            "error": "PIN 로그인 중 오류가 발생했습니다."
        }), 500

        
@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "로그아웃되었습니다."
    }), 200


@app.route("/api/passkey/register/complete", methods=["POST"])
def passkey_register_complete():

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "등록 데이터가 없습니다."
            }), 400

        # 회원가입 중인 사용자 ID
        user_id = session.get("signup_user_id")

        if not user_id:
            return jsonify({
                "error": "회원가입한 사용자를 찾을 수 없습니다."
            }), 400

        # 저장해 둔 challenge 가져오기
        challenge = passkey_challenges.get(user_id)

        if not challenge:
            return jsonify({
                "error": "등록 challenge를 찾을 수 없습니다."
            }), 400

        # WebAuthn 등록 검증
        verification = verify_registration_response(
            credential=data,
            expected_challenge=challenge,
            expected_rp_id="seekers-yang-meyer-but.trycloudflare.com",
            expected_origin="https://seekers-yang-meyer-but.trycloudflare.com",
            require_user_presence=True,
            require_user_verification=False
        )

        print("Passkey 검증 성공!")
        print("credential_id:", verification.credential_id)
        print("public_key:", verification.credential_public_key)
        print("sign_count:", verification.sign_count)

        # DB에 Passkey 저장
        conn = get_db()

        conn.execute("""
            INSERT INTO passkeys (
                user_id,
                credential_id,
                public_key,
                sign_count,
                created_at
            )
            VALUES (?, ?, ?, ?, datetime('now'))
        """, (
            user_id,
            verification.credential_id,
            verification.credential_public_key,
            verification.sign_count
        ))

        conn.commit()
        conn.close()

        # 사용한 challenge 삭제
        passkey_challenges.pop(user_id, None)

        session["user_id"] = user_id

        session.pop("signup_user_id", None)

        return jsonify({
            "message": "Passkey가 성공적으로 등록되었습니다."
        }), 200

    except Exception as e:

        print("Passkey 등록 검증 오류:", e)

        return jsonify({
            "error": "Passkey 등록에 실패했습니다.",
            "detail": str(e)
        }), 500


# ======================
# RUN
# ======================
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5001,
        debug=True
    )
