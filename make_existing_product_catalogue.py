import csv
import json
import re
from pathlib import Path

SITE_ROOT = Path(r"D:\Codes\yaadscape\yaadscape_site")
CATALOG_FILE = SITE_ROOT / "data" / "catalog.json"
PRODUCTS_DIR = SITE_ROOT / "products"
OUTPUT_FILE = SITE_ROOT / "reports" / "existing-product-catalogue.csv"

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(CATALOG_FILE, "r", encoding="utf-8") as f:
    catalog = json.load(f)

rows = []
seen_asins = set()

for item in catalog:
    title = item.get("title", "")
    short_title = item.get("shortTitle", "") or item.get("short_title", "")
    category = item.get("category", "")
    filename = item.get("filename", "")
    website_url = item.get("url", "")
    amazon_url = item.get("amazonUrl", "") or item.get("amazon_url", "")
    price = item.get("price", "")
    mrp = item.get("mrp", "")
    images = item.get("images", [])

    main_image = ""
    if isinstance(images, list) and images:
        main_image = images[0]
    elif isinstance(images, str):
        main_image = images

    asin = item.get("asin", "")

    # Recover ASIN from Amazon URL if missing
    if not asin and amazon_url:
        m = re.search(r"/dp/([A-Z0-9]{10})", amazon_url, re.I)
        if m:
            asin = m.group(1).upper()

    # Recover ASIN from filename if still missing
    if not asin and filename:
        m = re.search(r"([A-Z0-9]{10})\.html$", filename, re.I)
        if m:
            asin = m.group(1).upper()

    html_exists = (PRODUCTS_DIR / filename).exists() if filename else False

    rows.append({
        "ASIN": asin,
        "Product Title": title,
        "Short Title": short_title,
        "Yaadscape Category": category,
        "Product HTML Filename": filename,
        "Website Product URL": website_url,
        "Amazon URL": amazon_url,
        "Price": price,
        "MRP": mrp,
        "Main Image URL": main_image,
        "HTML Exists": "Yes" if html_exists else "No",
    })

rows.sort(key=lambda x: x["ASIN"])

fieldnames = [
    "ASIN",
    "Product Title",
    "Short Title",
    "Yaadscape Category",
    "Product HTML Filename",
    "Website Product URL",
    "Amazon URL",
    "Price",
    "MRP",
    "Main Image URL",
    "HTML Exists",
]

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"CSV created: {OUTPUT_FILE}")
print(f"Total rows: {len(rows)}")
print(f"Missing ASINs: {sum(1 for r in rows if not r['ASIN'])}")
print(f"Duplicate ASINs: {len(rows) - len(set(r['ASIN'] for r in rows if r['ASIN']))}")
print(f"Missing HTML files: {sum(1 for r in rows if r['HTML Exists'] == 'No')}")