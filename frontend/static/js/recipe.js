document.addEventListener("DOMContentLoaded", () => {
    const fridgeIngredients = document.getElementById("fridge-ingredients");
    const fridgeDisplay = document.getElementById("fridge-display");
    const fridgeDoor = document.getElementById("fridge-door");

    if (fridgeDoor && fridgeDisplay) {
        fridgeDoor.addEventListener("click", () => {
            fridgeDisplay.classList.add("is-open");
        });
    }


    const recipeGrid = document.getElementById("recipe-grid");
    const recipeCount = document.getElementById("recipe-count");

    const recipeSearchInput = document.getElementById("recipe-search-input");
    const recipeSearchButton = document.getElementById("recipe-search-button");

    const loadingBox = document.getElementById("recipe-loading");
    const errorBox = document.getElementById("recipe-error");
    const emptyBox = document.getElementById("recipe-empty");
    // ==============================
    // 레시피 검색
    // ==============================

    async function searchRecipes() {
        const keyword = recipeSearchInput.value.trim();

        if (!keyword) {
            alert("검색할 레시피를 입력해주세요.");
            return;
        }

        try {
            loadingBox.style.display = "flex";
            recipeGrid.innerHTML = "";

            errorBox.style.display = "none";
            emptyBox.style.display = "none";

            // 전체 레시피 가져오기
            const params = new URLSearchParams();

            params.append("cuisine", selectedCuisine);
            params.append("category", selectedCategory);

            const response = await fetch(
                `/api/recipes/all?${params.toString()}`
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || "레시피를 불러오지 못했습니다."
                );
            }

            // 검색어가 들어간 레시피만 찾기
            const allRecipes = data.recipes || [];

            recipes = allRecipes.filter(recipe => {

                const name =
                    recipe.name || "";

                const ingredients =
                    recipe.ingredients || [];

                const searchText =
                    [
                        name,
                        ...ingredients
                    ]
                        .join(" ")
                        .toLowerCase();

                return searchText.includes(
                    keyword.toLowerCase()
                );
            });

            displayRecipes();

            // 검색 결과가 없으면
            if (recipes.length === 0) {
                showEmpty(
                    `"${keyword}" 검색 결과가 없습니다.`
                );
            }

        } catch (error) {
            console.error(
                "레시피 검색 오류:",
                error
            );

            loadingBox.style.display = "none";
            errorBox.style.display = "block";

            const errorMessage =
                document.getElementById(
                    "recipe-error-message"
                );

            if (errorMessage) {
                errorMessage.textContent =
                    "레시피 검색 중 문제가 발생했어요.";
            }

        } finally {
            loadingBox.style.display = "none";
        }
    }


    if (recipeSearchButton) {
        recipeSearchButton.addEventListener(
            "click",
            searchRecipes
        );
    }


    if (recipeSearchInput) {
        recipeSearchInput.addEventListener(
            "keydown",
            (event) => {

                if (event.key === "Enter") {
                    searchRecipes();
                }

            }
        );
    }

    const cuisineButtons = document.querySelectorAll(".cuisine-button");

    const recipeModal = document.getElementById("recipe-modal");
    const recipeDetail = document.getElementById("recipe-detail");
    const recipeModalClose = document.getElementById("recipe-modal-close");

    const youtubeModal =
        document.getElementById("youtube-modal");

    const youtubeIframe =
        document.getElementById("youtube-iframe");

    const youtubeModalClose =
        document.getElementById("youtube-modal-close");

    let selectedCuisine = "all";
    let selectedCategory = "all";
    let fridgeItems = [];
    let recipes = [];


    // =====================================================
    // 내 냉장고 맞춤 추천
    // =====================================================

    async function loadRecommendations() {

        const recommendationGrid =
            document.getElementById("recommendation-grid");

        const recommendationEmpty =
            document.getElementById("recommendation-empty");

        if (!recommendationGrid) return;

        recommendationGrid.innerHTML = `
            <div class="loading-text">
                냉장고 재료를 분석해서 추천하고 있어요...
            </div>
        `;

        if (recommendationEmpty) {
            recommendationEmpty.style.display = "none";
        }

        try {

            const ingredients =
                fridgeItems.map(item => ({
                    name: item.name,
                    quantity: item.quantity || 1,
                    days_left: item.days_left,
                    status: item.status
                }));

            if (ingredients.length === 0) {

                recommendationGrid.innerHTML = "";

                if (recommendationEmpty) {
                    recommendationEmpty.style.display = "block";
                }

                return;
            }

            const response =
                await fetch("/api/recipes/recommend", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        ingredients: ingredients,
                        cuisine: "all",
                        category: "all"
                    })
                });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail ||
                    data.message ||
                    "추천 레시피를 불러오지 못했습니다."
                );
            }

            const recommendedRecipes =
                data.recipes || [];

            console.log(
                "🔥 맞춤 추천 레시피:",
                recommendedRecipes
            );

            if (recommendedRecipes.length === 0) {

                recommendationGrid.innerHTML = `
                    <div class="loading-text">
                        현재 냉장고 재료로 만들 수 있는
                        추천 레시피가 없어요.
                    </div>
                `;

                return;
            }

            recommendationGrid.innerHTML = "";

            recommendedRecipes.forEach(recipe => {

                const card =
                    createRecipeCard(recipe);

                if (card) {
                    recommendationGrid.appendChild(card);
                }

            });

        } catch (error) {

            console.error(
                "❌ 맞춤 추천 오류:",
                error
            );

            recommendationGrid.innerHTML = `
                <div class="loading-text">
                    추천 레시피를 불러오지 못했어요.
                </div>
            `;
        }
    }


    /* =====================================================
    냉장고 재료 + 맞춤 추천 레시피 불러오기
    ===================================================== */

    async function loadRecipes() {

        try {

            // =========================================
            // 1. 냉장고 재료 가져오기
            // =========================================

            const ingredientResponse =
                await fetch("/ingredients");

            if (!ingredientResponse.ok) {
                throw new Error(
                    "냉장고 재료를 불러오지 못했습니다."
                );
            }

            fridgeItems =
                await ingredientResponse.json();


            // =========================================
            // 2. 냉장고 재료 표시
            // =========================================

            displayFridgeIngredients();


            // =========================================
            // 3. 맞춤 추천 레시피 가져오기
            // =========================================

            await loadRecommendations();


        } catch (error) {

            console.error(
                "맞춤 추천 불러오기 오류:",
                error
            );

            showError(
                error.message
            );
        }
    }

    

    async function loadAllRecipes() {

        try {

            showLoading();

            const params = new URLSearchParams();

            params.append("cuisine", selectedCuisine);
            params.append("category", selectedCategory);

            const response = await fetch(
                `/api/recipes/all?${params.toString()}`
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || "레시피를 불러오지 못했습니다."
                );
            }

            recipes = data.recipes || [];

            displayRecipes();

        } catch (error) {

            console.error(
                "전체 레시피 불러오기 오류:",
                error
            );

            showError(
                "전체 레시피를 불러오지 못했어요."
            );
        }
    }

    

    // 추천 페이지 처음 열 때 실행
    if (document.getElementById("recommendation-grid")) {
        loadRecipes();
    } else if (document.getElementById("recipe-grid")) {
        loadAllRecipes();
    }





    /* =====================================================
       냉장고 재료 표시
    ===================================================== */

    function displayFridgeIngredients() {
        if (!fridgeIngredients) return;

        fridgeIngredients.innerHTML = "";

        if (!fridgeItems || fridgeItems.length === 0) {
            fridgeIngredients.innerHTML = `
                <span class="ingredient-chip">
                    냉장고가 비어 있어요
                </span>
            `;
            return;
        }

        fridgeItems.forEach(item => {
            const chip = document.createElement("span");

            chip.className = "ingredient-chip";

            chip.textContent =
                item.quantity && item.quantity > 1
                    ? `${item.name} ${item.quantity}`
                    : item.name;

            fridgeIngredients.appendChild(chip);
        });
    }


    /* =====================================================
       추천 레시피 카드 표시
    ===================================================== */

    function displayRecipes() {
        hideAllStates();

        if (!recipeGrid) return;

        recipeGrid.innerHTML = "";

        if (!recipes || recipes.length === 0) {
            showEmpty("현재 만들 수 있는 추천 레시피가 없습니다.");
            updateRecipeCount(0);
            return;
        }

        updateRecipeCount(recipes.length);

        recipes.forEach(recipe => {
            const card = createRecipeCard(recipe);
            recipeGrid.appendChild(card);
        });
    }


    /* =====================================================
       레시피 카드 생성
    ===================================================== */

    function createRecipeCard(recipe) {
        const card = document.createElement("article");

        card.className = "recipe-card";

        const name = recipe.name || "이름 없는 레시피";
        const image = recipe.image || "";
        const ingredients = recipe.ingredients || [];

        const matchedIngredients =
            recipe.matched_ingredients || [];

        const missingIngredients =
            recipe.missing_ingredients || [];

        const matchRatio =
            Number(recipe.match_ratio || 0);

        console.log(
            "임박 재료 개수:",
            recipe.name,
            recipe.urgent_matched_count
        );

        const matchPercent =
            Math.round(matchRatio * 100);

        // 임박 재료 해결 개수
        const urgentMatchedCount =
            Number(recipe.urgent_matched_count || 0);

        let urgentBadgeHTML = "";

        if (urgentMatchedCount > 0) {

            urgentBadgeHTML = `
                <div class="urgent-recipe-badge">
                    🔥 임박 재료 ${urgentMatchedCount}개 해결
                </div>
            `;
        }

        const status = getRecipeStatus(
            missingIngredients.length,
            matchRatio
        );

        let imageHTML;

        if (image) {
            imageHTML = `
                <img
                    src="${escapeHTML(image)}"
                    alt="${escapeHTML(name)}"
                    class="recipe-image"
                    loading="lazy"
                    onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';"
                >
                <div
                    class="recipe-image-placeholder"
                    style="display:none;"
                >
                    🍳
                </div>
            `;
        } else {
            imageHTML = `
                <div class="recipe-image-placeholder">
                    🍳
                </div>
            `;
        }


        const matchedHTML = matchedIngredients.length > 0
            ? matchedIngredients
                .map(item => `
                    <span class="recipe-ingredient-tag">
                        ${escapeHTML(item)}
                    </span>
                `)
                .join("")
            : `
                <span class="recipe-ingredient-tag">
                    매칭된 재료 없음
                </span>
            `;


        const missingHTML = missingIngredients.length > 0
            ? missingIngredients
                .map(item => `
                    <span class="recipe-ingredient-tag missing">
                        ${escapeHTML(item)}
                    </span>
                `)
                .join("")
            : "";


        card.innerHTML = `
            <div class="recipe-image-wrapper">

                ${imageHTML}

                <span class="recipe-status ${status.className}">
                    ${status.text}
                </span>

            </div>

            <div class="recipe-card-content">

                ${urgentBadgeHTML}

                <h3 class="recipe-card-title">
                    ${escapeHTML(name)}
                </h3>

                <div class="recipe-card-meta">

                    <span>
                        재료 ${ingredients.length}개
                    </span>

                    ${recipe.area
                ? `
                                <span class="recipe-card-meta-dot"></span>
                                <span>${escapeHTML(recipe.area)}</span>
                              `
                : ""
            }

                </div>


                <div class="recipe-match-area">

                    <div class="recipe-match-title">
                        내 냉장고에 있는 재료
                    </div>

                    <div class="recipe-ingredient-list">
                        ${matchedHTML}
                    </div>

                </div>


                ${missingIngredients.length > 0
                ? `
                            <div class="recipe-match-area">

                                <div class="recipe-match-title">
                                    추가로 필요한 재료
                                </div>

                                <div class="recipe-ingredient-list">
                                    ${missingHTML}
                                </div>

                            </div>
                          `
                : ""
            }


                <div class="recipe-match-progress">

                    <div class="recipe-match-progress-top">

                        <span class="recipe-match-progress-label">
                            재료 매칭률
                        </span>

                        <span class="recipe-match-percent">
                            ${matchPercent}%
                        </span>

                    </div>

                    <div class="recipe-progress-bar">

                        <div
                            class="recipe-progress-fill"
                            style="width: ${Math.min(matchPercent, 100)}%;"
                        ></div>

                    </div>

                </div>


                <button
                    type="button"
                    class="recipe-detail-button"
                >
                    레시피 자세히 보기 →
                </button>

            </div>
        `;


        const detailButton =
            card.querySelector(".recipe-detail-button");

        detailButton.addEventListener("click", () => {
            openRecipeModal(recipe);
        });


        return card;
    }


    /* =====================================================
       레시피 상태
    ===================================================== */

    function getRecipeStatus(missingCount, ratio) {

        if (missingCount === 0) {
            return {
                text: "바로 만들 수 있어요 ✓",
                className: ""
            };
        }

        if (missingCount === 1) {
            return {
                text: "재료 1개만 더 필요해요",
                className: "warning"
            };
        }

        if (ratio >= 0.7) {
            return {
                text: "거의 만들 수 있어요",
                className: "warning"
            };
        }

        return {
            text: `재료 ${missingCount}개가 더 필요해요`,
            className: "danger"
        };
    }


    /* =====================================================
       레시피 개수
    ===================================================== */

    function updateRecipeCount(count) {

        if (!recipeCount) return;

        recipeCount.innerHTML = `
            추천 레시피 <strong>${count}</strong>개
        `;
    }


    /* =====================================================
       한식 / 외국식 / 전체
    ===================================================== */

    // cuisineButtons.forEach(button => {

    //     button.addEventListener("click", () => {

    //         const cuisine =
    //             button.dataset.cuisine;

    //         if (!cuisine) return;

    //         selectedCuisine = cuisine;


    //         cuisineButtons.forEach(btn => {
    //             btn.classList.remove("active");
    //         });

    //         button.classList.add("active");


    //         loadRecipes();
    //     });

    // });

    // ==============================
    // 음식 카테고리 버튼
    // ==============================

    const categoryButtons = document.querySelectorAll(
        ".recipe-category-button"
    );

    categoryButtons.forEach(button => {

        button.addEventListener("click", () => {

            const category = button.dataset.category;

            if (!category) return;


            // =================================
            // 외국식
            // =================================

            if (category === "외국식") {

                selectedCuisine = "foreign";
                selectedCategory = "all";

            } else {

                // =================================
                // 일반 음식 카테고리
                // =================================

                selectedCuisine = "all";
                selectedCategory = category;
            }


            // =================================
            // 버튼 active
            // =================================

            categoryButtons.forEach(btn => {
                btn.classList.remove("active");
            });

            button.classList.add("active");


            // =================================
            // 레시피 불러오기
            // =================================

            loadAllRecipes();

        });

    });



    function translateIngredientToKorean(item) {

        const ingredientMap = {

            // =====================================================
            // 계란 / 유제품
            // =====================================================

            "egg": "계란",
            "eggs": "계란",
            "egg yolk": "계란",
            "egg yolks": "계란",
            "egg white": "계란",
            "egg whites": "계란",

            "milk": "우유",
            "whole milk": "우유",
            "skim milk": "우유",
            "semi skimmed milk": "우유",

            "cheese": "치즈",
            "cheddar": "치즈",
            "cheddar cheese": "치즈",
            "mozzarella": "치즈",
            "mozzarella cheese": "치즈",
            "parmesan": "치즈",
            "parmesan cheese": "치즈",
            "grated cheese": "치즈",

            "yogurt": "요거트",
            "yoghurt": "요거트",
            "natural yoghurt": "요거트",
            "greek yogurt": "요거트",
            "greek yoghurt": "요거트",

            "butter": "버터",
            "unsalted butter": "버터",
            "salted butter": "버터",

            "cream": "생크림",
            "heavy cream": "생크림",
            "whipping cream": "생크림",
            "double cream": "생크림",
            "single cream": "생크림",


            // =====================================================
            // 닭고기
            // =====================================================

            "chicken": "닭",
            "chicken breast": "닭",
            "chicken breasts": "닭",
            "chicken thigh": "닭",
            "chicken thighs": "닭",
            "chicken leg": "닭",
            "chicken legs": "닭",
            "chicken wing": "닭",
            "chicken wings": "닭",
            "chicken drumstick": "닭",
            "chicken drumsticks": "닭",
            "chicken fillet": "닭",
            "chicken fillets": "닭",
            "chicken pieces": "닭",
            "chicken stock": "닭육수",
            "chicken broth": "닭육수",


            // =====================================================
            // 소고기
            // =====================================================

            "beef": "소고기",
            "ground beef": "소고기",
            "minced beef": "소고기",
            "beef mince": "소고기",
            "mixed beef cuts": "소고기",
            "beef steak": "소고기",
            "beef steaks": "소고기",
            "steak": "소고기",
            "steaks": "소고기",
            "beef tenderloin": "소고기",
            "beef sirloin": "소고기",
            "beef chuck": "소고기",
            "beef ribs": "소고기",
            "beef stock": "소고기 육수",
            "beef broth": "소고기 육수",


            // =====================================================
            // 돼지고기
            // =====================================================

            "pork": "돼지고기",
            "pork tenderloin": "돼지고기",
            "pork loin": "돼지고기",
            "pork shoulder": "돼지고기",
            "pork belly": "삼겹살",
            "minced pork": "돼지고기",
            "ground pork": "돼지고기",
            "pork mince": "돼지고기",
            "pork chops": "돼지고기",
            "pork chop": "돼지고기",
            "bacon": "베이컨",
            "bacon strips": "베이컨",
            "ham": "햄",


            // =====================================================
            // 해산물 / 생선
            // =====================================================

            "salmon": "연어",
            "salmon fillet": "연어",
            "salmon fillets": "연어",
            "smoked salmon": "연어",

            "tuna": "참치",
            "tuna steak": "참치",
            "canned tuna": "참치",

            "shrimp": "새우",
            "shrimps": "새우",
            "prawn": "새우",
            "prawns": "새우",
            "king prawns": "새우",

            "fish": "생선",
            "white fish": "생선",
            "cod": "생선",
            "cod fillet": "생선",
            "haddock": "생선",
            "tilapia": "생선",
            "mackerel": "고등어",
            "sardine": "정어리",
            "sardines": "정어리",

            "squid": "오징어",
            "squid rings": "오징어",

            "octopus": "문어",

            "mussel": "홍합",
            "mussels": "홍합",

            "clam": "조개",
            "clams": "조개",

            "scallop": "가리비",
            "scallops": "가리비",


            // =====================================================
            // 토마토
            // =====================================================

            "tomato": "토마토",
            "tomatoes": "토마토",
            "cherry tomato": "토마토",
            "cherry tomatoes": "토마토",
            "plum tomato": "토마토",
            "plum tomatoes": "토마토",
            "canned tomato": "토마토",
            "canned tomatoes": "토마토",
            "tomato paste": "토마토 페이스트",
            "tomato puree": "토마토 퓨레",
            "tomato sauce": "토마토 소스",


            // =====================================================
            // 양파
            // =====================================================

            "onion": "양파",
            "onions": "양파",
            "red onion": "양파",
            "red onions": "양파",
            "white onion": "양파",
            "yellow onion": "양파",
            "shallot": "샬롯",
            "shallots": "샬롯",


            // =====================================================
            // 마늘 / 생강
            // =====================================================

            "garlic": "마늘",
            "garlic clove": "마늘",
            "garlic cloves": "마늘",
            "minced garlic": "마늘",
            "crushed garlic": "마늘",

            "ginger": "생강",
            "fresh ginger": "생강",
            "ground ginger": "생강",
            "ginger root": "생강",


            // =====================================================
            // 뿌리채소
            // =====================================================

            "potato": "감자",
            "potatoes": "감자",
            "baby potatoes": "감자",
            "new potatoes": "감자",

            "sweet potato": "고구마",
            "sweet potatoes": "고구마",

            "carrot": "당근",
            "carrots": "당근",

            "beetroot": "비트",
            "beet": "비트",
            "beets": "비트",

            "radish": "무",
            "radishes": "무",

            "turnip": "순무",
            "turnips": "순무",


            // =====================================================
            // 일반 채소
            // =====================================================

            "cucumber": "오이",
            "cucumbers": "오이",

            "broccoli": "브로콜리",

            "cauliflower": "콜리플라워",

            "cabbage": "양배추",
            "red cabbage": "적양배추",

            "lettuce": "상추",
            "romaine lettuce": "로메인 상추",

            "spinach": "시금치",
            "baby spinach": "시금치",

            "mushroom": "버섯",
            "mushrooms": "버섯",
            "button mushroom": "버섯",
            "button mushrooms": "버섯",
            "shiitake mushroom": "버섯",
            "shiitake mushrooms": "버섯",
            "oyster mushroom": "버섯",
            "oyster mushrooms": "버섯",

            "pumpkin": "호박",
            "zucchini": "호박",
            "courgette": "호박",

            "eggplant": "가지",
            "aubergine": "가지",

            "celery": "셀러리",

            "asparagus": "아스파라거스",

            "green beans": "그린빈",
            "green bean": "그린빈",

            "peas": "완두콩",
            "pea": "완두콩",

            "beans": "콩",
            "bean": "콩",

            "bean sprouts": "콩나물",

            "corn": "옥수수",
            "sweetcorn": "옥수수",
            "sweet corn": "옥수수",
            "corn kernels": "옥수수",


            // =====================================================
            // 고추
            // =====================================================

            "chili": "고추",
            "chilli": "고추",
            "chili pepper": "고추",
            "chilli pepper": "고추",
            "green chili": "고추",
            "green chilli": "고추",
            "red chili": "고추",
            "red chilli": "고추",
            "hot pepper": "고추",
            "hot peppers": "고추",
            "jalapeno": "할라피뇨",
            "jalapeno pepper": "할라피뇨",


            // =====================================================
            // 파프리카 / 피망
            // =====================================================

            "bell pepper": "파프리카",
            "bell peppers": "파프리카",
            "red pepper": "파프리카",
            "green pepper": "파프리카",
            "yellow pepper": "파프리카",
            "orange pepper": "파프리카",
            "red bell pepper": "파프리카",
            "green bell pepper": "파프리카",
            "yellow bell pepper": "파프리카",
            "romano pepper": "파프리카",


            // =====================================================
            // 파 / 허브
            // =====================================================

            "spring onion": "파",
            "spring onions": "파",
            "green onion": "파",
            "green onions": "파",
            "scallion": "파",
            "scallions": "파",

            "leek": "대파",
            "leeks": "대파",

            "parsley": "파슬리",
            "fresh parsley": "파슬리",
            "dried parsley": "파슬리",

            "basil": "바질",
            "fresh basil": "바질",
            "dried basil": "바질",

            "oregano": "오레가노",
            "dried oregano": "오레가노",

            "thyme": "타임",
            "fresh thyme": "타임",
            "dried thyme": "타임",

            "rosemary": "로즈마리",
            "fresh rosemary": "로즈마리",
            "dried rosemary": "로즈마리",

            "mint": "민트",
            "fresh mint": "민트",
            "dried mint": "민트",

            "coriander": "고수",
            "cilantro": "고수",


            // =====================================================
            // 과일
            // =====================================================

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

            "nectarine": "천도복숭아",
            "nectarines": "천도복숭아",

            "kiwi": "키위",
            "kiwis": "키위",

            "watermelon": "수박",

            "melon": "멜론",
            "melons": "멜론",

            "mango": "망고",
            "mangoes": "망고",
            "mangos": "망고",

            "blueberry": "블루베리",
            "blueberries": "블루베리",

            "raspberry": "라즈베리",
            "raspberries": "라즈베리",

            "lime": "라임",
            "limes": "라임",

            "avocado": "아보카도",
            "avocados": "아보카도",


            // =====================================================
            // 쌀 / 곡물
            // =====================================================

            "rice": "밥",
            "sushi rice": "밥",
            "cooked rice": "밥",
            "white rice": "밥",
            "brown rice": "현미",

            "flour": "밀가루",
            "plain flour": "밀가루",
            "all purpose flour": "밀가루",
            "all-purpose flour": "밀가루",

            "cornflour": "옥수수전분",
            "corn flour": "옥수수전분",
            "cornstarch": "옥수수전분",

            "starch": "전분",


            // =====================================================
            // 면 / 파스타
            // =====================================================

            "noodles": "면",
            "noodle": "면",

            "ramen": "라면",
            "instant noodles": "라면",

            "udon": "우동",

            "pasta": "파스타",
            "spaghetti": "파스타",
            "penne": "파스타",
            "macaroni": "마카로니",
            "linguine": "파스타",
            "fettuccine": "파스타",
            "lasagne": "라자냐",
            "lasagna": "라자냐",

            "rice noodles": "쌀국수",
            "vermicelli": "쌀국수",


            // =====================================================
            // 빵
            // =====================================================

            "bread": "식빵",
            "white bread": "식빵",
            "wholemeal bread": "통밀빵",
            "whole wheat bread": "통밀빵",

            "baguette": "바게트",

            "bun": "빵",
            "buns": "빵",

            "breadcrumbs": "빵가루",
            "bread crumbs": "빵가루",


            // =====================================================
            // 두부 / 콩
            // =====================================================

            "tofu": "두부",
            "firm tofu": "두부",
            "silken tofu": "순두부",

            "soybean": "콩",
            "soybeans": "콩",
            "beans": "콩",
            "bean": "콩",

            "chickpeas": "병아리콩",
            "chickpea": "병아리콩",

            "lentils": "렌틸콩",
            "lentil": "렌틸콩",


            // =====================================================
            // 햄 / 소시지
            // =====================================================

            "sausage": "소시지",
            "sausages": "소시지",

            "chorizo": "초리조",


            // =====================================================
            // 김 / 김치 / 해조류
            // =====================================================

            "nori": "김",

            "kimchi": "김치",

            "seaweed": "미역",
            "wakame": "미역",

            "dried seaweed": "김",


            // =====================================================
            // 장류 / 소스
            // =====================================================

            "soy sauce": "간장",
            "light soy sauce": "간장",
            "dark soy sauce": "간장",

            "soy bean paste": "된장",
            "soybean paste": "된장",

            "gochujang": "고추장",

            "ketchup": "케첩",
            "tomato ketchup": "케첩",

            "mayonnaise": "마요네즈",
            "mayo": "마요네즈",

            "mustard": "머스터드",
            "dijon mustard": "디종 머스터드",

            "vinegar": "식초",
            "white vinegar": "식초",
            "rice vinegar": "식초",
            "balsamic vinegar": "발사믹 식초",

            "hot sauce": "핫소스",

            "worcestershire sauce": "우스터소스",


            // =====================================================
            // 설탕 / 소금 / 후추
            // =====================================================

            "salt": "소금",
            "sea salt": "소금",
            "table salt": "소금",

            "sugar": "설탕",
            "brown sugar": "흑설탕",
            "caster sugar": "설탕",
            "white sugar": "설탕",

            "black pepper": "후추",
            "ground black pepper": "후추",
            "black peppercorns": "후추",
            "peppercorns": "후추",

            "white pepper": "백후추",


            // =====================================================
            // 기름
            // =====================================================

            "oil": "식용유",
            "vegetable oil": "식용유",
            "sunflower oil": "식용유",
            "canola oil": "카놀라유",

            "olive oil": "올리브유",
            "extra virgin olive oil": "올리브유",

            "sesame oil": "참기름",
            "perilla oil": "들기름",


            // =====================================================
            // 견과류 / 씨앗
            // =====================================================

            "peanut": "땅콩",
            "peanuts": "땅콩",

            "almond": "아몬드",
            "almonds": "아몬드",

            "walnut": "호두",
            "walnuts": "호두",

            "cashew": "캐슈넛",
            "cashews": "캐슈넛",

            "sesame": "참깨",
            "sesame seeds": "참깨",

            "sunflower seeds": "해바라기씨",


            // =====================================================
            // 기타 자주 나오는 재료
            // =====================================================

            "honey": "꿀",

            "water": "물",

            "lemon juice": "레몬즙",
            "lime juice": "라임즙",

            "coconut milk": "코코넛밀크",
            "coconut": "코코넛",

            "curry powder": "카레가루",
            "curry": "카레",

            "paprika": "파프리카가루",
            "paprika powder": "파프리카가루",

            "vanilla": "바닐라",
            "vanilla extract": "바닐라 익스트랙",

            "stock": "육수",
            "vegetable stock": "채소 육수",
            "vegetable broth": "채소 육수",

            "chicken broth": "닭육수",
            "chicken stock": "닭육수",

            "beef broth": "소고기 육수",
            "beef stock": "소고기 육수"
        };


        const key =
            String(item)
                .trim()
                .toLowerCase();

        return ingredientMap[key] || item;
    }

    /* =====================================================
   레시피 상세 모달
===================================================== */

    async function openRecipeModal(recipe) {

        if (!recipeModal || !recipeDetail) return;

        const name = recipe.name || "레시피";

        const image = recipe.image || "";

        const ingredients =
            recipe.ingredients || [];

        const matchedIngredients =
            recipe.matched_ingredients || [];

        const missingIngredients =
            recipe.missing_ingredients || [];


        /* =====================================================
           전체 필요한 재료
        ===================================================== */

        let ingredientsHTML = "";

        ingredients.forEach(item => {

            ingredientsHTML += `
                <span class="recipe-detail-ingredient">
                    ${escapeHTML(item)}
                </span>
            `;

        });


        /* =====================================================
   레시피 이미지 영역
===================================================== */

        let imageHTML = "";

        if (image) {

            imageHTML = `
                <img
                    src="${escapeHTML(image)}"
                    alt="${escapeHTML(name)}"
                    class="recipe-detail-image"
                >
            `;

        }



        /* =====================================================
           모달 기본 내용
        ===================================================== */

        recipeDetail.innerHTML = `

            ${imageHTML}


            <h2>
                ${escapeHTML(name)}
            </h2>


            <!-- 전체 필요한 재료 -->

            <div class="recipe-detail-section">

                <h3>
                    필요한 재료
                </h3>

                <div class="recipe-detail-ingredients">

                    ${ingredientsHTML}

                </div>

            </div>


            <!-- 냉장고에 있는 재료 -->

            ${matchedIngredients.length > 0
                ? `
                    <div class="recipe-detail-section">

                        <h3>
                            ✓ 가지고 있는 재료
                        </h3>

                        <div class="recipe-detail-ingredients">

                            ${matchedIngredients
                    .map(item => `
                                    <span class="recipe-detail-ingredient">
                                        ${escapeHTML(item)}
                                    </span>
                                `)
                    .join("")}

                        </div>

                    </div>
                  `
                : ""
            }


            <!-- 냉장고에 없는 재료 -->

            ${missingIngredients.length > 0
                ? `
                    <div class="recipe-detail-section">

                        <h3>
                            🛒 추가로 필요한 재료
                        </h3>

                        <div class="recipe-detail-ingredients">

                            ${missingIngredients
                    .map(item => `
                                    <span
                                        class="recipe-detail-ingredient"
                                        style="background:#f7f0ec;color:#9a6c60;"
                                    >
                                        ${escapeHTML(item)}
                                    </span>
                                `)
                    .join("")}

                        </div>

                    </div>
                  `
                : ""
            }


            <!-- AI 한국어 조리법 -->

            <div class="recipe-detail-section">

                <h3>
                    만드는 방법
                </h3>

                <p id="recipe-instructions-content">
                    AI가 한국어 조리법을 준비하고 있어요...
                </p>

            </div>



            ${recipe.youtube_link
                ? `
                    <div class="recipe-detail-section youtube-section">

                        <button
                            type="button"
                            class="youtube-watch-button"
                            id="youtube-watch-button"
                        >
                            ▶ YouTube 영상 보기
                        </button>

                    </div>
                `
                : ""
            }


            <div class="recipe-detail-section cook-section">

                <button
                    type="button"
                    class="cook-button"
                    id="cook-button"
                >
                    🍳 요리했어요
                </button>

            </div>
        `;


        /* =====================================================
           모달 열기
        ===================================================== */

        recipeModal.classList.add("show");

        document.body.style.overflow = "hidden";




        /* =====================================================
   YouTube 영상 버튼
===================================================== */

        const youtubeWatchButton =
            document.getElementById("youtube-watch-button");

        if (youtubeWatchButton && recipe.youtube_link) {

            youtubeWatchButton.addEventListener(
                "click",
                () => {
                    openYouTubeModal(recipe.youtube_link);
                }
            );

        }

        const cookButton =
            document.getElementById("cook-button");

        if (cookButton) {

            cookButton.addEventListener(
                "click",
                async () => {

                    const confirmed =
                        confirm(
                            "이 레시피를 요리했나요?\n냉장고의 해당 재료가 1개씩 차감됩니다."
                        );

                    if (!confirmed) {
                        return;
                    }

                    try {

                        for (const ingredientName of matchedIngredients) {

                            const fridgeItem =
                                fridgeItems.find(
                                    item =>
                                        item.name === ingredientName &&
                                        item.quantity > 0
                                );

                            if (!fridgeItem) {
                                continue;
                            }

                            const batch =
                                fridgeItem.batches
                                    ?.slice()
                                    .sort(
                                        (a, b) =>
                                            (a.expiration_date || "9999-12-31")
                                                .localeCompare(
                                                    b.expiration_date || "9999-12-31"
                                                )
                                    )[0];

                            if (!batch) {
                                continue;
                            }

                            await fetch(
                                `/ingredients/${batch.id}/decrease`,
                                {
                                    method: "PATCH"
                                }
                            );
                        }

                        alert("요리 완료! 냉장고 재료를 차감했어요 🍳");

                        await loadRecipes();

                        closeRecipeModal();

                    } catch (error) {

                        console.error(
                            "재료 차감 오류:",
                            error
                        );

                        alert(
                            "재료 차감 중 오류가 발생했습니다."
                        );

                    }

                }
            );

        }


        /* =====================================================
           AI 한국어 조리법 생성
        ===================================================== */

        const instructionsContent =
            document.getElementById(
                "recipe-instructions-content"
            );


        try {

            const response = await fetch(
                "/api/recipes/instructions",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({

                        name: name,

                        ingredients: ingredients,

                        language: "한국어"

                    })
                }
            );


            if (!response.ok) {

                throw new Error(
                    "조리법을 불러오지 못했습니다."
                );

            }


            const data =
                await response.json();


            if (!data.instructions) {

                throw new Error(
                    "조리법이 없습니다."
                );

            }


            if (instructionsContent) {

                instructionsContent.innerHTML =
                    escapeHTML(data.instructions)
                        .replace(/\n/g, "<br>");

            }


        } catch (error) {

            console.error(
                "AI 조리법 생성 오류:",
                error
            );


            if (instructionsContent) {

                instructionsContent.textContent =
                    "조리법을 불러오지 못했어요. 잠시 후 다시 시도해주세요.";

            }

        }

    }


    /* =====================================================
       모달 닫기
    ===================================================== */

    function closeRecipeModal() {

        if (!recipeModal) return;

        recipeModal.classList.remove("show");

        document.body.style.overflow = "";
    }


    if (recipeModalClose) {
        recipeModalClose.addEventListener(
            "click",
            closeRecipeModal
        );
    }


    if (recipeModal) {

        recipeModal.addEventListener(
            "click",
            event => {

                if (event.target === recipeModal) {
                    closeRecipeModal();
                }

            }
        );

    }


    document.addEventListener(
        "keydown",
        event => {

            if (event.key === "Escape") {
                closeRecipeModal();
            }

        }
    );


    /* =====================================================
       Loading / Error / Empty
    ===================================================== */

    function showLoading() {

        hideAllStates();

        if (loadingBox) {
            loadingBox.style.display = "flex";
        }

        if (recipeGrid) {
            recipeGrid.innerHTML = "";
        }
    }


    function showEmpty(message) {

        hideAllStates();

        if (emptyBox) {

            const paragraph =
                emptyBox.querySelector("p");

            if (paragraph) {
                paragraph.textContent = message;
            }

            emptyBox.style.display = "block";
        }
    }


    function showError(message) {

        hideAllStates();

        if (errorBox) {

            const paragraph =
                errorBox.querySelector("p");

            if (paragraph) {
                paragraph.textContent =
                    message || "오류가 발생했습니다.";
            }

            errorBox.style.display = "block";
        }
    }


    function hideAllStates() {

        if (loadingBox) {
            loadingBox.style.display = "none";
        }

        if (errorBox) {
            errorBox.style.display = "none";
        }

        if (emptyBox) {
            emptyBox.style.display = "none";
        }
    }


    /* =====================================================
   YouTube 영상 모달
===================================================== */

    function openYouTubeModal(url) {

        if (!youtubeModal || !youtubeIframe || !url) {
            return;
        }

        let videoId = "";

        try {

            const youtubeURL =
                new URL(url);

            if (
                youtubeURL.hostname.includes("youtube.com")
            ) {

                videoId =
                    youtubeURL.searchParams.get("v");

            } else if (
                youtubeURL.hostname.includes("youtu.be")
            ) {

                videoId =
                    youtubeURL.pathname.substring(1);

            }

        } catch (error) {

            console.error(
                "YouTube 링크 오류:",
                error
            );

            return;
        }


        if (!videoId) {

            console.error(
                "YouTube 영상 ID를 찾을 수 없습니다."
            );

            return;
        }


        youtubeIframe.src =
            `https://www.youtube.com/embed/${videoId}?autoplay=1`;


        youtubeModal.classList.add("show");

    }


    function closeYouTubeModal() {

        if (!youtubeModal || !youtubeIframe) {
            return;
        }

        youtubeModal.classList.remove("show");

        // 영상을 멈추기 위해 iframe 초기화
        youtubeIframe.src = "";

    }


    if (youtubeModalClose) {

        youtubeModalClose.addEventListener(
            "click",
            closeYouTubeModal
        );

    }


    if (youtubeModal) {

        youtubeModal.addEventListener(
            "click",
            event => {

                if (
                    event.target === youtubeModal ||
                    event.target.classList.contains(
                        "youtube-modal-overlay"
                    )
                ) {

                    closeYouTubeModal();

                }

            }
        );

    }


    document.addEventListener(
        "keydown",
        event => {

            if (
                event.key === "Escape" &&
                youtubeModal &&
                youtubeModal.classList.contains("show")
            ) {

                closeYouTubeModal();

            }

        }
    );


    /* =====================================================
       HTML 안전 처리
    ===================================================== */

    function escapeHTML(value) {

        if (value === null || value === undefined) {
            return "";
        }

        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

});