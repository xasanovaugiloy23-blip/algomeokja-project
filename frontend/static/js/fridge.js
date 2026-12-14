document.addEventListener("DOMContentLoaded", () => {
    loadIngredients();
    setupAddIngredientModal();
});

// ==========================================
// 전체 재료 데이터
// ==========================================

let allIngredients = [];

// ==========================================
// 재료 불러오기
// ==========================================

async function loadIngredients() {
    try {
        const response = await fetch("/ingredients");

        if (!response.ok) {
            throw new Error("재료 정보를 가져오지 못했습니다.");
        }

        const ingredients = await response.json();

        console.log("냉장고 재료:", ingredients);

        allIngredients = ingredients;

        // 화면 업데이트
        updateSummary(ingredients);
        displayUrgentIngredients(ingredients);
        loadUrgentReason(ingredients);
        displayIngredients(ingredients);

        // 카테고리 버튼 연결
        setupCategoryTabs();

    } catch (error) {
        console.error("냉장고 데이터를 불러오는 중 오류:", error);
    }

}

// ==========================================
// 상단 요약 숫자 업데이트
// ==========================================

function updateSummary(ingredients) {

    const summaryCards =
        document.querySelectorAll(".summary-card");

    if (summaryCards.length < 2) {
        return;
    }


    // ==========================================
    // 전체 재료 수량
    // ==========================================

    const totalQuantity =
        ingredients.reduce((total, ingredient) => {

            return total + Number(
                ingredient.quantity || 1
            );

        }, 0);


    // ==========================================
    // 3일 이하 남은 재료 수량
    // ==========================================

    const urgentQuantity =
        ingredients.reduce((total, ingredient) => {

            const days = ingredient.days_left;

            // 오늘 포함 3일 이하인 재료만 계산
            if (
                days !== null &&
                days !== undefined &&
                days >= 0 &&
                days <= 3
            ) {
                return total + Number(
                    ingredient.quantity || 1
                );
            }

            return total;

        }, 0);


    // ==========================================
    // 전체 재료 숫자
    // ==========================================

    const totalNumber =
        summaryCards[0].querySelector("strong");

    if (totalNumber) {
        totalNumber.textContent = totalQuantity;
    }


    // ==========================================
    // 곧 만료되는 재료 숫자
    // ==========================================

    // ==========================================
    // 곧 만료되는 재료 숫자
    // ==========================================

    const urgentNumber =
        summaryCards[1].querySelector("strong");

    if (urgentNumber) {
        urgentNumber.textContent = urgentQuantity;
    }


    // ==========================================
    // 추천 가능한 레시피 숫자 업데이트 (추가된 부분)
    // ==========================================

    // ==========================================
    // 추천 가능한 레시피 숫자 업데이트
    // ==========================================

    const recipeNumber =
        document.getElementById("recommended-recipe-count") || 
        (summaryCards[2] ? summaryCards[2].querySelector("strong") : null);

    if (recipeNumber) {
        loadRecommendedRecipeCount(recipeNumber);
    }

}

// ==========================================
// 재료 표시
// ==========================================

function displayIngredients(ingredients) {

    const ingredientGrid =
        document.querySelector(".ingredient-grid");

    if (!ingredientGrid) {
        return;
    }


    ingredientGrid.innerHTML = "";


    // 냉장고가 비어있는 경우
    if (ingredients.length === 0) {

        ingredientGrid.innerHTML = `
        <div class="empty-fridge">
            <div class="empty-icon">🧊</div>

            <h3>냉장고가 비어 있어요</h3>

            <p>
                재료를 추가해서 나만의 냉장고를 만들어보세요.
            </p>
        </div>
    `;

        return;
    }


    // 재료 카드 생성
    ingredients.forEach((ingredient) => {

        const card = createIngredientCard(ingredient);

        ingredientGrid.appendChild(card);

    });

}


// ==========================================
// 먼저 먹어야 할 재료 표시
// ==========================================

function displayUrgentIngredients(ingredients) {

    const urgentList =
        document.getElementById("urgent-ingredient-list");

    if (!urgentList) {
        return;
    }

    // 3일 이하 재료만 선택
    const urgentIngredients =
        ingredients
            .filter(ingredient => {

                const days =
                    ingredient.days_left;

                return (
                    days !== null &&
                    days !== undefined &&
                    days >= 0 &&
                    days <= 3
                );

            })
            .sort((a, b) =>
                a.days_left - b.days_left
            );


    // 임박 재료가 없는 경우
    if (urgentIngredients.length === 0) {

        urgentList.innerHTML = `
            <div class="urgent-empty">
                <span>✨</span>
                <p>지금은 먼저 먹어야 할 재료가 없어요.</p>
            </div>
        `;

        return;
    }


    // AI 추천 이유 영역
    const aiReason =
        window.urgentAIReason || "";

    const aiReasonHTML =
        aiReason
            ? `
                <div class="urgent-ai-reason">
                    <span>✨</span>
                    <p>${escapeHtml(aiReason)}</p>
                </div>
            `
            : "";



    // 임박 재료 표시
    urgentList.innerHTML =
        aiReasonHTML +
        urgentIngredients
            .map(ingredient => {

                const days =
                    ingredient.days_left;

                const status =
                    getStatusClass(ingredient);

                let text = "";

                if (days === 0) {
                    text = "오늘까지";
                } else if (days === 1) {
                    text = "1일 남음";
                } else {
                    text = `${days}일 남음`;
                }

                return `
                    <div
                        class="urgent-ingredient-item ${status}"
                        data-name="${escapeHtml(ingredient.name)}"
                    >

                        <div class="urgent-ingredient-icon">
                            ${getIngredientIcon(ingredient.name)}
                        </div>

                        <div class="urgent-ingredient-info">

                            <strong>
                                ${escapeHtml(ingredient.name)}
                            </strong>

                            <span>
                                ${ingredient.quantity || 1}개
                            </span>

                        </div>

                        <div class="urgent-ingredient-days">
                            ${text}
                        </div>

                    </div>
                `;

            })
            .join("");
}

// ==========================================
// AI 먼저 먹을 재료 추천 이유 가져오기
// ==========================================

async function loadUrgentReason(ingredients) {

    const urgentIngredients =
        ingredients.filter(ingredient => {

            const days =
                ingredient.days_left;

            return (
                days !== null &&
                days !== undefined &&
                days >= 0 &&
                days <= 3
            );

        });


    if (urgentIngredients.length === 0) {
        return;
    }


    try {

        const response =
            await fetch(
                "/api/ingredients/urgent-reason",
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        ingredients: urgentIngredients.map(
                            ingredient => ({
                                name: ingredient.name,
                                days_left: ingredient.days_left,
                                quantity: ingredient.quantity || 1
                            })
                        )
                    })
                }
            );


        if (!response.ok) {

            throw new Error(
                "AI 추천을 가져오지 못했습니다."
            );

        }


        const data =
            await response.json();


        console.log(
            "AI 먼저 먹을 재료 추천:",
            data.reason
        );


        // 나중에 화면에 표시할 수 있도록 저장
        window.urgentAIReason =
            data.reason || "";
        
        const reason =
            data.reason || "";

        if (reason) {

            let aiBox =
                document.getElementById(
                    "urgent-ai-reason"
                );

            if (!aiBox) {

                aiBox =
                    document.createElement("div");

                aiBox.id =
                    "urgent-ai-reason";

                aiBox.className =
                    "urgent-ai-reason";

                const urgentList =
                    document.getElementById(
                        "urgent-ingredient-list"
                    );

                if (urgentList) {

                    urgentList.parentElement.insertBefore(
                        aiBox,
                        urgentList
                    );

                }

            }

            aiBox.innerHTML = `
                <span class="urgent-ai-icon">✨</span>
                <p>${escapeHtml(reason)}</p>
            `;
        }


    } catch (error) {

        console.error(
            "AI 추천 이유 오류:",
            error
        );

        window.urgentAIReason = "";

    }

}


// ==========================================
// 재료 카드 생성
// ==========================================

function createIngredientCard(ingredient) {

    const card = document.createElement("article");

    card.className = "fridge-ingredient-card";

    const statusClass =
        getStatusClass(ingredient);

    card.classList.add(statusClass);


    const statusText =
        getStatusText(ingredient);

    const icon =
        getIngredientIcon(ingredient.name);


    card.innerHTML = `

        <div class="ingredient-image">
            ${icon}
        </div>

        <div class="ingredient-info">

            <div class="ingredient-title">

                <h3>
                    ${escapeHtml(ingredient.name)}
                </h3>

                <span class="quantity">
                    ${ingredient.quantity || 1}개
                </span>

            </div>

            <p class="expiration ${statusClass}">
                ${statusText}
            </p>

        </div>

        <button
            class="delete-button"
            aria-label="${escapeHtml(ingredient.name)} 삭제"
        >
            ×
        </button>
    `;


    // ==============================
    // 카드 클릭 → 구매 기록 보기
    // ==============================

    card.addEventListener("click", (event) => {

        // 삭제 버튼을 누른 경우에는
        // 카드 클릭 기능 실행하지 않음
        if (
            event.target.closest(".delete-button")
        ) {
            return;
        }

        showIngredientBatches(ingredient);

    });


    // ==============================
    // 삭제 버튼
    // ==============================

    const deleteButton =
        card.querySelector(".delete-button");

    deleteButton.addEventListener("click", (event) => {

        event.stopPropagation();

        deleteIngredient(ingredient);

    });


    return card;

}

// ==========================================
// 유통기한 상태
// ==========================================

function getStatusClass(ingredient) {

    const days = ingredient.days_left;


    if (days === null || days === undefined) {
        return "unknown";
    }


    // 이미 지난 경우
    if (days < 0) {
        return "expired";
    }


    // 3일 이하
    if (days <= 3) {
        return "danger";
    }


    // 4~7일
    if (days <= 7) {
        return "warning";
    }


    // 8일 이상
    return "safe";

}

// ==========================================
// 유통기한 텍스트
// ==========================================

function getStatusText(ingredient) {

    const days = ingredient.days_left;


    if (days === null || days === undefined) {
        return "유통기한 확인 필요";
    }


    if (days < 0) {
        return "유통기한 만료";
    }


    if (days === 0) {
        return "주의 임박 · 오늘까지";
    }


    if (days <= 3) {
        return `주의 임박 · ${days}일 남음`;
    }


    if (days <= 7) {
        return `곧 만료 · ${days}일 남음`;
    }


    return `신선 · ${days}일 남음`;

}

// ==========================================
// 카테고리
// ==========================================

function getIngredientCategory(name) {

    const fruit = [
        "사과",
        "바나나",
        "오렌지",
        "레몬",
        "딸기",
        "포도",
        "배",
        "복숭아",
        "키위",
        "수박",
        "멜론",
        "망고",
        "파인애플"
    ];


    const vegetable = [
        "토마토",
        "당근",
        "감자",
        "양파",
        "마늘",
        "브로콜리",
        "양배추",
        "오이",
        "버섯",
        "시금치",
        "호박",
        "옥수수",
        "고추",
        "파프리카",
        "상추",
        "가지",
        "무"
    ];


    const meat = [
        "닭고기",
        "소고기",
        "돼지고기",
        "양고기",
        "생선",
        "연어",
        "참치",
        "고등어",
        "새우",
        "오징어"
    ];


    const dairy = [
        "우유",
        "치즈",
        "요거트",
        "버터",
        "생크림"
    ];


    if (fruit.includes(name)) {
        return "과일";
    }


    if (vegetable.includes(name)) {
        return "채소";
    }


    if (meat.includes(name)) {
        return "육류";
    }


    if (dairy.includes(name)) {
        return "유제품";
    }


    return "기타";

}

// ==========================================
// 카테고리 버튼
// ==========================================

function setupCategoryTabs() {

    const categoryButtons =
        document.querySelectorAll(".category");


    categoryButtons.forEach((button) => {

        // 이미 이벤트가 연결되어 있다면
        // 중복 연결 방지
        if (button.dataset.connected === "true") {
            return;
        }


        button.dataset.connected = "true";


        button.addEventListener("click", () => {

            const category =
                button.textContent.trim();


            // active 변경
            categoryButtons.forEach((btn) => {
                btn.classList.remove("active");
            });


            button.classList.add("active");


            // 전체
            if (category === "전체") {

                displayIngredients(allIngredients);

                return;
            }


            // 선택한 카테고리만
            const filteredIngredients =
                allIngredients.filter((ingredient) => {

                    return getIngredientCategory(
                        ingredient.name
                    ) === category;

                });


            displayIngredients(filteredIngredients);

        });

    });

}

// ==========================================
// 재료 아이콘
// ==========================================

function getIngredientIcon(name) {

    const icons = {

        "토마토": "🍅",
        "사과": "🍎",
        "바나나": "🍌",
        "오렌지": "🍊",
        "레몬": "🍋",
        "딸기": "🍓",
        "포도": "🍇",
        "배": "🍐",
        "복숭아": "🍑",
        "키위": "🥝",
        "수박": "🍉",
        "망고": "🥭",

        "당근": "🥕",
        "감자": "🥔",
        "양파": "🧅",
        "마늘": "🧄",
        "브로콜리": "🥦",
        "양배추": "🥬",
        "오이": "🥒",
        "버섯": "🍄",
        "옥수수": "🌽",
        "고추": "🌶️",
        "파프리카": "🫑",

        "계란": "🥚",
        "달걀": "🥚",

        "우유": "🥛",
        "치즈": "🧀",
        "요거트": "🥛",
        "버터": "🧈",

        "닭고기": "🍗",
        "소고기": "🥩",
        "돼지고기": "🥩",
        "생선": "🐟",
        "연어": "🐟",
        "참치": "🐟",
        "새우": "🦐",
        "오징어": "🦑",

        "빵": "🍞",
        "쌀": "🍚",
        "파스타": "🍝",
        "국수": "🍜",
        "두부": "🍱"

    };


    return icons[name] || "🥬";

}

// ==========================================
// 재료 전체 삭제
// ==========================================

async function deleteIngredient(ingredient) {

    const name =
        ingredient.name || "이 재료";

    const quantity =
        ingredient.quantity || 1;

    const confirmed =
        confirm(
            `${name} ${quantity}개를 냉장고에서 모두 삭제할까요?`
        );


    if (!confirmed) {
        return;
    }


    try {

        const ids =
            ingredient.ids || [ingredient.id];


        // 모든 구매 기록 삭제
        for (const id of ids) {

            const response =
                await fetch(
                    `/ingredients/${id}`,
                    {
                        method: "DELETE"
                    }
                );


            if (!response.ok) {

                throw new Error(
                    "재료 삭제에 실패했습니다."
                );

            }

        }


        // 삭제 후 DB 다시 불러오기
        await loadIngredients();


    } catch (error) {

        console.error(
            "재료 전체 삭제 오류:",
            error
        );


        alert(
            "재료를 삭제하지 못했습니다."
        );

    }

}

// ==========================================
// HTML 문자 보호
// ==========================================

function escapeHtml(value) {

    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");

}

// ==========================================
// 재료 추가 모달
// ==========================================

function setupAddIngredientModal() {

    const addButton =
        document.getElementById("add-ingredient-button");

    const modal =
        document.getElementById("ingredient-modal");

    const closeButton =
        document.getElementById("modal-close-button");

    const aiButton =
        document.getElementById("ai-add-button");

    const manualButton =
        document.getElementById("manual-add-button");


    const barcodeButton =
        document.getElementById("barcode-add-button");


    // 필요한 요소가 없으면 종료
    if (
        !addButton ||
        !modal ||
        !closeButton
    ) {
        console.error("재료 추가 모달 요소를 찾을 수 없습니다.");
        return;
    }


    // 재료 추가 버튼
    addButton.addEventListener("click", () => {

        modal.classList.add("show");

    });


    // 닫기 버튼
    closeButton.addEventListener("click", () => {

        modal.classList.remove("show");

    });


    // 모달 바깥쪽 클릭
    modal.addEventListener("click", (event) => {

        if (event.target === modal) {

            modal.classList.remove("show");

        }

    });


    // ESC 키로 닫기
    document.addEventListener("keydown", (event) => {

        if (
            event.key === "Escape" &&
            modal.classList.contains("show")
        ) {

            modal.classList.remove("show");

        }

    });


    // AI 추가
    if (aiButton) {

        aiButton.addEventListener("click", () => {

            window.location.href = "/upload";

        });

    }

    // 바코드 추가
    if (barcodeButton) {
        barcodeButton.addEventListener("click", () => {
            window.location.href = "/barcode-expiration-test";
        });
    }


    // 직접 입력
    if (manualButton) {
        manualButton.addEventListener("click", () => {
            const addMethodContainer =
                document.querySelector(".add-method-container");

            const manualForm =
                document.getElementById("manual-form");

            if (addMethodContainer && manualForm) {
                addMethodContainer.style.display = "none";
                manualForm.classList.add("show");
            }
        });
    }


    const manualBackButton =
        document.getElementById("manual-back-button");

    if (manualBackButton) {
        manualBackButton.addEventListener("click", () => {
            const addMethodContainer =
                document.querySelector(".add-method-container");

            const manualForm =
                document.getElementById("manual-form");

            if (addMethodContainer && manualForm) {
                manualForm.classList.remove("show");
                addMethodContainer.style.display = "flex";
            }
        });
    }

    const manualSaveButton =
        document.getElementById("manual-save-button");

    if (manualSaveButton) {
        manualSaveButton.addEventListener("click", async () => {

            const name =
                document.getElementById("ingredient-name").value.trim();

            const expirationDate =
                document.getElementById("expiration-date").value;

            const quantity =
                parseInt(
                    document.getElementById("ingredient-quantity").value,
                    10
                );

            // 입력값 확인
            if (!name) {
                alert("재료 이름을 입력해주세요.");
                return;
            }

            if (!expirationDate) {
                alert("유통기한을 선택해주세요.");
                return;
            }

            if (!quantity || quantity < 1) {
                alert("수량은 1개 이상 입력해주세요.");
                return;
            }

            try {
                const response = await fetch("/ingredients", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        name: name,
                        expiration_date: expirationDate,
                        quantity: quantity
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    alert(data.error || "재료 추가에 실패했습니다.");
                    return;
                }

                alert("재료가 냉장고에 추가되었습니다! 🥳");

                // 입력값 초기화
                document.getElementById("ingredient-name").value = "";
                document.getElementById("expiration-date").value = "";
                document.getElementById("ingredient-quantity").value = "1";

                // 폼 닫기
                const manualForm =
                    document.getElementById("manual-form");

                const modal =
                    document.getElementById("ingredient-modal");

                manualForm.classList.remove("show");
                modal.classList.remove("show");

                // 냉장고 목록 새로 불러오기
                loadIngredients();

            } catch (error) {
                console.error("재료 추가 오류:", error);
                alert("서버와 연결할 수 없습니다.");
            }
        });
    }
}

// ==========================================
// 구매 기록 보기
// ==========================================


function showIngredientBatches(ingredient) {

    const batches =
        ingredient.batches || [];


    if (batches.length === 0) {

        alert("구매 기록이 없습니다.");

        return;

    }


    // 기존 모달이 있다면 삭제
    const oldModal =
        document.getElementById("batch-detail-modal");

    if (oldModal) {
        oldModal.remove();
    }


    const batchItems =
        batches.map((batch, index) => {

            const days =
                calculateDaysLeft(
                    batch.expiration_date
                );

            const status =
                getBatchStatus(days);

            return `
                <div class="batch-item ${status.className}">

                    <div class="batch-number">
                        구매 기록 ${index + 1}
                    </div>

                    <div class="batch-main">

                        <strong>
                            ${batch.quantity}개
                        </strong>

                        <span>
                            유통기한
                            ${formatDate(batch.expiration_date)}
                        </span>

                    </div>

                    <div class="batch-status ${status.className}">
                        ${status.text}
                    </div>

                    <div class="batch-actions">

                        <button
                            class="batch-decrease-btn"
                            data-id="${batch.id}"
                        >
                            − 1개
                        </button>

                        <button
                            class="batch-delete-btn"
                            data-id="${batch.id}"
                        >
                            이 기록 삭제
                        </button>

                    </div>

                </div>
            `;

        }).join("");


    const modal =
        document.createElement("div");

    modal.id = "batch-detail-modal";

    modal.className = "batch-detail-modal";


    modal.innerHTML = `

        <div class="batch-detail-content">

            <button
                class="batch-modal-close"
                id="batch-modal-close"
            >
                ×
            </button>

            <div class="batch-header">

                <div class="batch-icon">
                    ${getIngredientIcon(ingredient.name)}
                </div>

                <div>
                    <p class="eyebrow">
                        INGREDIENT DETAILS
                    </p>

                    <h2>
                        ${escapeHtml(ingredient.name)}
                    </h2>

                    <p>
                        총 ${ingredient.quantity}개
                    </p>
                </div>

            </div>

            <div class="batch-list">

                ${batchItems}

            </div>

        </div>
    `;


    document.body.appendChild(modal);


    // =========================
    // 닫기
    // =========================

    document
        .getElementById("batch-modal-close")
        .addEventListener("click", () => {

            modal.remove();

        });


    // =========================
    // 수량 1개 감소
    // =========================

    modal
        .querySelectorAll(".batch-decrease-btn")
        .forEach(button => {

            button.addEventListener(
                "click",
                async () => {

                    const id =
                        button.dataset.id;

                    try {

                        const response =
                            await fetch(
                                `/ingredients/${id}/decrease`,
                                {
                                    method: "PATCH"
                                }
                            );

                        const result =
                            await response.json();

                        if (!response.ok) {

                            alert(
                                result.error ||
                                "수량 감소에 실패했습니다."
                            );

                            return;
                        }

                        // 최신 데이터 다시 불러오기
                        await loadIngredients();

                        // 최신 재료 정보 가져오기
                        const updatedIngredient =
                            allIngredients.find(
                                item => item.name === ingredient.name
                            );

                        // 최신 정보로 모달 다시 표시
                        if (updatedIngredient) {
                            modal.remove();
                            showIngredientBatches(updatedIngredient);
                        }

                    } catch (error) {

                        console.error(
                            "수량 감소 오류:",
                            error
                        );

                        alert(
                            "수량 감소 중 오류가 발생했습니다."
                        );

                    }

                }
            );

        });


    // =========================
    // 구매 기록 전체 삭제
    // =========================

    modal
        .querySelectorAll(".batch-delete-btn")
        .forEach(button => {

            button.addEventListener(
                "click",
                async () => {

                    const id =
                        button.dataset.id;

                    const confirmed =
                        confirm(
                            "이 구매 기록을 삭제할까요?"
                        );

                    if (!confirmed) {
                        return;
                    }

                    try {

                        const response =
                            await fetch(
                                `/ingredients/${id}`,
                                {
                                    method: "DELETE"
                                }
                            );

                        const result =
                            await response.json();

                        if (!response.ok) {

                            alert(
                                result.error ||
                                "삭제에 실패했습니다."
                            );

                            return;
                        }

                        // 최신 데이터 다시 불러오기
                        await loadIngredients();

                        // 최신 재료 정보 가져오기
                        const updatedIngredient =
                            allIngredients.find(
                                item => item.name === ingredient.name
                            );

                        // 남은 구매 기록이 있으면 모달 유지
                        if (
                            updatedIngredient &&
                            updatedIngredient.batches &&
                            updatedIngredient.batches.length > 0
                        ) {

                            modal.remove();

                            showIngredientBatches(
                                updatedIngredient
                            );

                        } else {

                            // 모든 구매 기록이 삭제된 경우
                            modal.remove();

                        }

                    } catch (error) {

                        console.error(
                            "구매 기록 삭제 오류:",
                            error
                        );

                        alert(
                            "삭제 중 오류가 발생했습니다."
                        );

                    }

                }
            );

        });


    // =========================
    // 모달 바깥 클릭
    // =========================

    modal.addEventListener(
        "click",
        (event) => {

            if (event.target === modal) {

                modal.remove();

            }

        }
    );


    // =========================
    // ESC
    // =========================

    document.addEventListener(
        "keydown",
        function closeBatchModal(event) {

            if (
                event.key === "Escape" &&
                document.getElementById(
                    "batch-detail-modal"
                )
            ) {

                modal.remove();

                document.removeEventListener(
                    "keydown",
                    closeBatchModal
                );

            }

        }
    );

}


// ==========================================
// 날짜 계산
// ==========================================

function calculateDaysLeft(dateString) {

    if (!dateString) {
        return null;
    }

    try {

        const today =
            new Date();

        today.setHours(0, 0, 0, 0);


        const expiration =
            new Date(dateString);

        expiration.setHours(0, 0, 0, 0);


        return Math.round(
            (expiration - today) /
            (1000 * 60 * 60 * 24)
        );

    } catch (error) {

        return null;

    }

}


// ==========================================
// 구매 기록 상태
// ==========================================

function getBatchStatus(days) {

    if (days === null) {

        return {
            className: "unknown",
            text: "유통기한 확인 필요"
        };

    }


    if (days < 0) {

        return {
            className: "expired",
            text: "유통기한 만료"
        };

    }


    if (days === 0) {

        return {
            className: "danger",
            text: "⚠️ 오늘까지"
        };

    }


    if (days <= 3) {

        return {
            className: "danger",
            text: `⚠️ ${days}일 남음`
        };

    }


    if (days <= 7) {

        return {
            className: "warning",
            text: `🟡 ${days}일 남음`
        };

    }


    return {
        className: "safe",
        text: `🟢 ${days}일 남음`
    };

}


// ==========================================
// 날짜 표시
// ==========================================

function formatDate(dateString) {

    if (!dateString) {
        return "유통기한 없음";
    }

    const date =
        new Date(dateString);

    if (isNaN(date.getTime())) {
        return dateString;
    }

    return `${date.getMonth() + 1}월 ${date.getDate()}일`;

}

// ==========================================
// 추천 레시피 개수 백엔드 연동 (추가된 함수)
// ==========================================

async function loadRecommendedRecipeCount(targetElement) {
    try {
        // 백엔드의 추천 레시피 API 호출
        const response = await fetch("/api/recipes/recommend");

        if (!response.ok) {
            throw new Error("추천 레시피 정보를 가져오지 못했습니다.");
        }

        const data = await response.json();

        // data가 배열이면 length, 객체 내 recipes/data 등이 있으면 해당 length 사용
        const count = Array.isArray(data) 
            ? data.length 
            : (data.recipes?.length || data.count || 0);

        targetElement.textContent = count;

    } catch (error) {
        console.error("추천 레시피 개수 로드 오류:", error);
        // 에러 발생 시 기본값 0 표시
        targetElement.textContent = "0";
    }
}
