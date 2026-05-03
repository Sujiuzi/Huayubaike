import requests
import time

from models import insert_flower, search_flowers
from baidu_baike import lookup_flower as baidu_lookup

WIKIPEDIA_API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
HEADERS = {"User-Agent": "FlowerPedia/1.0 (Educational; contact@example.com)"}
PLANT_KEYWORDS = [
    "flower", "plant", "species", "botanical", "native", "genus", "family",
    "flowering", "garden", "ornamental", "wildflower", "herb", "shrub", "tree",
    "perennial", "annual", "bloom", "petal", "pollinator", "horticulture",
    "花", "植物", "花卉"
]

_last_call = 0


def lookup_flower(name):
    """Search Wikipedia for a flower; return a flower dict or None."""
    global _last_call

    # Polite delay
    elapsed = time.time() - _last_call
    if elapsed < 1.0:
        time.sleep(1.0 - elapsed)

    try:
        resp = requests.get(
            WIKIPEDIA_API + requests.utils.quote(name),
            headers=HEADERS,
            timeout=8,
        )
        _last_call = time.time()

        if resp.status_code != 200:
            return None

        data = resp.json()

        if data.get("type") == "disambiguation":
            return _try_disambiguation(data, name)

        return _validate_and_store(data)

    except (requests.RequestException, ValueError):
        _last_call = time.time()
        return None


def _try_disambiguation(data, original_name):
    """Try to resolve a disambiguation page."""
    return None


def _validate_and_store(data):
    title = data.get("title", "")
    extract = data.get("extract", "")
    extract_html = data.get("extract_html", "")

    if len(extract) < 80:
        return None

    # Check if it's plant-related
    text_lower = (extract + extract_html).lower()
    if not any(kw in text_lower for kw in PLANT_KEYWORDS):
        return None

    thumbnail = data.get("thumbnail", {})
    image_url = thumbnail.get("source", "") if thumbnail else ""
    content_urls = data.get("content_urls", {})
    desktop = content_urls.get("desktop", {})
    wikipedia_url = desktop.get("page", "")

    flower_id = insert_flower(
        name=title,
        name_en=title,
        description=extract,
        image_url=image_url,
        wikipedia_url=wikipedia_url,
    )

    return {
        "id": flower_id if flower_id else 0,
        "name": title,
        "name_en": title,
        "scientific_name": "",
        "description": extract,
        "image_url": image_url,
        "family": "",
        "origin": "",
        "blooming_season": "",
        "wikipedia_url": wikipedia_url,
        "from_wikipedia": True,
    }


def search_or_lookup(query):
    """Search local DB first, then Baidu Baike, then Wikipedia."""
    local = search_flowers(query)
    if local:
        return local

    # Try Baidu Baike first
    result = baidu_lookup(query)
    if result:
        return [result]

    # Fall back to Wikipedia
    result = lookup_flower(query)
    if result:
        return [result]

    # Try with "flower" suffix on Wikipedia
    result2 = lookup_flower(f"{query} flower")
    if result2:
        return [result2]

    return []
