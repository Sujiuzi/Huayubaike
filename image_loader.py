"""
Multi-source flower image downloader.
Tries multiple websites in sequence until a valid image is found.
"""

import os
import re
import time
import json
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

from models import get_all_flowers, update_flower
from config import UPLOAD_FOLDER

ENCYCLOPEDIA_DIR = os.path.join(UPLOAD_FOLDER, "encyclopedia")
os.makedirs(ENCYCLOPEDIA_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

GRADIENTS = [
    ("#fce4ec", "#f8bbd0"), ("#f3e5f5", "#e1bee7"), ("#e8eaf6", "#c5cae9"),
    ("#e3f2fd", "#bbdefb"), ("#e0f7fa", "#b2ebf2"), ("#e0f2f1", "#b2dfdb"),
    ("#e8f5e9", "#c8e6c9"), ("#f1f8e9", "#dcedc8"), ("#fff8e1", "#ffecb3"),
    ("#fff3e0", "#ffe0b2"), ("#fbe9e7", "#ffccbc"), ("#efebe9", "#d7ccc8"),
]


def save_image(img_data, save_path):
    """Save image bytes to disk, resizing if needed. Returns True on success."""
    try:
        img = Image.open(BytesIO(img_data))
        img = img.convert("RGB")
        img.thumbnail((800, 450), Image.LANCZOS)
        img.save(save_path, "JPEG", quality=85)
        return True
    except Exception:
        return False


# ═══════════════════════════════════════════
# Source 1: Wikimedia Commons API
# ═══════════════════════════════════════════

WIKI_API = "https://commons.wikimedia.org/w/api.php"

def try_wikimedia(flower_name, name_en, sci_name=""):
    """Search Wikimedia Commons and download the first image."""
    queries = []
    if sci_name:
        queries.append(sci_name)
    queries.extend([flower_name, f"{flower_name} 花"])
    if name_en:
        queries.insert(1, f"{name_en} flower")

    for query in queries:
        time.sleep(3)
        try:
            params = {
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,  # File namespace
                "gsrlimit": 3,
                "prop": "imageinfo",
                "iiprop": "url|size",
                "iiurlwidth": 800,
            }
            resp = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15)
            data = resp.json()

            pages = data.get("query", {}).get("pages", {})
            for pid, page in pages.items():
                info = page.get("imageinfo", [{}])[0]
                thumb_url = info.get("thumburl") or info.get("url", "")
                if not thumb_url:
                    continue

                # Skip small or icon-like images
                w = info.get("width", 0)
                h = info.get("height", 0)
                if w < 200 or h < 150:
                    continue

                img_resp = requests.get(thumb_url, headers=HEADERS, timeout=20)
                if img_resp.status_code == 200 and len(img_resp.content) > 2000:
                    return img_resp.content
        except Exception:
            continue

    return None


# ═══════════════════════════════════════════
# Source 2: Flickr public feed
# ═══════════════════════════════════════════

def try_flickr(flower_name, name_en, sci_name=""):
    """Search Flickr public feed for CC-licensed flower images."""
    queries = []
    if sci_name:
        queries.append(sci_name)
    queries.append(f"{flower_name} flower")
    if name_en:
        queries.insert(1, f"{name_en} flower")

    for query in queries:
        time.sleep(2)
        try:
            url = f"https://www.flickr.com/services/feeds/photos_public.gne"
            params = {"tags": query, "format": "json", "nojsoncallback": 1}
            resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
            data = resp.json()
            items = data.get("items", [])

            for item in items[:5]:
                # Get the image URL (medium size preferred)
                img_url = item.get("media", {}).get("m", "")
                if not img_url:
                    continue
                # Convert to a larger size if possible
                img_url = img_url.replace("_m.jpg", "_b.jpg").replace("_m.", "_b.")

                img_resp = requests.get(img_url, headers=HEADERS, timeout=20)
                if img_resp.status_code == 200 and len(img_resp.content) > 3000:
                    return img_resp.content
        except Exception:
            continue

    return None


# ═══════════════════════════════════════════
# Source 3: iNaturalist API
# ═══════════════════════════════════════════

def try_inaturalist(flower_name, name_en, sci_name=""):
    """Search iNaturalist for plant photos."""
    queries = []
    if sci_name:
        queries.append(sci_name)
    queries.append(flower_name)
    if name_en:
        queries.insert(1, name_en)

    for query in queries:
        time.sleep(2)
        try:
            url = "https://api.inaturalist.org/v1/search"
            params = {"q": query, "sources": "taxa", "per_page": 5}
            resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
            data = resp.json()
            results = data.get("results", [])

            for r in results:
                taxon = r.get("record", {}).get("taxon", {})
                default_photo = taxon.get("default_photo", {})
                img_url = default_photo.get("medium_url", "")
                if not img_url:
                    img_url = default_photo.get("square_url", "")

                if img_url:
                    img_url = img_url.replace("medium", "large").replace("square", "large")
                    img_resp = requests.get(img_url, headers=HEADERS, timeout=20)
                    if img_resp.status_code == 200 and len(img_resp.content) > 2000:
                        return img_resp.content
        except Exception:
            continue

    return None


# ═══════════════════════════════════════════
# Fallback: gradient placeholder
# ═══════════════════════════════════════════

def make_placeholder(flower_name, save_path):
    """Generate a 16:9 gradient placeholder with the flower name."""
    import random, math
    c1, c2 = random.choice(GRADIENTS)

    width, height = 640, 360
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)

    img = Image.new("RGB", (width, height))
    for y in range(height):
        r = int(r1 + (r2 - r1) * y / height)
        g = int(g1 + (g2 - g1) * y / height)
        b = int(b1 + (b2 - b1) * y / height)
        for x in range(width):
            img.putpixel((x, y), (r, g, b))

    draw = ImageDraw.Draw(img)
    cx, cy = width // 2, height // 2

    # Flower-like circles
    for i in range(6):
        angle = i * 60
        px = cx + int(80 * math.cos(math.radians(angle)))
        py = cy + int(80 * math.sin(math.radians(angle)))
        draw.ellipse([px - 22, py - 22, px + 22, py + 22], outline=(255, 255, 255, 120), width=2)
    draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 255, 255, 60))

    # Name text
    text = flower_name
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 48)
    except Exception:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/simsun.ttc", 48)
        except Exception:
            font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw // 2, cy + 50), text, fill=(255, 255, 255, 200), font=font)

    img.save(save_path, "JPEG", quality=85)


# ═══════════════════════════════════════════
# Main download orchestrator
# ═══════════════════════════════════════════

# ═══════════════════════════════════════════
# Source 4: Openverse (Creative Commons search)
# ═══════════════════════════════════════════

def try_openverse(flower_name, name_en, sci_name=""):
    """Search Openverse API for CC-licensed images."""
    queries = []
    if sci_name:
        queries.append(sci_name)
    queries.extend([f"{flower_name} flower", f"{flower_name} 花"])
    if name_en:
        queries.insert(1, f"{name_en} flower")

    for query in queries:
        time.sleep(2)
        try:
            url = "https://api.openverse.org/v1/images/"
            params = {"q": query, "page_size": 5, "license": "cc0,pdm,by,by-sa"}
            resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
            data = resp.json()
            results = data.get("results", [])

            for r in results:
                img_url = r.get("url", "")
                if not img_url:
                    continue
                img_resp = requests.get(img_url, headers=HEADERS, timeout=20)
                if img_resp.status_code == 200 and len(img_resp.content) > 3000:
                    return img_resp.content
        except Exception:
            continue
    return None


# ═══════════════════════════════════════════
# Source 5: Wikipedia page main image (zh + en)
# ═══════════════════════════════════════════

def try_wikipedia_page(flower_name, name_en, sci_name=""):
    """Get the main image from a Wikipedia page."""
    queries = []
    if sci_name:
        queries.append(("en", sci_name))
    if name_en:
        queries.append(("en", name_en))
    queries.append(("zh", flower_name))

    for lang, title in queries:
        time.sleep(2.5)
        try:
            api_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(title)}"
            resp = requests.get(api_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                continue
            data = resp.json()
            thumbnail = data.get("thumbnail", {})
            img_url = thumbnail.get("source", "")
            if img_url:
                # Get a larger version
                img_url = re.sub(r'/\d+px-', '/800px-', img_url)
                img_resp = requests.get(img_url, headers=HEADERS, timeout=20)
                if img_resp.status_code == 200 and len(img_resp.content) > 3000:
                    return img_resp.content
        except Exception:
            continue
    return None


SOURCES = [
    ("WikiMedia", try_wikimedia),
    ("Wikipedia", try_wikipedia_page),
    ("Flickr", try_flickr),
    ("iNaturalist", try_inaturalist),
    ("Openverse", try_openverse),
]


def load_all_images():
    """Download real images from multiple sources. Retries until success."""
    flowers = get_all_flowers(limit=200)
    total = len(flowers)
    ok = 0

    for i, f in enumerate(flowers):
        flower_name = f["name"]
        name_en = f.get("name_en", "")
        sci_name = f.get("scientific_name", "")
        safe_name = "".join(c for c in flower_name if c.isalnum() or c in "_- ")[:20] + ".jpg"
        local_path = os.path.join(ENCYCLOPEDIA_DIR, safe_name)
        local_url = f"/uploads/encyclopedia/{safe_name}"

        # Skip if already has a real downloaded photo (size > 5KB)
        if os.path.exists(local_path) and os.path.getsize(local_path) > 5000:
            if f["image_url"] != local_url:
                update_flower(f["id"], f["name"], f["scientific_name"],
                              f["description"], local_url, f["family"],
                              f["origin"], f["blooming_season"],
                              f["wikipedia_url"], f["name_en"],
                              f.get("flower_language", ""))
            ok += 1
            continue

        print(f"[{i+1}/{total}] {flower_name}...", end=" ", flush=True)

        downloaded = False
        # Try all sources up to 2 rounds
        for round_num in range(2):
            if downloaded:
                break
            for src_name, src_func in SOURCES:
                img_data = src_func(flower_name, name_en, sci_name)
                if img_data and save_image(img_data, local_path):
                    print(f"OK:{src_name}", flush=True)
                    downloaded = True
                    ok += 1
                    break
                print("x", end="", flush=True)
            if downloaded:
                break

        if not downloaded:
            print("FAILED", flush=True)
            continue

        # Update DB
        update_flower(f["id"], f["name"], f["scientific_name"],
                      f["description"], local_url, f["family"],
                      f["origin"], f["blooming_season"],
                      f["wikipedia_url"], f["name_en"],
                      f.get("flower_language", ""))

    print(f"\nDone: {ok}/{total} real photos downloaded")


if __name__ == "__main__":
    load_all_images()
