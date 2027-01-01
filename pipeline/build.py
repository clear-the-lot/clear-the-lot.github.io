"""Step 2. Turn city totals into the files the website reads. No raw records, no network."""
import csv
import datetime as dt
import json
import math
import re
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import polylabel, unary_union

from pipeline.checks import STAGES, TOTALS, slug

LARGE = 3.0                     # ASSUMPTION: types 3 months or more apart count as "varies by type"
NOT_COLLECTED = "We have not collected city portal records here yet."
ORDER = {"check": 0, "way": 1, "gap": 2}


# ---------- cities.json ----------
def notes(name: str, f: dict, written: dict) -> list:
    out = [[x["kind"], x["source"], x["text"]] for x in written.get(name, [])]
    late, dates = f["r2"][2:4]
    if late >= 10:
        out.insert(0, ["check", "State report", f"{late:,} of {dates:,} dates fall after the report year they are filed under. "
                       "The error is in the state's published file. We cannot tell who introduced it."])
    if not any(w[5] == "P" for w in f["w"]) and not any(x[0] == "gap" and x[1] == "City portal" for x in out):
        out.append(["gap", "City portal", NOT_COLLECTED])
    return sorted(out, key=lambda x: ORDER[x[0]])


def city(outline: dict, f: dict, written: dict, sources: dict, starts: dict) -> dict:
    full = [x[1] for x in f["b"] if x[6]]
    gap = round(max(full) - min(full), 1) if len(full) > 1 else None
    portal = any(w[5] == "P" for w in f["w"])
    c = {**outline, **f, "t": notes(outline["n"], f, written), "v": None if gap is None else [gap, int(gap >= LARGE)],
         "u": {"P": sources["portal"].get(outline["n"]) if portal else None, "S": sources["state"]["downloaded"]}}
    if outline["n"] in starts:          # its portal Issued wait does not start at the permit application
        c["k"] = starts[outline["n"]]
    return c


def keep_portal(new: dict, old: dict) -> dict:
    """A city whose pull failed: its last good portal figures, types, open count and date. State figures still update."""
    w = [o if o[5] == "P" else n if n[5] == "S" else [None, None, None, 0, 0, "S"] for o, n in zip(old["w"], new["w"])]
    out = {**new, "w": w, "b": old["b"], "v": old["v"], "u": {"P": old["u"]["P"], "S": new["u"]["S"]}}
    out.pop("o", None)
    return {**out, **({"o": old["o"]} if "o" in old else {})}


def portal_figures(c: dict) -> list:
    return [[w for w in c["w"] if w[5] == "P"], [x for x in c["b"] if x[5] == "city"], c.get("o")]


def undated(old: dict, new: dict) -> bool:
    """Portal figures moved, but nobody recorded a new collection date."""
    return bool(new["u"]["P"]) and old["u"]["P"] == new["u"]["P"] and portal_figures(old) != portal_figures(new)


# ---------- the 3D pits: one terrace per month ----------
RIM, REACH = .9, .80            # ground left between cities; how far in the last terrace starts


def _shape(d: str):
    out = Polygon()
    for ring in filter(str.strip, d.split("Z")):
        pts = [tuple(map(float, p.split())) for p in re.split("[ML]", ring.strip()) if p.strip()]
        out = out.symmetric_difference(Polygon(pts).buffer(0))
    return out


def _parts(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .15]


def _pack(g):
    ring = lambda r: [[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]]
    return [[ring(p.exterior)] + [ring(h) for h in p.interiors if Polygon(h).area > .15] for p in _parts(g)]


def pits(cities: list) -> dict:
    shapes = [_shape(c["d"]) for c in cities]
    land = unary_union([g.buffer(.6) for g in shapes]).buffer(-.3).simplify(.3)
    inner = [g.buffer(-RIM, join_style=2) for g in shapes]
    reach = []
    for g in inner:
        big = max(_parts(g), key=lambda p: p.area)
        reach.append(big.exterior.distance(polylabel(big, .5)))
    stages, tops = [], []
    for s in range(3):
        stage = []
        for c, g, rad in zip(cities, inner, reach):
            w = c["w"][s]
            steps = 1 if w[0] is None else max(1, math.ceil(w[0]))
            levels = []
            for k in range(steps):
                q = g.buffer(-rad * REACH * k / steps, join_style=2).simplify(.12)
                levels.append(_pack(q.segmentize(3.2) if w[4] and w[0] is not None else q))
            stage.append(levels)
        stages.append(stage)
        holes = unary_union([Polygon(p[0], p[1:]).buffer(0) for levels in stage for p in levels[0]])
        tops.append(_pack(land.difference(holes)))
    return {"pits": stages, "tops": tops, "land": _pack(land)}


# ---------- the city totals download ----------
def totals_rows(c: dict, reports: str) -> list[dict]:
    rows = []

    def add(section, measure, **o):
        rows.append({**dict.fromkeys(TOTALS, "NA"), "city": c["n"], "section": section, "measure": measure, "housing_type": "all",
                     "source": "State report", "status": "shown", "caution": "none", **o})
        src = rows[-1]["source"]
        rows[-1]["last_updated"] = {"City portal": c["u"]["P"], "State report": c["u"]["S"]}.get(src) or "NA"

    na = lambda v: "NA" if v is None else f"{v:g}" if isinstance(v, float) else v
    for text in ("City totals only. This file has no individual permits. NA means there is no figure, not zero.",
                 "Prototype, not legal or financial advice. Check with the city before relying on a figure.",
                 "Waits are medians of elapsed months, all sides included: they also hold the applicant's time, and cannot show who caused a "
                 "wait. Homes still waiting are in no median, so waits read shorter than the truth.",
                 "City portal and state report (APR) figures are separate rows and are never averaged together. In Brea and Orange the portal wait for issued ends on the state report's permit date. The state report is used only where "
                 "there is no city portal figure."):
        add("about", "read first", source="Clear the Lot", status="note", caution=text)
    add("homes", "homes permitted", value=c["h"], unit="homes", period=reports)
    for t, n in c["ty"]:
        add("homes", "homes permitted", housing_type=t, value=n, unit="homes", period=reports)
    doubt = {1: "Doubtful: many records show both steps on one day or almost.", 2: "Doubtful: many dates fall after their report year.",
             4: "Doubtful: our file for this city stops on July 1, 2024."}
    begins = "From the day the city called the housing application complete to "
    what = {False: ("Planning application to planning approval.", "Permit application to building permit.",
                    "Building permit to the final date in the city portal. Mostly construction time."),
            True: (begins + "planning approval.", begins + "the building permit. Can include planning approval, so do not compare it with a city portal figure.",
                   "Building permit to the day the home was ready to live in. Mostly construction time.")}
    issued = c.get("k", what[False][1])
    what[False] = (what[False][0], issued, what[False][2])
    missing = any(t[2] == NOT_COLLECTED for t in c["t"])
    for i, (stage, w) in enumerate(zip(STAGES, c["w"])):
        none, state = w[0] is None, w[5] == "S"
        why = ("City portal not collected yet, and too few usable state dates to show a wait." if missing else
               "Too few usable dates to show a wait.") if none else doubt.get(w[4], "")
        early = "Preliminary: under 20 records." if not none and w[3] < 20 else ""
        add("wait", stage, value=na(w[0]), unit="months", middle_half_low="NA" if none else na(w[1]),
            middle_half_high="NA" if none else na(w[2]), records=w[3], source="State report" if state else "City portal",
            status="not shown" if none else "doubtful" if w[4] else "preliminary" if w[3] < 20 else "shown",
            period="step finished 2023 to 2025" if state else "applications since 2023-01-01" if i < 2 else "permits issued since 2023-01-01",
            caution=" ".join(filter(None, [what[state][i], why, early])))
    if "o" in c:
        add("wait", "still waiting", value=c["o"], unit="applications", source="City portal", caution="Open applications, in no median.")
    for t, med, lo, hi, n, label, compared in c["b"]:
        add("wait by type", "issued", housing_type=t, value=na(med), unit="months", middle_half_low=na(lo), middle_half_high=na(hi),
            records=n, source="City portal", status="shown" if compared else "not compared", period="applications since 2023-01-01",
            caution=" ".join(filter(None, [
                c.get("k", ""),
                "Dates are from the city portal. The housing type is the state's label." if label == "state" else "",
                "" if compared else "Not compared: few permits, one batch, or type unclear."])) or "none")
    n, hit, late, dates = c["r2"]
    add("backyard units", "permits since 2021", value=n, unit="permits", period="since 2021")
    add("backyard units", "matched to an application", value=hit, unit="permits", period="since 2021",
        caution="A missing match can come from how the city filed or from how we match."
                + (" Too few permits to show a share." if n < 10 else ""))
    add("dates", "dates checked", value=dates, unit="dates")
    add("dates", "dates after their report year", value=late, unit="dates")
    for kind, src, text in c["t"]:
        add("city note", {"check": "check this", "way": "how this city records it", "gap": "what we are missing"}[kind],
            source=src, status="note", caution=text)
    return rows


def write_totals(c: dict, reports: str, folder: Path) -> None:
    with open(folder / f"{slug(c['n'])}-permit-totals.csv", "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, TOTALS, lineterminator="\n")
        out.writeheader()
        out.writerows(totals_rows(c, reports))


# ---------- numbers inside the story ----------
def day(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def story(cities: list, records: Path) -> tuple[dict, list[str]]:
    """Numbers to write into the page, and sentences that are no longer true and need a person."""
    by, wrong = {c["n"]: c for c in cities}, []
    homes, adu, hit = (sum(f(c) for c in cities) for f in (lambda c: c["h"], lambda c: c["r2"][0], lambda c: c["r2"][1]))
    lf, full, ir, sa, sj = (by[n] for n in ("Lake Forest", "Fullerton", "Irvine", "Santa Ana", "San Juan Capistrano"))
    split = {t[0]: t for t in lf["b"]}
    vary = sorted(c["n"] for c in cities if c["v"] and c["v"][1] and c["n"] != "Lake Forest")
    must = {
        "Irvine has more than one in four homes": ir["h"] > homes / 4 and ir["h"] == max(c["h"] for c in cities),
        "Lake Forest's backyard units wait longer than its other new homes": lf["v"] and lf["v"][1] and "Other new homes" in split
            and split["Backyard units"][1] > split["Other new homes"][1],
        "other cities also split by 3 months or more": len(vary) > 1,
        "Fullerton has many dates after their report year": full["r2"][2] >= 100,
        "Irvine and Santa Ana show a portal wait": all(c["w"][1][5] == "P" and c["w"][1][0] is not None for c in (ir, sa)),
        "Santa Ana's file stops on July 1, 2024": sa["w"][1][4] == 4,
        "Irvine's wait is known for 331 permits": ir["w"][1][3] == 331}
    with open(records / f"{slug(sj['n'])}.csv", encoding="utf-8", newline="") as f:
        approved = [r["approval_date"] for r in csv.DictReader(f) if r["housing_type"].startswith("Backyard") and r["approval_date"]]
    must["San Juan Capistrano has 18 backyard units with an approval date, 15 of them January 1, 2020"] = (len(approved), approved.count("2020-01-01")) == (18, 15)
    wrong = [s for s, ok in must.items() if not ok]
    if wrong:
        return {}, wrong
    f = lambda v: f"{v:,}" if isinstance(v, int) else f"{v:.1f}"
    dates = [c["u"]["P"] for c in cities if c["u"]["P"]]
    return {"homes": f(homes), "irvine-homes": f(ir["h"]), "adu": f(adu), "adu-matched": f(hit), "adu-missing": f(adu - hit),
            "lf": f(lf["w"][1][0]), "lf-adu": f(split["Backyard units"][1]), "lf-other": f(split["Other new homes"][1]),
            "vary": listed(vary), "fullerton-late": f(full["r2"][2]), "fullerton-dates": f(full["r2"][3]),
            "irvine-wait": f(ir["w"][1][0]), "santa-ana-wait": f(sa["w"][1][0]),
            "portal-first": day(min(dates)), "portal-last": day(max(dates)), "state-date": day(cities[0]["u"]["S"])}, []


def bake(html: str, facts: dict) -> str:
    """Fill every <b data-fact="name">…</b> in the page."""
    used = set(re.findall(r'data-fact="([^"]+)"', html))
    if used != set(facts):
        raise ValueError(f"page and facts disagree: {sorted(used ^ set(facts))}")
    return re.sub(r'(<(\w+)[^>]*\bdata-fact="([^"]+)"[^>]*>)[^<]*(</\2>)', lambda m: m[1] + facts[m[3]] + m[4], html)
