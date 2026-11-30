"""Read the current USD prices of three The TEFL Academy online courses
from the structured data (JSON-LD) on their public course page and save
them to prices.json for the calculator. Standard library only.
Keeps the old file untouched if anything looks wrong."""
import json, re, sys, urllib.request, datetime, pathlib

URL = "https://www.theteflacademy.com/us/tefl-courses/"
WANT = {  # key in prices.json -> start of the course name on their site
    "l3": "Online Level 3 TEFL Certificate",
    "l5": "Online Level 5 TEFL Diploma",
    "c5": "Combined Level 5 TEFL Diploma",
}
OUT = pathlib.Path(__file__).resolve().parent.parent / "prices.json"


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def main():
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
    if set(found) != set(WANT):
        print("Not all prices found, keeping the old file:", found)
        return 0
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except ValueError:
            pass
    if all(old.get(k) == v for k, v in found.items()):
        print("Prices unchanged:", found)
        return 0
    found["updated"] = datetime.date.today().isoformat()
    found["source"] = URL
    OUT.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    print("Prices updated:", found)
    return 0


if __name__ == "__main__":
    sys.exit(main())
