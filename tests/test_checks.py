"""Each test plants one thing that must never be published, and expects the check to find it."""
import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from pipeline import checks

ROOT = Path(__file__).resolve().parent.parent
STATE, TOTAL = "downloads/state-records/brea-state-permit-records.csv", "downloads/totals/brea-permit-totals.csv"


@pytest.fixture(scope="module")
def copied(tmp_path_factory):
    return shutil.copytree(ROOT / "site", tmp_path_factory.mktemp("s") / "site")


@pytest.fixture
def site(copied):
    """The real site, put back after each test."""
    yield copied
    shutil.copytree(ROOT / "site", copied, dirs_exist_ok=True)
    for p in copied.rglob("*"):
        if p.is_file() and not (ROOT / "site" / p.relative_to(copied)).exists():
            p.unlink()


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def test_the_real_site_passes():
    assert checks.check() == []


@pytest.mark.parametrize("name", ["downloads/portal/brea.csv", "data/permits.json", "downloads/totals/brea-raw.csv"])
def test_any_extra_file_stops(site, name):
    (site / name).parent.mkdir(parents=True, exist_ok=True)
    (site / name).write_text("x")
    assert f"unexpected file: {name}" in checks.check(site)


def test_missing_download_stops(site):
    (site / TOTAL).unlink()
    assert f"missing file: {TOTAL}" in checks.check(site)


@pytest.mark.parametrize("text, what", [
    ("write to jane.doe@example.com", "an email address"), ("call (714) 555-0100", "a phone number"), ("see 123 Example Street", "a street address"),
    ("parcel 000-000-00", "a parcel number"), ("parcel 00000000", "a parcel number"), ("H00000000000000AB", "a parcel or address code"),
    ("00000000000000ab", "a parcel or address code"), ("S0000000000000000", "a parcel or address code")])
def test_personal_details_are_found(site, text, what):
    assert what in checks.personal(text)
    edit(site / TOTAL, "City totals only.", text + " City totals only.")
    assert any(what in x for x in checks.check(site))


@pytest.mark.parametrize("text", ["60,521 homes", "January 1, 2020", "2018 to 2025", "331 of 2,428 issued permits", "2023-01-01", "5.2 months"])
def test_ordinary_figures_are_not_personal(text):
    assert checks.personal(text) == []


def test_extra_column_in_state_records_stops(site):
    p = site / STATE
    p.write_text("\n".join(x + (",apn" if i == 0 else ",1") for i, x in enumerate(p.read_text(encoding="utf-8").splitlines())), encoding="utf-8")
    assert any("columns are not the approved ones" in x for x in checks.check(site))


def test_free_text_in_state_records_stops(site):
    edit(site / STATE, ",House,", ",House at the corner,")
    assert any("holds a value that is not allowed" in x for x in checks.check(site))


def test_lost_state_row_stops(site):
    p = site / STATE
    rows = p.read_text(encoding="utf-8").splitlines()
    counted = next(i for i, x in enumerate(rows) if i and (v := x.split(","))[6][:4] == v[1] and v[7] not in ("", "0"))
    p.write_text("\n".join(rows[:counted] + rows[counted + 1:]), encoding="utf-8")
    assert any("but the map shows" in x for x in checks.check(site))


def change(site, fn):
    p = site / "data/cities.json"
    cities = json.loads(p.read_text(encoding="utf-8"))
    fn(next(c for c in cities if c["n"] == "Brea"))
    p.write_text(json.dumps(cities), encoding="utf-8")


@pytest.mark.parametrize("fn, says", [
    (lambda c: c.update(apn_key=1), "unknown field"),
    (lambda c: c["w"].__setitem__(1, [5.0, 4.0, 6.0, 9, 0, "P"]), "under 10 records"),
    (lambda c: c.update(h=c["h"] + 1), "do not add up"),
    (lambda c: c["u"].update(P=None), "no last-updated date"),
    (lambda c: c["u"].update(P="2999-01-01"), "in the future"),
    (lambda c: c["w"][1].__setitem__(0, c["w"][1][0] + .1), "does not match the map")])
def test_bad_city_figures_stop(site, fn, says):
    change(site, fn)
    assert any(says in x for x in checks.check(site, dt.date(2027, 1, 1)))


def test_launch_needs_every_setting(tmp_path):
    (tmp_path / "settings.js").write_text('// creditUrl: "x",\nconst S = {\n creditName: "A",\n creditUrl: "",\n};')
    left = " ".join(checks.launch(tmp_path))
    assert "creditName" not in left and all(k in left for k in ("creditUrl", "correctionsForm", "issues", "goatcounter"))


def test_nothing_else_in_the_folder_holds_records():
    """Everything git would publish, not only the site: the repository is public too."""
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    names = [n for n in names if n and (ROOT / n).exists()]
    assert [n for n in names if n.endswith((".csv", ".parquet", ".xlsx", ".db")) and not n.startswith("site/downloads/")] == []
    for n in names:
        if n.startswith(("history/", "data/")) and not n.endswith("outlines.json"):
            assert checks.personal((ROOT / n).read_text(encoding="utf-8")) == [], n
