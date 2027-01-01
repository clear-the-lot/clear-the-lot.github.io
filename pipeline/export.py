"""Step 1. Ask clear-the-lot for city totals and the approved state records. Runs in clear-the-lot's own Python.

This is the only file that touches raw records, and it writes none of them. Two outputs:
  figures.json       counts and medians per city
  records/<city>.csv the state's permit records, with the columns public_download.py allows
City portal permit records are never written, whatever cities.json says.

Run by update.py:  <clear-the-lot python> pipeline/export.py <clear-the-lot folder> <output folder>
"""
import json
import sys
from pathlib import Path

CTL, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(CTL))

import pandas as pd                                     # noqa: E402
import city_waits                                       # noqa: E402
import eda_outliers                                     # noqa: E402
import pipeline                                         # noqa: E402
import public_download as pdl                           # noqa: E402
from clean import clean_a, clean_a2                     # noqa: E402

WAITS = ["application to approval", "application to permit", "permit to final"]
MIN_N, FULL = 10, 30            # ASSUMPTION: under 10 records no median; under 30 a type is shown but not compared
STOPS_EARLY = "Santa Ana"       # the released file ends July 1, 2024
TYPES = {"Backyard unit (ADU)": "Backyard units", "House": "Houses", "Attached or multi-family": "Multi-family",
         "Type not named": "Other new homes"}
RENAME = {("Tustin", "Type not named"): "Type not named", ("Westminster", "Type not named"): "Houses or duplexes"}
ONE_NAME = {"Anaheim", "Yorba Linda"}                   # one permit name for every home, so no split
LEFT_OUT = {("Garden Grove", "Attached or multi-family"), ("Garden Grove", "Type not named")}   # see that city's note
NOT_COMPARED = {("Tustin", "Type not named"), ("Orange", "Houses"), ("Santa Ana", "Other new homes")}   # see their notes
STATE_LABEL = {"Huntington Beach", "Orange"}            # types use the state's label, not the city's
OWN_SPLIT = {                                           # cities split by something better than the permit name
    "Irvine": ("home", {"ADUs": "Backyard units", "Condominiums": "Condominiums", "Tract houses": "Tract houses",
                        "Apartments": "Apartments"}),
    "Orange": ("unit", {"ADU": "Backyard units", "SFD": "Houses"}),
    "Santa Ana": ("unit", {"ADU": "Backyard units", "other": "Other new homes"})}
HOMES = {"Backyard unit (ADU)": "Backyard units", "House": "Houses", "Attached house": "Attached houses",
         "2 to 4 units": "2 to 4 units", "5 or more units": "5 or more units", "Mobile home": "Mobile homes"}


def num(v):
    return None if v is None or pd.isna(v) else float(v)


def wait(row: dict, portal: bool, city: str, stage: int) -> list:
    """[median, low, high, records, doubt, source]. Doubt: 1 same-day, 2 dates after the report year, 4 file ends early."""
    n, med = int(row["records"]), num(row["median_months"])
    same = row["same_day_records"] / n if n else 0
    if portal:
        doubt = 4 if city == STOPS_EARLY and stage else 1 if same > .25 else 0
    else:
        late = "after their report year" in row["check_before_using"]
        doubt = 2 if late else 1 if n and (same > .25 or (med is not None and med <= .5)) else 0
    return [med, num(row["middle_half_from"]), num(row["middle_half_to"]), n, doubt, "P" if portal else "S"]


def waits(portal: pd.DataFrame, state: pd.DataFrame, city: str) -> list:
    """The city portal leads. The state report is used only where there is no portal figure. Never blended."""
    out = []
    for i, label in enumerate(WAITS):
        pick = lambda f: f[(f.city == city) & (f["wait"] == label) & (f.housing_type == "All")].to_dict("records")
        p, s = pick(portal), pick(state)
        out.append(wait(p[0], True, city, i) if p else wait(s[0], False, city, i) if s else [None, None, None, 0, 0, "S"])
    return out


def by_type(portal: pd.DataFrame, permits: pd.DataFrame, city: str) -> list:
    rows = []
    if city in OWN_SPLIT:
        col, names = OWN_SPLIT[city]
        p = permits[(permits.city == city) & (permits.start >= city_waits.START)]
        for key, label in names.items():
            s = city_waits.summary(p.loc[p[col] == key, "wait"])
            rows.append((label, s["median"], s["q1"], s["q3"], s["n"]))
    elif city not in ONE_NAME:
        p = portal[(portal.city == city) & (portal["wait"] == WAITS[1]) & (portal.housing_type != "All")]
        for r in p.to_dict("records"):
            if (city, r["housing_type"]) not in LEFT_OUT:
                rows.append((RENAME.get((city, r["housing_type"]), TYPES[r["housing_type"]]), num(r["median_months"]),
                             num(r["middle_half_from"]), num(r["middle_half_to"]), int(r["records"])))
    order = ["Backyard units", "Houses", "Houses or duplexes", "Condominiums", "Tract houses", "Apartments", "Multi-family",
             "Other new homes", "Type not named"]
    return [[*r, "state" if city in STATE_LABEL else "city", int(r[4] >= FULL and (city, r[0]) not in NOT_COMPARED)]
            for r in sorted(rows, key=lambda r: order.index(r[0])) if r[1] is not None and r[4] >= MIN_N]


def still_waiting(permits: pd.DataFrame, city: str) -> int:
    """Applications with no permit yet. Which statuses count as open is eda_outliers.py's ASSUMPTION."""
    if city == "Irvine":
        p = eda_outliers.read("irvine_permits.csv")
        return int(((p.status == "pending") & (p.case_type != eda_outliers.RBP)).sum())
    w = permits[(permits.city == city) & permits.issued.isna() & permits.start.notna()]
    named = eda_outliers.OPEN_STATUSES.get(city)
    return int((w.status.isin(named) if named else ~w.status.isin(eda_outliers.NOT_OPEN)).sum())


def reporting() -> dict:
    """Backyard-unit permits since 2021, how many match an application, late dates, all dates. State report."""
    raw, raw2 = pipeline.load_raw()
    a, a2 = clean_a(raw), clean_a2(raw2)
    parcels, places = set(zip(a.city, a.apn_norm)), set(zip(a.city, a.addr_norm))
    adu = a2[(a2.bp_date >= "2021") & (a2.UNIT_CAT == "ADU")]
    hit = pd.Series([(x != "" and (c, x) in parcels) or (y != "" and (c, y) in parcels) or (d != "" and (c, d) in places)
                     for c, x, y, d in zip(adu.city, adu.apn_norm, adu.prior_apn_norm, adu.addr_norm)], index=adu.index)
    steps = ("ent_date", "bp_date", "co_date")
    late = sum((a2[k].dt.year > a2.year).fillna(False).astype(int) for k in steps)
    dated = sum(a2[k].notna().astype(int) for k in steps)
    return {pdl.city_name(c): [int((adu.city == c).sum()), int(hit[adu.city == c].sum()), int(late[a2.city == c].sum()),
                               int(dated[a2.city == c].sum())] for c in a2.city.unique()}


def main() -> None:
    if (str(city_waits.START.date()), city_waits.MIN_N) != ("2023-01-01", 10):
        raise SystemExit("city_waits.py changed its start date or its minimum. Update the definitions at #how in site/index.html, then this line.")
    portal, state = pd.DataFrame(pdl.portal_waits()), pd.DataFrame(pdl.state_waits())
    permits, records, report = eda_outliers.load_permits(), pdl.state_records(), reporting()
    (OUT / "records").mkdir(parents=True, exist_ok=True)
    figures = {}
    for city, r in records.groupby("city"):
        same = r[r.permit_date.str[:4] == r.report_year]            # counted once, in the year the permit was issued
        homes = same.units_permitted.replace("", "0").astype(float).groupby(same.housing_type).sum()
        ty = [[label, int(homes.get(k, 0))] for k, label in HOMES.items() if homes.get(k, 0)]
        if set(homes[homes > 0].index) - set(HOMES):
            raise SystemExit(f"{city}: the state file has a housing type this script does not know")
        figures[city] = {"w": waits(portal, state, city), "b": by_type(portal, permits, city), "r2": report[city],
                         "h": sum(n for _, n in ty), "ty": ty}
        if open_now := still_waiting(permits, city):
            if open_now >= MIN_N:
                figures[city]["o"] = open_now
        r.to_csv(OUT / "records" / f"{pdl.slug(city)}.csv", index=False, encoding="utf-8", lineterminator="\n")
    (OUT / "figures.json").write_text(json.dumps(figures, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(figures)} cities, {len(records):,} state records")


if __name__ == "__main__":
    main()
