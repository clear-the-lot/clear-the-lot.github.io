"""The quarterly update: one command, run after collecting new records in clear-the-lot.

    python update.py                                          build, check, and say what changed
    python update.py --keep "Irvine=the portal timed out"     keep Irvine's last good portal figures and their date
    python update.py --accept "Tustin=type list corrected"    publish a large change, with the reason

It changes files in this folder only. It sends nothing to GitHub and nothing to any city. If any check fails, the
site stays exactly as it was.
"""
import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from pipeline import build, changes, checks

ROOT = Path(__file__).resolve().parent
CTL = ROOT.parent / "clear-the-lot"


def stop(title: str, lines: list[str], hint: str = "") -> None:
    sys.exit("\n".join([f"STOPPED, nothing was changed. {title}", *[f"  - {x}" for x in lines], *([hint] if hint else [])]))


def reasons(items: list[str], known: set, flag: str) -> dict:
    out = {}
    for item in items:
        name, _, why = item.partition("=")
        if name not in known or not why.strip():
            stop(f'{flag} needs "City=reason", with the city spelled as on the site.', [item])
        out[name] = why.strip()
    return out


def export(ctl: Path, out: Path) -> None:
    python = next((p for p in (ctl / ".venv/Scripts/python.exe", ctl / ".venv/bin/python") if p.exists()), None)
    if python is None:
        stop("clear-the-lot has no .venv. See its README, Setup.", [str(ctl)])
    done = subprocess.run([str(python), "-B", str(ROOT / "pipeline/export.py"), str(ctl), str(out)], cwd=ctl, capture_output=True, text=True)
    if done.returncode:
        stop("clear-the-lot could not produce the figures.", done.stderr.strip().splitlines()[-3:])
    print(done.stdout.strip())


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def assemble(root: Path, staged: Path, keep: dict, accept: dict, today: dt.date) -> tuple[list, dict]:
    """Cities for the site, after every judgment check. `staged` holds export.py's output."""
    figures, sources, written = read(staged / "figures.json"), read(root / "data/sources.json"), read(root / "data/notes.json")
    live = root / "site/data/cities.json"
    old = {c["n"]: c for c in read(live)} if live.exists() else {}
    outlines = read(root / "data/outlines.json")
    if set(figures) != {o["n"] for o in outlines}:
        stop("The figures do not cover the same cities as the map.", sorted(set(figures) ^ {o["n"] for o in outlines}))
    new = [build.city(o, figures[o["n"]], written["cities"], sources, written["issued_starts"]) for o in outlines]
    cannot = [n for n in keep if n not in old or not old[n]["u"]["P"]]
    if cannot:
        stop("These cities have no earlier portal figures to keep.", cannot)
    new = [build.keep_portal(c, old[c["n"]]) if c["n"] in keep else c for c in new]
    if undated := [c["n"] for c in new if c["n"] in old and build.undated(old[c["n"]], c)]:
        stop("Portal figures changed but the collection date did not.", undated, "Update the date in data/sources.json, or use --keep.")
    big = {c["n"]: why for c in new if c["n"] in old and (why := changes.big_changes(old[c["n"]], c))}
    if left := [f"{n}: {'; '.join(why)}" for n, why in big.items() if n not in accept]:
        stop("Large changes need a reason.", left, 'Look into each one, then use --accept "City=reason" or --keep "City=reason".')
    if extra := sorted(set(accept) - set(big)):
        stop("--accept was given for a city with no large change.", extra)
    return new, old


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep", action="append", default=[], metavar="CITY=REASON")
    ap.add_argument("--accept", action="append", default=[], metavar="CITY=REASON")
    ap.add_argument("--clear-the-lot", type=Path, default=CTL, help="folder with the records (default: beside this one)")
    args, today = ap.parse_args(), dt.date.today()
    known = {o["n"] for o in read(ROOT / "data/outlines.json")}
    keep, accept = reasons(args.keep, known, "--keep"), reasons(args.accept, known, "--accept")
    with tempfile.TemporaryDirectory() as tmp:
        staged, site = Path(tmp) / "export", Path(tmp) / "site"
        staged.mkdir()
        export(args.clear_the_lot.resolve(), staged)
        cities, old = assemble(ROOT, staged, keep, accept, today)
        facts, wrong = build.story(cities, staged / "records")
        if wrong:
            stop("A sentence in the story is no longer true. Rewrite it in site/index.html and its rule in pipeline/build.py.", wrong)
        reports = read(ROOT / "data/sources.json")["state"]["reports"]
        shutil.copytree(ROOT / "site", site)
        for made in ("data", "downloads"):
            shutil.rmtree(site / made, ignore_errors=True)
        write(site / "data/cities.json", "[" + ",\n".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in cities) + "]\n")
        write(site / "data/pits.json", json.dumps(build.pits(cities), separators=(",", ":")) + "\n")
        (site / "downloads/totals").mkdir(parents=True)
        for c in cities:
            build.write_totals(c, reports, site / "downloads/totals")
            source = staged / f"records/{checks.slug(c['n'])}.csv"
            write(site / f"downloads/state-records/{checks.slug(c['n'])}-state-permit-records.csv", source.read_text(encoding="utf-8"))
        write(site / "index.html", build.bake((site / "index.html").read_text(encoding="utf-8"), facts))
        if problems := checks.check(site, today):
            stop("The site holds something it should not.", problems)
        for made in ("data", "downloads"):
            shutil.rmtree(ROOT / "site" / made, ignore_errors=True)
            shutil.copytree(site / made, ROOT / "site" / made)
        shutil.copy2(site / "index.html", ROOT / "site/index.html")
    quarter = f"{today.year}-Q{(today.month + 2) // 3}"
    write(ROOT / f"history/{quarter}.json", json.dumps(
        {"built": today.isoformat(), "kept": keep, "accepted": accept,
         "cities": {c["n"]: {k: c[k] for k in ("u", "w", "b", "o", "r2", "h", "ty") if k in c} for c in cities}},
        ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n")
    checked = read(ROOT / "data/notes.json")["checked"]
    reread = [c["n"] for c in cities if c["u"]["P"] and c["u"]["P"] > checked]
    text = changes.report(list(old.values()), cities, accept, keep, reread)
    write(ROOT / "changes.md", text)
    print("\n" + text + f"\nBuilt. Figures saved in history/{quarter}.json. This summary is in changes.md.")


if __name__ == "__main__":
    main()
