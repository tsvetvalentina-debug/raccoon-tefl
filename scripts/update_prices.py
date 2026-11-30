"""Read the current USD prices of two The TEFL Academy online courses
from the structured data (JSON-LD) on their public course page, plus the
daily USD->RUB rate from open.er-api.com (free, no key), and save them to
prices.json for the calculator. Standard library only.
If a source fails, the old values for that part are kept."""
import json, re, sys, urllib.request, datetime, pathlib

URL = "https://www.theteflacademy.com/us/tefl-courses/"
WANT = {  # key in prices.json -> start of the course name on their site
    "l3": "Online Level 3 TEFL Certificate",
    "l5": "Online Level 5 TEFL Diploma",
}
RATE_URL = "https://open.er-api.com/v6/latest/USD"
OUT = pathlib.Path(__file__).resolve().parent.parent / "prices.json"


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def course_prices():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (raccoon-tefl price check, once a day)"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    found = {}
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for obj in walk(data):
            name = str(obj.get("name", ""))
            offers = obj.get("offers")
            if not offers:
                continue
            offers = offers if isinstance(offers, list) else [offers]
            for key, start in WANT.items():
                if key in found or not name.startswith(start):
                    continue
                for o in offers:
                    if isinstance(o, dict) and o.get("priceCurrency") == "USD":
                        try:
                            price = round(float(o.get("price")))
                        except (TypeError, ValueError):
                            continue
                        if 20 <= price <= 3000:  # sanity check
                            found[key] = price
                            break
    return found if set(found) == set(WANT) else None


def usd_rub():
    data = json.loads(urllib.request.urlopen(RATE_URL, timeout=30).read().decode("utf-8"))
    rate = float(data["rates"]["RUB"])
    return round(rate, 2) if data.get("result") == "success" and 20 < rate < 500 else None


def main():
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except ValueError:
            pass
    new = dict(old)
    try:
        prices = course_prices()
    except Exception as e:  # keep old prices on any network/parse problem
        prices = None
        print("Course prices failed:", e)
    if prices:
        if any(old.get(k) != v for k, v in prices.items()):
            new.update(prices)
            new["updated"] = datetime.date.today().isoformat()
            new["source"] = URL
    else:
        print("Not all course prices found, keeping the old ones")
    try:
        rate = usd_rub()
    except Exception as e:
        rate = None
        print("Rate failed:", e)
    if rate:
        new["usd_rub"] = rate
        new["rate_source"] = "https://www.exchangerate-api.com"
    if new == old:
        print("Nothing changed:", new)
        return 0
    OUT.write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8")
    print("prices.json updated:", new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
