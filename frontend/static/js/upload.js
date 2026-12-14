document.addEventListener("DOMContentLoaded", () => {
    // ==============================
    // Elements
    // ==============================

    const ingredientImage = document.getElementById("ingredient-image");
    const imagePreview = document.getElementById("image-preview");
    const previewImage = document.getElementById("preview-image");

    const analyzeButton = document.getElementById("analyze-button");

    const analysisLoading = document.getElementById("analysis-loading");
    const analysisResult = document.getElementById("analysis-result");

    const resultList = document.getElementById("result-list");
    const goFridgeButton = document.getElementById("go-fridge-button");


    // ==============================
    // Selected file
    // ==============================

    let selectedFile = null;


    // ==============================
    // Image selected
    // ==============================

    ingredientImage.addEventListener("change", () => {
        const file = ingredientImage.files[0];

        if (!file) {
            return;
        }

        // 이미지 파일인지 확인
        if (!file.type.startsWith("image/")) {
            alert("이미지 파일만 선택할 수 있어요.");
            ingredientImage.value = "";
            return;
        }

        selectedFile = file;

        // 이미지 미리보기
        const imageUrl = URL.createObjectURL(file);

        previewImage.src = imageUrl;

        imagePreview.style.display = "flex";
        analysisLoading.style.display = "none";
        analysisResult.style.display = "none";

        // 이전 결과 제거
        resultList.innerHTML = "";
    });


    // ==============================
    // AI analysis
    // ==============================

    analyzeButton.addEventListener("click", async () => {

        if (!selectedFile) {
            alert("먼저 재료 사진을 선택해주세요.");
            return;
        }

        // 화면 상태 변경
        imagePreview.style.display = "none";
        analysisLoading.style.display = "block";
        analysisResult.style.display = "none";

        try {

            // FormData 생성
            const formData = new FormData();

            // app.py에서 request.files["image"]를 사용하기 때문에
            // 반드시 "image"라는 이름으로 보내야 함
            formData.append("image", selectedFile);


            // Flask 서버에 이미지 전송
            const response = await fetch("/upload", {
                method: "POST",

                headers: {
                    "Authorization": "Bearer dev-key"
                },

                body: formData
            });


            // JSON 응답 받기
            const data = await response.json();


            // 서버 오류
            if (!response.ok) {

                const errorMessage =
                    data.detail ||
                    data.error ||
                    "재료 분석 중 오류가 발생했어요.";

                throw new Error(errorMessage);
            }


            // ==============================
            // AI 결과
            // ==============================

            const ingredients = data.ingredients || [];


            // 로딩 숨기기
            analysisLoading.style.display = "none";

            // 결과 화면 보이기
            analysisResult.style.display = "block";


            // 결과가 없는 경우
            if (ingredients.length === 0) {

                resultList.innerHTML = `
                    <div class="empty-result">
                        <p>😢 사진에서 재료를 찾지 못했어요.</p>
                        <span>
                            사진을 조금 더 밝게 찍거나
                            재료가 잘 보이도록 다시 시도해주세요.
                        </span>
                    </div>
                `;

                return;
            }


            // 결과 출력
            renderIngredients(ingredients);

        } catch (error) {

            console.error("Upload error:", error);

            analysisLoading.style.display = "none";
            analysisResult.style.display = "block";

            resultList.innerHTML = `
                <div class="error-result">
                    <p>⚠️ 재료 분석에 실패했어요.</p>
                    <span>${escapeHtml(error.message)}</span>
                </div>
            `;
        }
    });


    // ==============================
    // Render ingredients
    // ==============================

    function renderIngredients(ingredients) {

        resultList.innerHTML = "";

        ingredients.forEach((ingredient) => {

            const name = ingredient.name || "알 수 없는 재료";
            const expirationDate = ingredient.expiration_date || "";

            const statusInfo = calculateExpiration(expirationDate);


            const item = document.createElement("div");

            item.className = `result-item ${statusInfo.className}`;


            item.innerHTML = `
                <div class="result-item-icon">
                    ${getIngredientIcon(name)}
                </div>

                <div class="result-item-info">

                    <h3>${escapeHtml(name)}</h3>

                    <p class="expiration-date">
                        유통기한: ${escapeHtml(expirationDate)}
                    </p>

                </div>

                <div class="result-item-status ${statusInfo.className}">

                    <strong>
                        ${statusInfo.label}
                    </strong>

                    <span>
                        ${statusInfo.text}
                    </span>

                </div>
            `;


            resultList.appendChild(item);
        });
    }


    // ==============================
    // Calculate expiration status
    // ==============================

    function calculateExpiration(dateString) {

        if (!dateString) {
            return {
                className: "unknown",
                label: "확인 필요",
                text: "유통기한 확인 필요"
            };
        }

        const parts = dateString.split("-");

        if (parts.length !== 3) {
            return {
                className: "unknown",
                label: "확인 필요",
                text: "날짜 확인 필요"
            };
        }

        const year = Number(parts[0]);
        const month = Number(parts[1]);
        const day = Number(parts[2]);

        const expiration = new Date(year, month - 1, day);
        const today = new Date();

        today.setHours(0, 0, 0, 0);
        expiration.setHours(0, 0, 0, 0);

        const difference = expiration.getTime() - today.getTime();
        const daysLeft = Math.ceil(difference / (1000 * 60 * 60 * 24));

        // 이미 지난 경우 (CSS: .result-item.danger -> 레드/경고)
        if (daysLeft < 0) {
            return {
                className: "danger",
                label: "유통기한 지남",
                text: `${Math.abs(daysLeft)}일 지남`
            };
        }

        // 3일 이하 (CSS: .result-item.urgent -> 오렌지 포인트 강조)
        if (daysLeft <= 3) {
            return {
                className: "urgent",
                label: "임박",
                text: `D-${daysLeft}`
            };
        }

        // 7일 이하 (CSS: .result-item.warning -> 연노랑/주의)
        if (daysLeft <= 7) {
            return {
                className: "warning",
                label: "주의",
                text: `${daysLeft}일 남음`
            };
        }

        // 8일 이상 (CSS: .result-item.safe -> 신선)
        return {
            className: "safe",
            label: "신선",
            text: `${daysLeft}일 남음`
        };
    }


    // ==============================
    // Ingredient icon
    // ==============================

    function getIngredientIcon(name) {

        const icons = {

            "사과": "🍎",
            "바나나": "🍌",
            "오렌지": "🍊",
            "레몬": "🍋",
            "딸기": "🍓",

            "토마토": "🍅",
            "당근": "🥕",
            "감자": "🥔",
            "양파": "🧅",
            "마늘": "🧄",
            "브로콜리": "🥦",
            "양배추": "🥬",
            "오이": "🥒",
            "버섯": "🍄",
            "옥수수": "🌽",

            "계란": "🥚",
            "달걀": "🥚",
            "닭고기": "🍗",
            "소고기": "🥩",
            "돼지고기": "🥩",
            "생선": "🐟",
            "연어": "🐟",
            "새우": "🍤",

            "우유": "🥛",
            "치즈": "🧀",
            "요거트": "🥛",

            "두부": "🍱",
            "쌀": "🍚",
            "빵": "🍞",
            "파스타": "🍝",
            "국수": "🍜"
        };


        return icons[name] || "🥗";
    }


    // ==============================
    // Go to fridge
    // ==============================

    goFridgeButton.addEventListener("click", () => {

        window.location.href = "/fridge";

    });


    // ==============================
    // HTML escape
    // ==============================

    function escapeHtml(value) {

        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

});