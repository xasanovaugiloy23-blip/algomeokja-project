import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FOOD_SAFETY_API_KEY")

if not API_KEY:
    print("❌ FOOD_SAFETY_API_KEY가 없습니다.")
    exit()


# ==========================================
# 설정
# ==========================================

TOTAL_COUNT = 1156
BATCH_SIZE = 1000

all_rows = []


# ==========================================
# API에서 레시피 가져오기
# ==========================================

def get_recipes(start, end):

    url = (
        f"http://openapi.foodsafetykorea.go.kr/api/"
        f"{API_KEY}/COOKRCP01/json/{start}/{end}"
    )

    print()
    print(f"📡 레시피 {start} ~ {end} 요청 중...")

    response = requests.get(
        url,
        timeout=30
    )

    print("📡 HTTP 상태:", response.status_code)

    response.raise_for_status()

    data = response.json()

    cook_data = data.get(
        "COOKRCP01",
        {}
    )

    rows = cook_data.get(
        "row",
        []
    )

    total_count = cook_data.get(
        "total_count"
    )

    print("📊 API 전체 레시피 수:", total_count)
    print("📦 이번에 가져온 레시피:", len(rows))

    return rows


# ==========================================
# 1 ~ 1000
# ==========================================

rows = get_recipes(
    1,
    1000
)

all_rows.extend(rows)


# ==========================================
# 1001 ~ 1156
# ==========================================

rows = get_recipes(
    1001,
    TOTAL_COUNT
)

all_rows.extend(rows)


print()
print("===================================")
print("🍚 전체 가져오기 완료")
print("📦 총 가져온 레시피:", len(all_rows))
print("===================================")


# ==========================================
# 우리 프로젝트 형식으로 변환
# ==========================================

recipes = []

for row in all_rows:

    recipe_name = (
        row.get("RCP_NM") or ""
    ).strip()

    if not recipe_name:
        continue


    recipe = {

        "name": recipe_name,

        "category": (
            row.get("RCP_PAT2")
            or "한식"
        ).strip(),

        "ingredients_raw": (
            row.get("RCP_PARTS_DTLS")
            or ""
        ).strip(),


        # 영양 정보
        "calories": row.get("INFO_ENG"),
        "protein": row.get("INFO_PRO"),
        "carbohydrates": row.get("INFO_CAR"),
        "fat": row.get("INFO_FAT"),
        "sodium": row.get("INFO_NA"),


        # 대표 이미지
        "image": (
            row.get("ATT_FILE_NO_MAIN")
            or ""
        ).strip(),


        # 조리 방법
        "instructions": [],


        # 조리 과정 이미지
        "step_images": [],


        # 추가 정보
        "cuisine": "korean",

        "cooking_method": (
            row.get("RCP_WAY2")
            or ""
        ).strip(),

        "recipe_type": (
            row.get("RCP_PAT2")
            or ""
        ).strip(),

        "tip": (
            row.get("RCP_NA_TIP")
            or ""
        ).strip()
    }


    # ======================================
    # 조리 과정 1 ~ 20
    # ======================================

    for i in range(1, 21):

        manual = (
            row.get(
                f"MANUAL{i:02d}"
            )
            or ""
        ).strip()

        manual_img = (
            row.get(
                f"MANUAL_IMG{i:02d}"
            )
            or ""
        ).strip()


        if manual:

            recipe["instructions"].append(
                manual
            )


        if manual_img:

            recipe["step_images"].append(
                manual_img
            )


    recipes.append(recipe)


# ==========================================
# 레시피 이름 중복 제거
# ==========================================

unique_recipes = {}

for recipe in recipes:

    name = recipe["name"].strip()

    if name not in unique_recipes:

        unique_recipes[name] = recipe


recipes = list(
    unique_recipes.values()
)


# ==========================================
# JSON 저장
# ==========================================

output_file = "recipes_korean_api.json"

with open(
    output_file,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        recipes,
        f,
        ensure_ascii=False,
        indent=2
    )


# ==========================================
# 최종 결과
# ==========================================

print()
print("===================================")
print("✅ 한국 레시피 저장 완료!")
print("===================================")
print(
    f"📄 파일: {output_file}"
)
print(
    f"🍚 API에서 가져온 레시피: {len(all_rows)}개"
)
print(
    f"✨ 중복 제거 후 레시피: {len(recipes)}개"
)
print("===================================")