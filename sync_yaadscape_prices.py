"""Yaadscape website price sync. Python 3.10+; pip install openpyxl.
Run without arguments for Windows file/folder selectors and preview.
Does not upload or alter Amazon listings or the source workbook.
"""
import argparse
import csv
import datetime as dt
import html
import json
import re
import sys
import warnings
import zipfile
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlsplit

INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
ASIN = re.compile(r"^[A-Z0-9]{10}$", re.I)
FILE_ASIN = re.compile(r"(?:^|-)([A-Z0-9]{10})\.html?$", re.I)
AMAZON_ASIN = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})(?:/|$)", re.I)
ARTICLE = re.compile(r"<article\b[^>]*>.*?</article\s*>", re.I | re.S)
SCRIPT = re.compile(r'(<script\b[^>]*\btype\s*=\s*["\']application/ld\+json["\'][^>]*>)(.*?)(</script\s*>)', re.I | re.S)
HREF = re.compile(r'\bhref\s*=\s*["\']([^"\']+)["\']', re.I)
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "backup", "backups"}
MONEY = re.compile(r"^\s*(?:₹|INR|Rs\.?|&#8377;|&#x20b9;)?\s*[\d,]+(?:\.\d+)?\s*$", re.I)
ISSUES = []
AUDIT = []
MATCHED = set()
PRODUCT_PAGES = set()

def issue(where, asin, reason):
    ISSUES.append(dict(location=str(where), asin=asin or "", issue=reason))

def asin_text(value):
    v = str(value or "").strip().upper()
    return v if ASIN.fullmatch(v) else None

def asin_url(value):
    try:
        url = urlsplit(html.unescape(str(value or "")))
        m = (AMAZON_ASIN.search(url.path) if url.netloc.lower().endswith(("amazon.in", "amazon.com"))
             else FILE_ASIN.search(url.path.rsplit("/", 1)[-1]))
        return m.group(1).upper() if m else None
    except ValueError:
        return None

def decimal_price(value):
    try:
        d = Decimal(str(value).strip().replace(",", "").replace("₹", ""))
        return d if d.is_finite() and d > 0 and d == d.quantize(Decimal(".01")) else None
    except (InvalidOperation, ValueError):
        return None

def plain(value):
    return str(int(value)) if value == value.to_integral_value() else format(value, ".2f")

def money(value):
    return "₹" + (f"{int(value):,}" if value == value.to_integral_value() else f"{value:,.2f}")

def number(value):
    return int(value) if value == value.to_integral_value() else float(value)

def local_date(value):
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, dt.datetime):
        d = value
    elif isinstance(value, dt.date):
        return value
    else:
        v = str(value).strip()
        try:
            d = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
                try:
                    return dt.datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
            raise ValueError(f"Unrecognised date: {v}")
    return d.astimezone(INDIA).date() if d.tzinfo else d.date()

def load_prices(path, day):
    from openpyxl import load_workbook
    warnings.filterwarnings("ignore", message="Data Validation extension is not supported.*")
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        found = None
        # Match machine-readable headers, not a fixed column number or the sample row.
        for ws in sorted(wb.worksheets, key=lambda s: s.title.lower() != "template"):
            for row_no, row in enumerate(ws.iter_rows(min_row=1, max_row=15, values_only=True), 1):
                cols = {}
                for i, val in enumerate(row):
                    k = str(val or "").strip().lower()
                    if k == "amzn1.volt.ca.product_id_value":
                        cols["asin"] = i
                    elif k == "contribution_sku#1.value":
                        cols["sku"] = i
                    elif k == "amzn1.volt.ca.product_id_type":
                        cols["id_type"] = i
                    elif k.startswith("parentage_level["):
                        cols["parentage"] = i
                    elif k == "::listing_status":
                        cols["status"] = i
                    elif k.startswith("purchasable_offer[") and "marketplace_id=a21tjruun4kgv" in k and "[audience=all]" in k:
                        for field, ending in {
                            "regular": ".our_price#1.schedule#1.value_with_tax",
                            "mrp": ".maximum_retail_price#1.schedule#1.value_with_tax",
                            "sale": ".discounted_price#1.schedule#1.value_with_tax",
                            "start": ".discounted_price#1.schedule#1.start_at",
                            "end": ".discounted_price#1.schedule#1.end_at",
                        }.items():
                            if k.endswith(ending):
                                cols[field] = i
                if {"asin", "sku", "regular", "mrp"} <= cols.keys():
                    found = (ws, row_no, cols)
                    break
            if found:
                break
        if not found:
            raise ValueError("Could not find the Amazon India consumer price headers. Select the Category Listings Report (.xlsm), not the All Listings Report.")
        ws, row_no, cols = found
        print(f"Sheet: {ws.title}; machine headers row: {row_no}; Excel columns: " +
              ", ".join(f"{k}={i+1}" for k,i in cols.items()))
        grouped = defaultdict(list)
        for rn, row in enumerate(ws.iter_rows(min_row=row_no+1, values_only=True), row_no+1):
            def get(k):
                i = cols.get(k)
                return row[i] if i is not None and i < len(row) else None
            sku = str(get("sku") or "").strip()
            if not sku:
                continue
            asin = asin_text(get("asin"))
            id_type = str(get("id_type") or "").strip().upper()
            if str(get("parentage") or "").strip().lower() == "parent":
                continue
            if not asin or (id_type and id_type not in {"ASIN", "GTIN EXEMPT"}):
                issue(f"Excel row {rn}", "", f"No valid ASIN; SKU {sku}")
                continue
            regular, mrp = decimal_price(get("regular")), decimal_price(get("mrp"))
            if regular is None or mrp is None or regular > mrp:
                issue(f"Excel row {rn}", asin, f"Invalid regular price/MRP; SKU {sku}; not updated")
                grouped[asin].append(None)
                continue
            effective, mode = regular, "Regular"
            raw_sale = get("sale")
            if raw_sale is not None and str(raw_sale).strip():
                sale = decimal_price(raw_sale)
                try:
                    start, end = local_date(get("start")), local_date(get("end"))
                    if sale is None or sale > regular or not start or not end or start > end:
                        raise ValueError("invalid sale price or dates")
                    if start <= day <= end:
                        effective, mode = sale, "Scheduled sale"
                except ValueError as exc:
                    issue(f"Excel row {rn}", asin, f"{exc}; using regular price")
            grouped[asin].append(dict(sku=sku, price=effective, regular=regular, mrp=mrp,
                                      mode=mode, status=str(get("status") or ""), row=rn))
        result = {}
        for asin, items in grouped.items():
            if any(x is None for x in items) or len({(x["price"],x["mrp"],x["regular"]) for x in items if x}) != 1:
                issue("Excel", asin, "Conflicting or invalid source rows; no update")
                continue
            result[asin] = items[0]
        if not result:
            raise ValueError("No valid Amazon ASIN prices found. No changes made.")
        return result
    finally:
        wb.close()

def tag_pattern(cls):
    # Exact class token on simple text-only elements. Preserve all opening tags.
    return re.compile(r'(<(?P<tag>span|div|p|strong|del|s|b)\b[^>]*\bclass\s*=\s*(?P<q>["\'])(?P<classes>[^"\']*)(?P=q)[^>]*>)(?P<value>[^<]*)(</(?P=tag)\s*>)', re.I)

def matches_cls(src, cls):
    return [m for m in tag_pattern(cls).finditer(src) if cls in m.group("classes").split()]

def replace_class(src, cls, new, location, asin, is_money=True):
    matches = matches_cls(src, cls)
    if not matches:
        return src, 0
    for m in matches:
        old = html.unescape(m.group("value"))
        if is_money and not MONEY.fullmatch(old):
            issue(location, asin, f"Unrecognised {cls} value: {old!r}; left unchanged")
            continue
        if not is_money and not re.fullmatch(r"\s*SAVE\s+\d+%\s*", old, re.I):
            issue(location, asin, f"Unrecognised discount text: {old!r}; left unchanged")
            continue
        if old != new:
            log_change(location, asin, cls, old, new)
    for m in reversed(matches):
        old = html.unescape(m.group("value"))
        if (MONEY.fullmatch(old) if is_money else re.fullmatch(r"\s*SAVE\s+\d+%\s*", old, re.I)) and old != new:
            src = src[:m.start("value")] + new + src[m.end("value"):]
    return src, len(matches)

def log_change(location, asin, field, old, new):
    AUDIT.append(dict(file=str(location), asin=asin, field=field, old=str(old), new=str(new)))

def card_update(match, path, prices):
    block = match.group(0)
    if not matches_cls(block, "card-price"):
        return block
    ids = {a for v in HREF.findall(block) if (a:=asin_url(v))}
    if len(ids) != 1:
        issue(path, "", f"Product card has {len(ids)} distinct ASIN links; skipped")
        return block
    asin = ids.pop()
    if asin not in prices:
        issue(path, asin, "Card ASIN absent from valid Amazon prices")
        return block
    MATCHED.add(asin)
    p = prices[asin]
    return replace_class(block, "card-price", money(p["price"]), path, asin)[0]

def jsonld_update(match, path, asin, p):
    try:
        data = json.loads(match.group(2))
    except json.JSONDecodeError:
        issue(path, asin, "Could not parse JSON-LD; skipped")
        return match.group(0)
    changed = False
    def walk(node):
        nonlocal changed
        if isinstance(node, list):
            for v in node: walk(v)
        elif isinstance(node, dict):
            typ = node.get("@type")
            if typ == "Product" or (isinstance(typ, list) and "Product" in typ):
                offers = node.get("offers")
                for offer in (offers if isinstance(offers, list) else [offers]):
                    if not isinstance(offer, dict) or "price" not in offer:
                        continue
                    ref = asin_url(offer.get("url")) or asin_url(node.get("@id"))
                    if ref and ref != asin:
                        issue(path, asin, "JSON-LD offer ASIN disagrees with filename; skipped")
                        continue
                    if offer.get("priceCurrency", "INR") != "INR":
                        issue(path, asin, "Non-INR JSON-LD offer; skipped")
                        continue
                    val = plain(p["price"]) if isinstance(offer["price"], str) else number(p["price"])
                    if offer["price"] != val:
                        log_change(path, asin, "JSON-LD Offer.price", offer["price"], val)
                        offer["price"] = val
                        changed = True
            elif "@graph" in node:
                walk(node["@graph"])
    walk(data)
    return match.group(1)+json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")+match.group(3) if changed else match.group(0)

def update_html(src, path, prices):
    asin = asin_url(path.name)
    if asin:
        if asin not in prices:
            issue(path, asin, "Product page ASIN absent from valid Amazon prices")
        else:
            p = prices[asin]
            MATCHED.add(asin)
            PRODUCT_PAGES.add(asin)
            # Only the main price row, not other products or incidental prices.
            price_row = re.compile(r'<div\b[^>]*\bclass\s*=\s*["\'][^"\']*\bprice-row\b[^"\']*["\'][^>]*>.*?</div\s*>', re.I|re.S)
            def change_row(m):
                block = m.group(0)
                discount = int(((1-p["price"]/p["mrp"])*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                for cls, val, is_money in (("price",money(p["price"]),True),
                                           ("mrp",money(p["mrp"]),True),
                                           ("discount",f"SAVE {discount}%",False)):
                    block, count = replace_class(block, cls, val, path, asin, is_money)
                    if not count:
                        issue(path, asin, f"Missing {cls} in main price row")
                return block
            src, n = price_row.subn(change_row, src)
            if not n: issue(path, asin, "No recognised main price row")
            if n > 1: issue(path, asin, "Multiple main price rows found")
            src = SCRIPT.sub(lambda m: jsonld_update(m, path, asin, p), src)
    # All listing/category/home/related cards, including cards on unmatched pages.
    before = len(matches_cls(src, "card-price"))
    in_articles = sum(len(matches_cls(m.group(0), "card-price")) for m in ARTICLE.finditer(src))
    if before != in_articles:
        issue(path, "", f"{before-in_articles} card-price elements outside article blocks; not changed")
    return ARTICLE.sub(lambda m: card_update(m, path, prices), src)

def format_json_price(old, val):
    if isinstance(old, (int,float)) and not isinstance(old,bool):
        return number(val)
    if isinstance(old,str) and MONEY.fullmatch(html.unescape(old)):
        return money(val) if "₹" in old else plain(val)
    return None

def update_catalog(src, path, prices):
    data = json.loads(src)
    if not isinstance(data, list):
        issue(path, "", "Unexpected catalog JSON structure; skipped")
        return src
    changed = False
    for row in data:
        if not isinstance(row,dict): continue
        ids = {v for v in (asin_text(row.get("asin")), asin_url(row.get("filename")), asin_url(row.get("amazonUrl"))) if v}
        if len(ids) != 1:
            issue(path, "", "JSON record lacks a unique ASIN; skipped")
            continue
        asin = ids.pop()
        if asin not in prices:
            issue(path, asin, "JSON ASIN absent from valid Amazon prices")
            continue
        MATCHED.add(asin)
        p = prices[asin]
        for key in ("price","mrp"):
            if key not in row: continue
            new = format_json_price(row[key],p[key])
            if new is None:
                issue(path, asin, f"Unrecognised JSON {key}; skipped")
                continue
            if row[key] != new:
                log_change(path, asin, key, row[key], new)
                row[key] = new
                changed = True
    return json.dumps(data,ensure_ascii=False,indent=2)+"\n" if changed else src

def read_text(raw):
    return raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")

def write_csv(path, rows, fields):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def scan(root, prices):
    changes = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file(): continue
        if any(part.lower() in SKIP_DIRS or part.startswith(".") or part.startswith("price_sync_") for part in path.relative_to(root).parts[:-1]): continue
        is_html = path.suffix.lower() in {".html",".htm"}
        is_catalog = path.name.lower() in {"catalog.json","products.json"}
        if not (is_html or is_catalog): continue
        loc = path.relative_to(root)
        try:
            raw = path.read_bytes()
            old = read_text(raw)
            new = update_html(old,loc,prices) if is_html else update_catalog(old,loc,prices)
            if new != old:
                changes[path]=(raw,new.encode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"))
        except (UnicodeError, OSError, ValueError) as exc:
            issue(loc,"",f"Cannot process file: {exc}")
    for asin in sorted(prices.keys()-PRODUCT_PAGES):
        issue("Excel",asin,"No matching product HTML page in selected folder")
    return changes

def apply_changes(root, changes, output):
    # Check all originals before writing any file, then save backup of exact bytes.
    for path,(old,_) in changes.items():
        if path.read_bytes()!=old: raise RuntimeError(f"File changed during preview: {path}. Run again.")
    backup=output/"original_files.zip"
    with zipfile.ZipFile(backup,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for path,(old,_) in changes.items(): z.writestr(path.relative_to(root).as_posix(),old)
    written=[]
    try:
        for path,(old,new) in changes.items():
            if path.read_bytes()!=old: raise RuntimeError(f"File changed during update: {path}")
            tmp=path.with_name(path.name+".price-sync.tmp")
            try:
                tmp.write_bytes(new)
                tmp.replace(path)
                written.append(path)
            finally:
                if tmp.exists(): tmp.unlink()
    except Exception:
        print(f"Interrupted after {len(written)} writes. Original files are in {backup}.")
        raise
    return backup

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder",type=Path)
    ap.add_argument("--excel",type=Path)
    ap.add_argument("--date",help="Effective pricing date YYYY-MM-DD (India)")
    ap.add_argument("--apply",action="store_true",help="CLI only: apply after preview without GUI")
    args=ap.parse_args()
    gui=not (args.folder or args.excel)
    today=dt.datetime.now(INDIA).date()
    if gui:
        import tkinter as tk
        from tkinter import filedialog, messagebox, simpledialog
        window=tk.Tk(); window.withdraw(); window.attributes("-topmost",True)
        folder=filedialog.askdirectory(title="Select Yaadscape WEBSITE ROOT (contains products, categories, data)")
        if not folder: return
        excel=filedialog.askopenfilename(title="Select Amazon Category Listings Report",filetypes=[("Amazon Excel report","*.xlsm *.xlsx")])
        if not excel: return
        date_str=simpledialog.askstring("Effective pricing date","Enter date YYYY-MM-DD (India).\nUse today's date for current prices, or your sale launch date for future sale prices.",initialvalue=today.isoformat(),parent=window)
        if date_str is None: return
        root=Path(folder).resolve(); excel=Path(excel)
    else:
        if not args.folder or not args.excel: ap.error("--folder and --excel are both required")
        root=args.folder.resolve(); excel=args.excel
        date_str=args.date or today.isoformat()
    if not root.is_dir() or not excel.is_file(): raise ValueError("Invalid folder or Excel file")
    # Refuse a selected directory named products if a complete website root is available.
    if root.name.lower()=="products" and (root.parent/"data").is_dir():
        if gui:
            if messagebox.askyesno("Select whole site?","You selected products only. Update the full website instead (including categories and catalogue)?"):
                root=root.parent
        else: print("Note: selected products folder only; use website root for all cards and JSON.")
    day=dt.date.fromisoformat(date_str.strip())
    print("Reading Amazon workbook...")
    prices=load_prices(excel,day)
    print(f"Valid ASINs: {len(prices)}. Scanning {root}...")
    changes=scan(root,prices)
    out=root.parent/("price_sync_"+dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    out.mkdir()
    write_csv(out/"price_update_audit.csv",AUDIT,["file","asin","field","old","new"])
    write_csv(out/"price_update_issues.csv",ISSUES,["location","asin","issue"])
    write_csv(out/"price_update_files.csv",[{"file":str(p.relative_to(root))} for p in changes],["file"])
    write_csv(out/"amazon_prices_used.csv",[
        {"asin":a,"sku":v["sku"],"regular":plain(v["regular"]),"mrp":plain(v["mrp"]),
         "display_price":plain(v["price"]),"price_type":v["mode"],"listing_status":v["status"],"excel_row":v["row"]}
        for a,v in sorted(prices.items())],["asin","sku","regular","mrp","display_price","price_type","listing_status","excel_row"])
    msg=(f"Effective date: {day}\nValid Amazon ASINs: {len(prices)}\n"
         f"Matched ASINs: {len(MATCHED)}\nMatched product pages (unique ASINs): {len(PRODUCT_PAGES)}\n"
         f"Files requiring changes: {len(changes)}\nPrice fields changing: {len(AUDIT)}\n"
         f"Issue entries: {len(ISSUES)}\n\nReports: {out}")
    print(msg)
    if not changes:
        if gui: messagebox.showinfo("No changes",msg)
        return
    if gui:
        confirmed=messagebox.askyesno("Preview complete",msg+"\n\nApply changes? Click No to keep this as a dry run. A ZIP backup will be created before updating.")
    else:
        confirmed=args.apply
    if not confirmed:
        print("DRY RUN: No website files modified.")
        return
    backup=apply_changes(root,changes,out)
    final=f"Updated {len(changes)} files.\nBackup: {backup}\nReports: {out}"
    print(final)
    if gui: messagebox.showinfo("Update complete",final)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        if not any(a.startswith("--") for a in sys.argv[1:]):
            try:
                from tkinter import messagebox
                messagebox.showerror("Price sync failed",str(exc))
            except Exception:
                pass
        sys.exit(1)
