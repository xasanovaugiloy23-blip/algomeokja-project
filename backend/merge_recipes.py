import json
import os

# ==========================================
# JSON 파일 불러오기
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_json(filename):
    path = os.path.join(BASE_DIR, filename)

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            print(f"❌ JSON 형식 오류: {filename} (리스트가 아님)")
            return []

        return data

    except FileNotFoundError:
        print(f"❌ 파일을 찾을 수 없습니다: {path}")
        return []

    except json.JSONDecodeError as e:
        print(f"❌ JSON 읽기 오류: {filename} - {e}")
        return []


# ==========================================
# 레시피 이름 정리
# ==========================================

def normalize_name(name):
    if not name:
        return ""

    return "".join(name.strip().lower().split())


# ==========================================
# 1. 통합 레시피 불러오기
# ==========================================

local_recipes = load_json("recipes_combined.json")

for recipe in local_recipes:
    if not recipe.get("cuisine") and recipe.get("category") == "한식":
        recipe["cuisine"] = "korean"

print(f"🍚 통합 레시피: {len(local_recipes)}개")


# ==========================================
# 2. 해외 레시피 불러오기
# ==========================================

external_recipes = load_json("recipes_external.json")
print(f"🌎 해외 레시피: {len(external_recipes)}개")


for recipe in external_recipes:
    recipe["cuisine"] = "foreign"


# ==========================================
# 3. 전체 레시피 합치기
# ==========================================

all_recipes = local_recipes + external_recipes

print(f"\n📦 중복 제거 전: {len(all_recipes)}개")


# ==========================================
# 4. 중복 제거
# ==========================================

unique_recipes = {}

for recipe in all_recipes:
    name = recipe.get("name", "")

    if not isinstance(name, str) or not name.strip():
        continue

    key = normalize_name(name)

    if key not in unique_recipes:
        unique_recipes[key] = recipe

final_recipes = list(unique_recipes.values())


# ==========================================
# 5. 최종 파일 저장
# ==========================================

output_file = os.path.join(BASE_DIR, "recipes_all.json")

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(
        final_recipes,
        f,
        ensure_ascii=False,
        indent=2
    )


# ==========================================
# 6. 결과 출력
# ==========================================

korean_count = sum(
    1 for recipe in final_recipes
    if recipe.get("cuisine") != "foreign"
)

foreign_count = sum(
    1 for recipe in final_recipes
    if recipe.get("cuisine") == "foreign"
)

print("\n===================================")
print("🎉 레시피 통합 완료!")
print("===================================")
print(f"📄 저장 파일: {output_file}")
print(f"🍳 최종 레시피: {len(final_recipes)}개")
print(f"🇰🇷 외국식으로 표시되지 않은 레시피: {korean_count}개")
print(f"🌎 외국식 레시피: {foreign_count}개")
print("===================================")