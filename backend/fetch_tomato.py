import requests
import json
import os

URL = "https://www.themealdb.com/api/json/v1/1/filter.php?i=pasta"

response = requests.get(URL, timeout=10)
response.raise_for_status()

data = response.json()

meals = data.get("meals") or []

# 처음 10개만
meals = meals[:200]

recipes = []

for meal in meals:
    meal_id = meal["idMeal"]

    # 상세 정보 가져오기
    detail_url = (
        "https://www.themealdb.com/api/json/v1/1/lookup.php"
        f"?i={meal_id}"
    )

    detail_response = requests.get(
        detail_url,
        timeout=10
    )

    detail_response.raise_for_status()

    detail_data = detail_response.json()

    detail_meals = detail_data.get("meals") or []

    if not detail_meals:
        continue

    meal_detail = detail_meals[0]

    # 재료 추출
    ingredients = []

    for i in range(1, 21):

        ingredient = meal_detail.get(
            f"strIngredient{i}"
        )

        if ingredient:
            ingredient = ingredient.strip()

            if ingredient:
                ingredients.append(
                    ingredient
                )

    recipe = {
        "name": meal_detail.get(
            "strMeal",
            ""
        ),

        "area": meal_detail.get(
            "strArea"
        ),

        "category": meal_detail.get(
            "strCategory"
        ),

        "image": meal_detail.get(
            "strMealThumb"
        ),

        "ingredients": ingredients,

        "instructions": meal_detail.get(
            "strInstructions",
            ""
        ),

        "youtube_link": meal_detail.get(
            "strYoutube",
            ""
        )
    }

    recipes.append(recipe)


# =====================================
# recipes_external.json에 추가
# =====================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

FILE = os.path.join(
    BASE_DIR,
    "recipes_external.json"
)

# 기존 데이터 읽기
if os.path.exists(FILE):

    with open(
        FILE,
        "r",
        encoding="utf-8"
    ) as f:

        existing = json.load(f)

else:

    existing = []


# 중복 제거
existing_names = {
    recipe.get("name", "").strip().lower()
    for recipe in existing
}


added = 0

for recipe in recipes:

    name = recipe.get(
        "name",
        ""
    ).strip().lower()

    if not name:
        continue

    if name in existing_names:
        continue

    existing.append(recipe)
    existing_names.add(name)

    added += 1


# 저장
with open(
    FILE,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        existing,
        f,
        ensure_ascii=False,
        indent=2
    )


print("=================================")
print("🍅 토마토 레시피 가져오기 완료")
print(f"API에서 가져온 레시피: {len(recipes)}개")
print(f"새로 추가된 레시피: {added}개")
print(f"외부 레시피 총 개수: {len(existing)}개")
print("=================================")
