from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import requests

app = FastAPI(title="CarPhoto API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "service": "CarPhoto API",
        "status": "online",
        "version": "0.1.0",
        "documentation": "/docs"
    }

@app.get("/api/v1/cars")
def search_cars(
    make: str,
    model: str,
    generation: str = "",
    market: str = "",
    year: int | None = Query(default=None, ge=2010)
):
    search = " ".join(
        str(x) for x in
        [make, model, generation, year, market] if x
    )

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": search,
        "gsrnamespace": 6,
        "gsrlimit": 15,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 1280,
        "format": "json"
    }

    try:
        r = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params=params,
            headers={"User-Agent": "CarPhotoAPI/0.1 (automotive catalog demo)"},
            timeout=30
        )
        r.raise_for_status()
        data = r.json()
    except (requests.RequestException, ValueError):
        return {"status": "source_unavailable", "images": []}

    images = []

    for page in data.get("query", {}).get("pages", {}).values():
        info = page.get("imageinfo", [{}])[0]
        meta = info.get("extmetadata", {})
        license_name = meta.get(
            "LicenseShortName", {}
        ).get("value", "")

        if not license_name.startswith(
            ("CC BY ", "CC BY-SA ", "CC0", "Public domain")
        ):
            continue

        if info.get("mime") not in (
            "image/jpeg", "image/png", "image/webp"
        ):
            continue

        images.append({
            "title": page.get("title"),
            "image_url": info.get("thumburl", info.get("url")),
            "original_url": info.get("url"),
            "source": info.get("descriptionurl"),
            "license": license_name,
            "license_url": meta.get("LicenseUrl", {}).get("value"),
            "author": meta.get("Artist", {}).get("value"),
            "match_verified": False,
            "transparent": None
        })

    return {
        "make": make,
        "model": model,
        "generation": generation,
        "market": market,
        "year": year,
        "count": len(images),
        "images": images
    }
