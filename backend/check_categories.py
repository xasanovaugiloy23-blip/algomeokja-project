# check_categories.py
import json

# =========================================================
# 파일
# =========================================================

INPUT_FILE = "recipes_korean_categorized.json"

# =========================================================
# 데이터 불러오기
# =========================================================

with open(
    INPUT_FILE,
    "r",
    encoding="utf-8"
) as f:

    recipes = json.load(f)

# =========================================================
# 검사 함수
# =========================================================


def check_recipe(recipe):

    name = str(
        recipe.get("name", "")
    ).lower()

    category = recipe.get(
        "category",
        ""
    )

    old_category = str(
        recipe.get("category_original", "")
    ).lower()

    problems = []

    # =====================================================
    # 1. 면
    # =====================================================

    noodle_words = [
        "국수",
        "칼국수",
        "냉면",
        "우동",
        "쫄면",
        "비빔면",
        "파스타",
        "스파게티",
        "라면",
        "짜장면",
        "짬뽕",
        "팟타이",
        "곤약면",
        "소면",
        "푸실리",
        "마카로니"
    ]

    if any(word in name for word in noodle_words):

        if category != "면":

            problems.append(
                "면 이름인데 면으로 분류되지 않음"
            )

    # =====================================================
    # 2. 밥 / 죽
    # =====================================================

    rice_words = [
        "비빔밥",
        "볶음밥",
        "덮밥",
        "주먹밥",
        "오므라이스",
        "리조또",
        "필라프",
        "초밥",
        "죽"
    ]

    if any(word in name for word in rice_words):

        if category != "밥":

            problems.append(
                "밥/죽 이름인데 밥으로 분류되지 않음"
            )

    # =====================================================
    # 3. 국 / 찌개
    # =====================================================

    soup_words = [
        "찌개",
        "전골",
        "육개장",
        "미역국",
        "된장국",
        "콩나물국",
        "북엇국",
        "해장국",
        "갈비탕",
        "설렁탕",
        "삼계탕",
        "감자탕",
        "곰탕"
    ]

    if any(word in name for word in soup_words):

        if category != "국/찌개":

            problems.append(
                "국/찌개 이름인데 국/찌개로 분류되지 않음"
            )

    # =====================================================
    # 4. 분식
    # =====================================================

    snack_words = [
        "떡볶이",
        "라볶이",
        "김밥",
        "순대",
        "떡꼬치",
        "김말이"
    ]

    if any(word in name for word in snack_words):

        if category != "분식":

            problems.append(
                "분식 이름인데 분식으로 분류되지 않음"
            )

    # =====================================================
    # 5. 해산물 + 다른 카테고리
    # =====================================================

    seafood_words = [
        "오징어",
        "문어",
        "낙지",
        "주꾸미",
        "새우",
        "꽃게",
        "게살",
        "대게",
        "굴",
        "조개",
        "바지락",
        "홍합",
        "전복",
        "소라",
        "고등어",
        "갈치",
        "꽁치",
        "연어",
        "참치",
        "광어",
        "가자미",
        "명태",
        "동태",
        "대구",
        "생선",
        "해물",
        "해산물",
        "우렁",
        "꼬막"
    ]

    if any(word in name for word in seafood_words):

        if category in [
            "반찬",
            "디저트",
            "기타"
        ]:

            problems.append(
                "해산물 이름인데 다른 카테고리로 분류됨"
            )

    # =====================================================
    # 6. 고기 + 다른 카테고리
    # =====================================================

    meat_words = [
        "돼지고기",
        "소고기",
        "쇠고기",
        "닭고기",
        "양고기",
        "삼겹살",
        "목살",
        "불고기",
        "제육",
        "소불고기",
        "닭갈비",
        "찜닭",
        "닭볶음",
        "닭도리탕",
        "오리",
        "스테이크",
        "돈까스",
        "돈가스",
        "갈비",
        "떡갈비",
        "보쌈",
        "족발",
        "닭가슴살",
        "닭"
    ]

    if any(word in name for word in meat_words):

        if category in [
            "반찬",
            "디저트",
            "기타"
        ]:

            problems.append(
                "고기 이름인데 다른 카테고리로 분류됨"
            )

    # =====================================================
    # 7. 디저트
    # =====================================================

    dessert_words = [
        "케이크",
        "쿠키",
        "머핀",
        "타르트",
        "푸딩",
        "젤리",
        "아이스크림",
        "빙수",
        "약과",
        "한과",
        "강정",
        "양갱",
        "무스",
        "원소병",
        "라미수"
    ]

    if any(word in name for word in dessert_words):

        if category != "디저트":

            problems.append(
                "디저트 이름인데 디저트로 분류되지 않음"
            )

    # =====================================================
    # 8. 명확한 반찬
    # =====================================================

    side_words = [
        "무침",
        "나물",
        "조림",
        "장조림",
        "장아찌",
        "겉절이",
        "소박이",
        "계란말이",
        "달걀말이",
        "어묵볶음",
        "감자볶음",
        "콩나물무침"
    ]

    if any(word in name for word in side_words):

        if category not in [
            "반찬",
            "해산물",
            "고기"
        ]:

            problems.append(
                "반찬 형태인데 반찬으로 분류되지 않음"
            )

    # =====================================================
    # 9. 의심스러운 형태
    # =====================================================

    suspicious_form = [
        "구이",
        "찜",
        "롤",
        "소스",
        "카프레제"
    ]

    if any(word in name for word in suspicious_form):

        if category == "반찬":

            # 해산물/고기 이름이 같이 있으면
            # 반찬으로 자동 분류된 것을 의심

            seafood_found = any(
                word in name
                for word in seafood_words
            )

            meat_found = any(
                word in name
                for word in meat_words
            )

            if seafood_found:

                problems.append(
                    "해산물 + 구이/찜/롤/소스 형태인데 반찬으로 분류됨"
                )

            elif meat_found:

                problems.append(
                    "고기 + 구이/찜/롤/소스 형태인데 반찬으로 분류됨"
                )

    # =====================================================
    # 10. 기타로 분류된 의심 항목
    # =====================================================

    if category == "기타":

        if any(word in name for word in noodle_words):

            problems.append(
                "면인데 기타로 분류됨"
            )

        if any(word in name for word in seafood_words):

            problems.append(
                "해산물인데 기타로 분류됨"
            )

        if any(word in name for word in meat_words):

            problems.append(
                "고기인데 기타로 분류됨"
            )

    return problems

# =========================================================
# 검사 시작
# =========================================================


print()
print("=" * 60)
print("자동 분류 이상 항목 검사")
print("=" * 60)
print()

suspicious_recipes = []

for recipe in recipes:

    problems = check_recipe(recipe)

    if problems:

        suspicious_recipes.append({
            "name": recipe.get("name", ""),
            "category": recipe.get("category", ""),
            "problems": problems
        })

# =========================================================
# 결과 출력
# =========================================================

print(
    f"전체 레시피: {len(recipes)}개"
)

print(
    f"의심 레시피: {len(suspicious_recipes)}개"
)

print()

for item in suspicious_recipes:

    print("-" * 60)

    print(
        "레시피:",
        item["name"]
    )

    print(
        "현재 카테고리:",
        item["category"]
    )

    print(
        "문제:",
        ", ".join(item["problems"])
    )

# =========================================================
# JSON으로 저장
# =========================================================

with open(
    "category_check_report.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        suspicious_recipes,
        f,
        ensure_ascii=False,
        indent=2
    )

print()
print("=" * 60)
print(
    "검사 완료!"
)
print(
    "결과 파일: category_check_report.json"
)
print("=" * 60)
