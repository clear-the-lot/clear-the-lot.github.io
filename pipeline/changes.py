"""What changed since the version on the site, and is any of it too big to publish without a reason?

`big_changes` is the judgment call in this pipeline. The limits below are ASSUMPTIONS, picked to catch a broken
pull (records vanish) and a broken rule (a median jumps), not to hide real change. tests/test_changes.py says what
it must do.
"""
WAITS = ["Application", "Issued", "Finalized"]
MONTHS, SHARE, LOST, HOMES = 2.0, .30, .10, .10


def _jump(old: float, new: float) -> bool:
    return abs(new - old) > max(MONTHS, SHARE * old)


def big_changes(old: dict, new: dict) -> list[str]:
    """Reasons this city needs a person to look before it is published. Empty means nothing unusual."""
    out = []
    for name, a, b in zip(WAITS, old["w"], new["w"]):
        if a[0] is not None and b[0] is None:
            out.append(f"{name}: had {a[0]} months, now has no figure")
        elif a[0] is not None and a[5] != b[5]:
            out.append(f"{name}: source changed from {source(a)} to {source(b)}")
        elif a[0] is not None and _jump(a[0], b[0]):
            out.append(f"{name}: {a[0]} to {b[0]} months")
        if a[5] == b[5] and a[3] >= 10 and b[3] < a[3] * (1 - LOST):
            out.append(f"{name}: records fell from {a[3]:,} to {b[3]:,}")
    if abs(new["h"] - old["h"]) > max(10, HOMES * old["h"]):
        out.append(f"Homes permitted: {old['h']:,} to {new['h']:,}")
    return out


def source(w: list) -> str:
    return "city portal" if w[5] == "P" else "state report"


def _show(w: list) -> str:
    return "not shown" if w[0] is None else f"{w[0]:.1f} ({w[3]:,}, {source(w)})"


def report(old: list, new: list, accepted: dict, kept: dict, reread: list[str]) -> str:
    """The pull request text: one row per figure that changed."""
    was = {c["n"]: c for c in old}
    rows, same = [], 0
    for c in new:
        o, mark = was.get(c["n"]), {True: " **check**", False: ""}
        if o is None:
            rows.append(f"| {c['n']} | new city | | |")
            continue
        big, before = bool(big_changes(o, c)), len(rows)
        for name, a, b in zip(WAITS, o["w"], c["w"]):
            if a[0] != b[0] or a[3] != b[3] or a[5] != b[5]:
                rows.append(f"| {c['n']}{mark[big]} | {name} | {_show(a)} | {_show(b)} |")
        if o["h"] != c["h"]:
            rows.append(f"| {c['n']}{mark[big]} | Homes permitted | {o['h']:,} | {c['h']:,} |")
        same += len(rows) == before
    out = ["## What changed", ""]
    if rows:
        out += ["Months, with records and source in brackets.", "", "| City | Figure | Before | Now |", "|---|---|---|---|", *rows, ""]
    out += [f"{same} of {len(new)} areas have the same waits and homes as before."]
    if kept:
        out += ["", "## Kept from the last version", "", *[f"- **{c}:** portal figures not updated. {why}" for c, why in kept.items()]]
    if accepted:
        out += ["", "## Large changes, and why they are right", "", *[f"- **{c}:** {why}" for c, why in accepted.items()]]
    if reread:
        out += ["", "## Notes to read again", "", "These cities have newer portal records than their written notes:", "",
                *[f"- {c}" for c in reread]]
    return "\n".join(out) + "\n"
