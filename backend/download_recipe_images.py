import json
import re
import os
import requests
from urllib.parse import urlparse

JSON_FILE = "recipes_external.json"
IMAGE_DIR = "../frontend/static/images/recipes"

os.makedirs(IMAGE_DIR, exist_ok=True)

with open(JSON_FILE, encoding="utf-8") as f:
    recipes = json.load(f)

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

downloaded = 0
skipped = 0
failed = 0

for recipe in recipes:
    image_url = recipe.get("image", "")

    # Markdown [텍스트](URL) 형식에서 실제 URL 추출
    match = re.search(r"\]\((https?://[^)]+)\)", image_url)
    if match:
        image_url = match.group(1)

    if not image_url.startswith(("http://", "https://")):
        skipped += 1
        continue

    filename = os.path.basename(urlparse(image_url).path)
    if not filename:
        skipped += 1
        continue

    filepath = os.path.join(IMAGE_DIR, filename)

    # 기존 사진은 덮어쓰지 않음
    if os.path.exists(filepath):
        skipped += 1
        continue

    try:
        response = session.get(image_url, timeout=15)
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").lower()
        if "image/" not in content_type or not response.content:
            failed += 1
            continue

        with open(filepath, "wb") as f:
            f.write(response.content)

        downloaded += 1
        if downloaded % 20 == 0:
            print(f"다운로드 완료: {downloaded}개")

    except Exception as e:
        failed += 1
        print(f"실패: {recipe.get('name')} - {e}")

print("\n작업 결과")
print("다운로드:", downloaded)
print("기존 파일 또는 건너뜀:", skipped)
print("실패:", failed)
print("저장 폴더:", os.path.abspath(IMAGE_DIR))
