document.addEventListener("DOMContentLoaded", () => {
    loadHomeFridge();
    loadHomeRecipes();
});


/* =========================================
   HOME FRIDGE
========================================= */

async function loadHomeFridge() {

    try {

        const response = await fetch("/ingredients");

        if (!response.ok) {
            throw new Error("재료 데이터를 불러오지 못했습니다.");
        }

        const ingredients = await response.json();

        updateHomeFridge(ingredients);
        updateFoodWaste(ingredients);

    } catch (error) {

        console.error("냉장고 데이터 오류:", error);

    }

}


/* =========================================
   HOME FRIDGE STATUS
========================================= */

function updateHomeFridge(ingredients) {

    const ingredientCount =
        document.getElementById("home-ingredient-count");

    const urgentCount =
        document.getElementById("home-urgent-count");

    const freshCount =
        document.getElementById("home-fresh-count");


    if (!ingredientCount || !urgentCount || !freshCount) {
        return;
    }


    let urgent = 0;
    let fresh = 0;


    ingredients.forEach(item => {

        if (item.status === "urgent") {
            urgent++;
        }

        if (item.status === "fresh") {
            fresh++;
        }

    });


    ingredientCount.textContent = ingredients.length;
    urgentCount.textContent = urgent;
    freshCount.textContent = fresh;

}


/* =========================================
   FOOD WASTE REDUCTION
========================================= */

function updateFoodWaste(ingredients) {

    const urgentList =
        document.getElementById("home-urgent-list");

    const warningList =
        document.getElementById("home-warning-list");

    const expiredList =
        document.getElementById("home-expired-list");


    if (!urgentList || !warningList || !expiredList) {
        return;
    }


    const urgentIngredients = ingredients.filter(
        item => item.status === "urgent"
    );

    const warningIngredients = ingredients.filter(
        item => item.status === "warning"
    );

    const expiredIngredients = ingredients.filter(
        item => item.status === "expired"
    );


    renderWasteList(
        urgentList,
        urgentIngredients,
        "urgent"
    );

    renderWasteList(
        warningList,
        warningIngredients,
        "warning"
    );

    renderWasteList(
        expiredList,
        expiredIngredients,
        "expired"
    );

}


/* =========================================
   WASTE LIST RENDER
========================================= */

function renderWasteList(container, ingredients, type) {

    if (ingredients.length === 0) {

        container.innerHTML = `
            <p class="waste-empty">
                현재 해당 재료가 없어요.
            </p>
        `;

        return;
    }


    container.innerHTML = ingredients.map(item => {

        let daysText = "";


        if (type === "expired") {

            daysText =
                `${Math.abs(item.days_left)}일 지남`;

        } else {

            daysText =
                `${item.days_left}일 남음`;

        }


        return `
            <div class="waste-item">

                <span class="waste-item-name">
                    ${item.name}
                </span>

                <span class="waste-item-days ${type}">
                    ${daysText}
                </span>

            </div>
        `;

    }).join("");

}


/* =========================================
   TODAY'S RECIPES
========================================= */

async function loadHomeRecipes() {

    const recipeList =
        document.getElementById("home-recipe-list");


    if (!recipeList) {
        return;
    }


    try {

        // 냉장고 재료 가져오기
        const ingredientResponse =
            await fetch("/ingredients");


        if (!ingredientResponse.ok) {
            throw new Error(
                "냉장고 재료를 불러오지 못했습니다."
            );
        }


        const ingredients =
            await ingredientResponse.json();


        // 재료 이름만 추출
        const ingredientNames =
            ingredients.map(item => item.name);


        // 냉장고가 비어있는 경우
        if (ingredientNames.length === 0) {

            recipeList.innerHTML = `
                <p class="home-recipe-empty">
                    냉장고에 재료를 추가하면
                    추천 레시피를 보여드릴게요.
                </p>
            `;

            return;
        }


        // 레시피 추천 요청
        const recipeResponse =
            await fetch("/api/recipes/recommend", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    ingredients: ingredientNames,
                    cuisine: "all"
                })

            });


        if (!recipeResponse.ok) {
            throw new Error(
                "레시피 추천에 실패했습니다."
            );
        }


        const data =
            await recipeResponse.json();


        const recipes =
            data.recipes || [];


        // 홈에서는 최대 4개
        renderHomeRecipes(
            recipes.slice(0, 4)
        );


    } catch (error) {

        console.error(
            "홈 레시피 오류:",
            error
        );


        recipeList.innerHTML = `
            <p class="home-recipe-empty">
                레시피를 불러오지 못했어요.
            </p>
        `;

    }

}


/* =========================================
   RENDER HOME RECIPES
========================================= */

function renderHomeRecipes(recipes) {

    const recipeList =
        document.getElementById("home-recipe-list");


    if (!recipeList) {
        return;
    }


    if (!recipes || recipes.length === 0) {

        recipeList.innerHTML = `
            <p class="home-recipe-empty">
                현재 냉장고 재료로 추천할 레시피가 없어요.
            </p>
        `;

        return;
    }


    recipeList.innerHTML =
        recipes.map(recipe => {

            const name =
                recipe.name ||
                recipe.title ||
                "추천 레시피";


            const image =
                recipe.image ||
                recipe.image_url ||
                "";


            return `
                <div class="home-recipe-card">

                    <div class="home-recipe-image">

                        ${image
                    ? `
                                <img
                                    src="${image}"
                                    alt="${name}"
                                >
                            `
                    : `
                                <div class="home-recipe-placeholder">
                                    🍽️
                                </div>
                            `
                }

                    </div>


                    <div class="home-recipe-info">

                        <h3>
                            ${name}
                        </h3>


                        <button
                            class="home-recipe-detail"
                            onclick="location.href='/recipe'"
                        >
                            레시피 보기 →
                        </button>

                    </div>

                </div>
            `;

        }).join("");

}