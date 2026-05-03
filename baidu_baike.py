"""Baidu Baike scraper for flower encyclopedia data."""

import re
import time
import requests
from bs4 import BeautifulSoup

from models import insert_flower

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}
BAIKE_ITEM_URL = "https://baike.baidu.com/item/"

_last_call = 0


def _rate_limit():
    global _last_call
    elapsed = time.time() - _last_call
    if elapsed < 1.5:
        time.sleep(1.5 - elapsed)
    _last_call = time.time()


def lookup_flower(name):
    """Try to fetch flower info from Baidu Baike. Returns dict or None."""
    _rate_limit()

    try:
        url = BAIKE_ITEM_URL + requests.utils.quote(name)
        resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        _last_call = time.time()

        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # Check it's a valid plant/flower page
        title_tag = soup.select_one("h1")
        if not title_tag:
            return None
        title = title_tag.get_text(strip=True)

        # Try to get the summary paragraph
        summary = ""
        para_el = soup.select_one(".lemma-summary, .para, [class*='summary']")
        if para_el:
            summary = para_el.get_text(strip=True)

        # Fallback: meta description
        if not summary or len(summary) < 50:
            meta = soup.select_one("meta[name='description']")
            if meta:
                desc = meta.get("content", "")
                if len(desc) > 50:
                    summary = desc

        if len(summary) < 50:
            return None

        # Try to get image
        image_url = ""
        img_el = soup.select_one(".summary-pic img, .lemma-picture img, .pic img")
        if img_el:
            src = img_el.get("src") or img_el.get("data-src", "")
            if src:
                image_url = src if src.startswith("http") else "https:" + src

        # Extract basic info from infobox
        info_map = _parse_basic_info(soup)

        # Plant keyword check
        plant_keywords = ["花", "植物", "科", "属", "种", "草本", "木本", "灌木", "乔木",
                          "flower", "plant", "species", "genus", "family"]
        text_check = (title + summary + " ".join(info_map.values())).lower()
        if not any(kw.lower() in text_check for kw in plant_keywords):
            return None

        english_name = info_map.get("英文名", info_map.get("英文名称", info_map.get("English", "")))
        if not english_name:
            en_match = re.search(r'[A-Z][a-z]+(?:\s+[a-z]+)*', title)
            if not en_match:
                en_match = re.search(r'(?:English|英文名|学名)[：:]\s*([A-Za-z\s]+)', resp.text)

        flower_id = insert_flower(
            name=title,
            scientific_name=info_map.get("学名", ""),
            description=summary[:2000],
            image_url=image_url,
            family=info_map.get("科", info_map.get("family", "")),
            origin=info_map.get("分布", info_map.get("分布区域", "")),
            blooming_season=info_map.get("花期", info_map.get("blooming", "")),
            wikipedia_url=url,
            name_en=english_name or "",
        )

        return {
            "id": flower_id if flower_id else 0,
            "name": title,
            "name_en": english_name or "",
            "scientific_name": info_map.get("学名", ""),
            "description": summary[:2000],
            "image_url": image_url,
            "family": info_map.get("科", info_map.get("family", "")),
            "origin": info_map.get("分布", info_map.get("分布区域", "")),
            "blooming_season": info_map.get("花期", info_map.get("blooming", "")),
            "wikipedia_url": url,
            "from_baidu": True,
        }

    except (requests.RequestException, Exception):
        _last_call = time.time()
        return None


def _parse_basic_info(soup):
    """Extract key-value pairs from the info box."""
    info = {}
    rows = soup.select(".basicInfo-item")
    for row in rows:
        key_el = row.select_one(".basicInfo-item-name, .item-name, dt")
        val_el = row.select_one(".basicInfo-item-value, .item-value, dd")
        if key_el and val_el:
            key = key_el.get_text(strip=True).rstrip("：:")
            val = val_el.get_text(strip=True)
            if key and val and len(key) < 20:
                info[key] = val
    return info
