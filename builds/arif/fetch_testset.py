"""Build the LabelGuard test set from Open Food Facts (OFF).

Run:  python fetch_testset.py                      (downloads; writes testset/images/*.jpg, truth.json, raw_products.json)
      python fetch_testset.py --apply-corrections  (no network: re-applies testset/corrections.json to truth.json)

testset/corrections.json holds OUR manual fixes of the crowd-sourced OFF truth, per barcode:
  {"<code>": {"truth_contains": [...], "truth_traces": [...], "truth_note": "what we changed and why"}}
  {"<code>": {"drop": "why this photo is unusable"}}     -> removed from truth.json, listed in dropped.json

What it does
- Finds candidate barcodes per food category for products sold in Italy
  (search on the OFF .net mirror, because the .org search endpoint asks for a login).
- Reads each product from the live OFF product endpoint (world.openfoodfacts.org).
- Keeps products that have an ITALIAN ingredients photo (selected_images.ingredients.display.it)
  and a non-empty Italian ingredients text (ingredients_text_it).
- Downloads the largest ingredients photo (".full.jpg", falls back to ".400.jpg").
- Maps the OFF allergen tags to our 14 keys and writes truth.json.

Data: Open Food Facts, Open Database Licence (ODbL). Images: CC BY-SA.
Polite: at most 1 request per second, generic User-Agent, retry with backoff.
"""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "testset"
IMG = OUT / "images"
UA = "label-reader-test/0.1"
SEARCH_HOSTS = ["https://world.openfoodfacts.net", "https://world.openfoodfacts.org"]
PRODUCT_HOST = "https://world.openfoodfacts.org"
FIELDS = ("code,product_name,product_name_it,brands,lang,image_ingredients_url,selected_images,"
          "allergens_tags,traces_tags,ingredients_text,ingredients_text_it,categories_tags,allergens,traces")

TAG_MAP = {
    "en:milk": "milk", "en:gluten": "gluten", "en:nuts": "nuts", "en:soybeans": "soy",
    "en:eggs": "eggs", "en:peanuts": "peanuts", "en:sesame-seeds": "sesame",
    "en:celery": "celery", "en:mustard": "mustard", "en:fish": "fish",
    "en:crustaceans": "crustaceans", "en:molluscs": "molluscs", "en:lupin": "lupin",
    "en:sulphur-dioxide-and-sulphites": "sulphites",
}

# (OFF category tag, how many to keep, must be allergen-free on OFF?)
PLAN = [
    # products with NO declared allergens (to measure false alarms)
    ("en:fruit-juices", 2, True), ("en:tomato-sauces", 2, True), ("en:rices", 1, True),
    ("en:extra-virgin-olive-oils", 1, True), ("en:jams", 2, True), ("en:sodas", 1, True),
    ("en:honeys", 1, True), ("en:canned-legumes", 1, True), ("en:iced-teas", 1, True),
    ("en:canned-vegetables", 1, True),
    # products with allergens
    ("en:biscuits", 3, False), ("en:pastas", 2, False), ("en:egg-pastas", 1, False),
    ("en:chocolates", 2, False), ("en:hazelnut-spreads", 1, False), ("en:yogurts", 1, False),
    ("en:cheeses", 1, False), ("en:canned-tunas", 2, False), ("en:pestos", 2, False),
    ("en:peanut-butters", 1, False), ("en:peanuts", 1, False), ("en:crackers", 2, False),
    ("en:breadsticks", 1, False), ("en:soy-based-drinks", 1, False), ("en:tofu", 1, False),
    ("en:mayonnaises", 2, False), ("en:breakfast-cereals", 2, False), ("en:mustards", 1, False),
    ("en:dried-apricots", 1, False), ("en:wines", 1, False), ("en:hummus", 1, False),
    ("en:ice-creams", 1, False), ("en:breads", 1, False), ("en:surimi", 1, False),
    ("en:vinegars", 1, False),
]

_last = [0.0]


def get(url: str, tries: int = 4, timeout: int = 40) -> bytes | None:
    """GET with a 1 request/second limit and backoff. Returns None on failure."""
    for attempt in range(tries):
        wait = 1.05 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            print(f"   HTTP {e.code} on {url[:90]} (try {attempt + 1})", flush=True)
        except Exception as e:  # network errors, timeouts
            print(f"   {type(e).__name__} on {url[:90]} (try {attempt + 1})", flush=True)
        time.sleep(2 * (attempt + 1))
    return None


def get_image(url: str) -> bytes | None:
    """Image download. Python's own certificate store rejects images.openfoodfacts.org on this
    laptop ("certificate has expired"), while curl (system certificate store) accepts it.
    We do NOT switch certificate checks off: we use curl, which still verifies the certificate."""
    curl = shutil.which("curl")
    if not curl:
        return get(url, tries=2)
    wait = 1.05 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        r = subprocess.run([curl, "-s", "-f", "-L", "-m", "60", "-A", UA, url], capture_output=True, timeout=90)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 and r.stdout else None


def get_json(url: str):
    raw = get(url)
    if not raw:
        return None
    if raw.lstrip()[:1] != b"{":  # OFF sometimes answers with an HTML page
        print(f"   not JSON (HTML page?) from {url[:90]}", flush=True)
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def search(category: str, page_size: int = 40) -> list[dict]:
    q = urllib.parse.urlencode({
        "countries_tags_en": "italy", "categories_tags": category,
        "sort_by": "unique_scans_n", "page_size": page_size,
        "fields": "code,lang,image_ingredients_url,ingredients_text_it,allergens_tags,traces_tags",
    })
    for host in SEARCH_HOSTS:
        data = get_json(f"{host}/api/v2/search?{q}")
        if data and "products" in data:
            return data["products"]
    return []


def map_tags(tags) -> list[str]:
    return sorted({TAG_MAP[t] for t in (tags or []) if t in TAG_MAP})


def unknown_tags(tags) -> list[str]:
    return [t for t in (tags or []) if t not in TAG_MAP and t != "en:none"]


def download_image(url: str, dest: Path):
    """Try the full-size photo first, then the URL OFF gave us. Returns (w, h, url) or None."""
    candidates = []
    if ".400.jpg" in url:
        candidates.append(url.replace(".400.jpg", ".full.jpg"))
    candidates.append(url)
    for u in candidates:
        raw = get_image(u)
        if not raw or len(raw) < 3000:
            continue
        try:
            im = Image.open(io.BytesIO(raw))
            im.load()
        except Exception:
            continue
        dest.write_bytes(raw)
        return im.size[0], im.size[1], u
    return None


def apply_corrections(kept: list[dict]) -> list[dict]:
    """Applies testset/corrections.json. Keeps the untouched OFF mapping in off_contains / off_traces."""
    path = OUT / "corrections.json"
    corr = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    dropped_path = OUT / "dropped.json"
    dropped = json.loads(dropped_path.read_text(encoding="utf-8")) if dropped_path.exists() else []
    seen = {d["code"] for d in dropped}
    out = []
    for item in kept:
        item.setdefault("off_contains", map_tags(item.get("off_allergens_tags")))
        item.setdefault("off_traces", map_tags(item.get("off_traces_tags")))
        c = corr.get(item["code"]) or {}
        if c.get("drop"):
            if item["code"] not in seen:
                dropped.append({"code": item["code"], "name": item["name"], "reason": c["drop"]})
            continue
        item["truth_contains"] = sorted(c.get("truth_contains", item["off_contains"]))
        item["truth_traces"] = sorted(set(c.get("truth_traces", item["off_traces"])) - set(item["truth_contains"]))
        item["truth_note"] = c.get("truth_note", "")
        out.append(item)
    dropped_path.write_text(json.dumps(dropped, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> int:
    if "--apply-corrections" in sys.argv:
        kept = json.loads((OUT / "truth.json").read_text(encoding="utf-8"))
        n0 = len(kept)
        kept = apply_corrections(kept)
        (OUT / "truth.json").write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"truth.json: {n0} -> {len(kept)} products after corrections")
        return 0
    IMG.mkdir(parents=True, exist_ok=True)
    kept: list[dict] = []
    raw_products: list[dict] = []
    seen: set[str] = set()
    log: list[str] = []

    for category, quota, need_clean in PLAN:
        cands = search(category)
        n_ok = 0
        print(f"{category}: {len(cands)} candidates", flush=True)
        for c in cands:
            if n_ok >= quota:
                break
            code = str(c.get("code") or "")
            if not code or code in seen:
                continue
            # cheap pre-filter on the search row (the .net mirror carries no image links)
            if len((c.get("ingredients_text_it") or "").strip()) < 4:
                continue
            seen.add(code)
            data = get_json(f"{PRODUCT_HOST}/api/v2/product/{code}.json?fields={FIELDS}")
            p = (data or {}).get("product")
            if not p:
                continue
            text = (p.get("ingredients_text_it") or "").strip()
            # the ITALIAN ingredients photo (the main-language photo may be French or English)
            url = (((p.get("selected_images") or {}).get("ingredients") or {}).get("display") or {}).get("it") or ""
            if not url or len(text) < 4:
                continue
            contains, traces = map_tags(p.get("allergens_tags")), map_tags(p.get("traces_tags"))
            if need_clean and (contains or traces):
                continue
            if not need_clean and not (contains or traces):
                continue
            got = download_image(url, IMG / f"{code}.jpg")
            if not got:
                continue
            w, h, used_url = got
            if min(w, h) < 200:
                (IMG / f"{code}.jpg").unlink(missing_ok=True)
                log.append(f"{code}: dropped, image too small ({w}x{h})")
                continue
            name = (p.get("product_name_it") or p.get("product_name") or "").strip()
            brand = (p.get("brands") or "").split(",")[0].strip()
            kept.append({
                "code": code,
                "name": (f"{name} ({brand})" if brand else name) or code,
                "category": category,
                "off_main_lang": p.get("lang"),
                "image": f"images/{code}.jpg",
                "image_url": used_url,
                "ingredients_text": text,
                "off_allergens_tags": p.get("allergens_tags") or [],
                "off_traces_tags": p.get("traces_tags") or [],
                "off_unmapped_tags": unknown_tags(p.get("allergens_tags")) + unknown_tags(p.get("traces_tags")),
                "truth_contains": contains,
                "truth_traces": traces,
                "image_w": w, "image_h": h,
            })
            p.pop("selected_images", None)
            raw_products.append(p)
            n_ok += 1
            print(f"   + {code} {name[:40]!r} contains={contains} traces={traces} {w}x{h}", flush=True)
        if n_ok < quota:
            log.append(f"{category}: wanted {quota}, got {n_ok}")

    kept = apply_corrections(kept)
    (OUT / "truth.json").write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "raw_products.json").write_text(json.dumps(raw_products, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "fetch_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    clean = sum(1 for k in kept if not k["truth_contains"] and not k["truth_traces"])
    print(f"\nKept {len(kept)} products ({clean} with no declared allergens). Notes:")
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
