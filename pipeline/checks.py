"""Stops the build, and the pull request, if the site holds anything it should not.

Works on the site folder alone, so GitHub can run it too:  python -m pipeline.checks [--launch]
"""
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
STAGES = ("application", "issued", "finalized")
# ---------- what may be in a public file ----------
PERSONAL = {
    "an email address": re.compile(r"[\w.+-]+@[\w-]+\.\w+"),
    "a phone number": re.compile(r"(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)"),
    "a street address": re.compile(r"\b\d{2,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Z][\w']*\s+){1,3}(?:St|Street|Ave|Avenue|Dr|Drive|Ln|Lane|Rd|Road|"
                                   r"Blvd|Boulevard|Way|Ct|Court|Cir|Circle|Pl|Place|Ter|Terrace|Pkwy|Hwy)\b", re.I),
    "a parcel number": re.compile(r"\b\d{3}-\d{3}-\d{2}\b|(?<![\d.])\d{8}(?![\d.])"),
    "a parcel or address code": re.compile(r"\b(?:H[0-9A-F]{16}|S?\d{15,19}|(?=[0-9a-f]*[a-f])[0-9a-f]{16})\b")}
DATE = r"(\d{4}-\d\d-\d\d)?"
RECORDS = {"city": r".+", "report_year": r"20\d\d", "housing_type": r"House|Attached house|Mobile home|2 to 4 units|5 or more units|Backyard unit \(ADU\)",
           "tenure": r"Owner|Renter", "approval_date": DATE, "units_approved": r"\d*", "permit_date": DATE, "units_permitted": r"\d*",
           "final_date": DATE, "units_finished": r"\d*", "date_after_report_year": r"(yes)?"}
TOTALS = ["city", "section", "measure", "housing_type", "value", "unit", "middle_half_low", "middle_half_high", "records",
          "source", "last_updated", "status", "period", "caution"]
PAGE = {"index.html", "404.html", "settings.js", "story.js", "quarry.js", "vendor/three.min.js", "vendor/three-LICENSE.txt", "vendor/gabarito.woff2",
        "vendor/gabarito-OFL.txt", "data/cities.json", "data/pits.json"}
CITY_KEYS = {"n", "d", "x", "y", "r", "w", "r2", "h", "t", "ty", "b", "v", "o", "u", "s", "k"}


def slug(name: str) -> str:
    return name.lower().replace(" ", "-")


def personal(text: str) -> list[str]:
    return [what for what, p in PERSONAL.items() if p.search(text)]


def files(site: Path, cities: list) -> list[str]:
    want = PAGE | {f"downloads/{kind}/{slug(c['n'])}-{name}.csv" for c in cities
                   for kind, name in (("totals", "permit-totals"), ("state-records", "state-permit-records"))}
    have = {p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file()}
    return [f"unexpected file: {f}" for f in sorted(have - want)] + [f"missing file: {f}" for f in sorted(want - have)]


def city_data(cities: list, today: dt.date) -> list[str]:
    out = []
    for c in cities:
        n = c["n"]
        if extra := set(c) - CITY_KEYS:
            out.append(f"{n}: unknown field {sorted(extra)}")
        for w in [*c["w"], *([x[1], x[2], x[3], x[4]] for x in c["b"])]:
            if w[0] is not None and (w[3] < 10 or not 0 <= w[1] <= w[0] <= w[2]):
                out.append(f"{n}: a median with under 10 records, or outside its own middle half")
        if sum(v for _, v in c["ty"]) != c["h"]:
            out.append(f"{n}: housing types do not add up to the homes total")
        if not 0 <= c["r2"][1] <= c["r2"][0]:
            out.append(f"{n}: more matched permits than permits")
        portal = any(w[5] == "P" for w in c["w"])
        if portal != bool(c["u"]["P"]) or not c["u"]["S"]:
            out.append(f"{n}: a source has no last-updated date, or a date with no source")
        if any(d and dt.date.fromisoformat(d) > today for d in c["u"].values()):
            out.append(f"{n}: a last-updated date is in the future")
        for hit in personal(json.dumps([c["t"], c["ty"], c["b"]], ensure_ascii=False)):
            out.append(f"{n}: a note holds {hit}")
    return out


def records(path: Path, city: dict) -> list[str]:
    """State records: agreed columns, agreed values, this city only, and they add up to the homes on the map."""
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != list(RECORDS):
            return [f"{path.name}: columns are not the approved ones"]
        rows = list(r)
    out = [f"{path.name}: column {k} holds a value that is not allowed" for k, p in RECORDS.items()
           if not all(re.fullmatch(p, v or "") for v in {x[k] for x in rows})]
    if {x["city"] for x in rows} != {city["n"]}:
        out.append(f"{path.name}: holds another city")
    homes = sum(int(x["units_permitted"] or 0) for x in rows if x["permit_date"][:4] == x["report_year"])
    return out if homes == city["h"] else [*out, f"{path.name}: {homes} homes, but the map shows {city['h']}"]


def totals(path: Path, city: dict) -> list[str]:
    text = path.read_text(encoding="utf-8")
    rows = list(csv.DictReader(text.splitlines()))
    if not rows or list(rows[0]) != TOTALS:
        return [f"{path.name}: columns are not the approved ones"]
    out = [f"{path.name}: holds {hit}" for hit in personal(text)]
    if {x["source"] for x in rows} - {"City portal", "State report", "Clear the Lot"}:
        out.append(f"{path.name}: a row has no single source")
    if any(v in ("", "None", "nan") for x in rows for v in x.values()):
        out.append(f"{path.name}: a cell is blank; use NA")
    for stage, w in zip(STAGES, city["w"]):
        shown = [x["value"] for x in rows if x["section"] == "wait" and x["measure"] == stage]
        if shown != ["NA" if w[0] is None else f"{w[0]:g}"]:
            out.append(f"{path.name}: {stage} does not match the map")
    return out


def settings(site: Path) -> dict:
    text = re.sub(r"^\s*//.*$", "", (site / "settings.js").read_text(encoding="utf-8"), flags=re.M)
    return dict(re.findall(r'^\s*(\w+):\s*"([^"]*)"', text, re.M))


def launch(site: Path) -> list[str]:
    """Settings that must be filled before the site goes public."""
    s = settings(site)
    return [f"site/settings.js: {k} is empty" for k in ("creditName", "creditUrl", "correctionsForm", "issues", "goatcounter") if not s.get(k)]


def check(site: Path = SITE, today: dt.date | None = None) -> list[str]:
    cities = json.loads((site / "data/cities.json").read_text(encoding="utf-8"))
    out = files(site, cities) + city_data(cities, today or dt.date.today())
    if out and any("missing" in x for x in out):
        return out
    for c in cities:
        out += records(site / f"downloads/state-records/{slug(c['n'])}-state-permit-records.csv", c)
        out += totals(site / f"downloads/totals/{slug(c['n'])}-permit-totals.csv", c)
    return out


if __name__ == "__main__":
    problems = check() + (launch(SITE) if "--launch" in sys.argv else [])
    print("\n".join(problems) or "Site checks passed.")
    sys.exit(bool(problems))
