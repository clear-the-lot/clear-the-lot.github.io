"""The build: a failed city keeps its last good figures, dates are honest, and the story stays true."""
import copy
import json
import re
from pathlib import Path

import pytest

import update
from pipeline import build

ROOT = Path(__file__).resolve().parent.parent
CITIES = json.loads((ROOT / "site/data/cities.json").read_text(encoding="utf-8"))
STATE = ROOT / "site/downloads/state-records"


def city(name):
    return copy.deepcopy(next(c for c in CITIES if c["n"] == name))


def test_failed_pull_keeps_old_portal_figures_and_their_date():
    old, new = city("Tustin"), city("Tustin")
    new["w"] = [[None, None, None, 0, 0, "S"]] * 3
    new["b"], new["u"], new["h"] = [], {"P": "2027-03-31", "S": "2027-04-01"}, old["h"] + 5
    kept = build.keep_portal(new, old)
    assert [w for w in kept["w"] if w[5] == "P"] == [w for w in old["w"] if w[5] == "P"]
    assert kept["b"] == old["b"] and kept["u"] == {"P": old["u"]["P"], "S": "2027-04-01"} and kept["h"] == old["h"] + 5


def test_kept_city_never_mixes_a_new_portal_figure_with_an_old_date():
    old, new = city("Tustin"), city("Tustin")
    old["w"][0], new["w"][0] = [6.0, 4.0, 9.0, 50, 0, "S"], [3.0, 2.0, 4.0, 30, 0, "P"]
    assert build.keep_portal(new, old)["w"][0][0] is None


def test_new_portal_figures_need_a_new_date():
    old, new = city("Tustin"), city("Tustin")
    assert not build.undated(old, new)
    new["w"][1][3] += 1
    assert build.undated(old, new)
    new["u"]["P"] = "2027-03-31"
    assert not build.undated(old, new)


@pytest.fixture
def staged(tmp_path):
    """The published figures, as if clear-the-lot had just produced them, in a throwaway folder."""
    root = tmp_path / "root"
    for d in ("data", "site/data"):
        (root / d).mkdir(parents=True)
    for f in ("data/outlines.json", "data/notes.json", "data/sources.json", "site/data/cities.json"):
        (root / f).write_bytes((ROOT / f).read_bytes())
    keys = {"d", "n", "x", "y", "r", "t", "v", "u"}
    figures = {c["n"]: {k: v for k, v in copy.deepcopy(c).items() if k not in keys} for c in CITIES}
    out = tmp_path / "export"
    out.mkdir()

    def run(change=lambda f: None, keep={}, accept={}):
        change(figures)
        (out / "figures.json").write_text(json.dumps(figures), encoding="utf-8")
        return update.assemble(root, out, keep, accept, None)[0]
    return run


def test_same_records_give_the_same_site(staged):
    assert staged() == CITIES


def test_changed_portal_figures_without_a_date_stop(staged):
    with pytest.raises(SystemExit, match="collection date did not"):
        staged(lambda f: f["Tustin"]["w"][1].__setitem__(3, f["Tustin"]["w"][1][3] + 1))


def jump(f):
    f["Tustin"]["h"] *= 2


def test_large_change_stops_until_someone_gives_a_reason(staged):
    with pytest.raises(SystemExit, match="Large changes need a reason"):
        staged(jump)
    assert staged(accept={"Tustin": "checked against the state file"})


def test_reason_for_a_city_that_did_not_change_stops(staged):
    with pytest.raises(SystemExit, match="no large change"):
        staged(accept={"Tustin": "just in case"})


def test_missing_city_stops(staged):
    with pytest.raises(SystemExit, match="same cities as the map"):
        staged(lambda f: f.pop("Tustin"))


def test_keep_works_only_where_there_is_something_to_keep(staged):
    with pytest.raises(SystemExit, match="no earlier portal figures"):
        staged(keep={"Cypress": "portal down"})


@pytest.mark.parametrize("item", ["Tustin", "Tustin=", "Tustn=typo"])
def test_keep_and_accept_need_a_city_and_a_reason(item):
    with pytest.raises(SystemExit):
        update.reasons([item], {"Tustin"}, "--keep")


def test_story_numbers_match_the_map():
    facts, wrong = build.story(copy.deepcopy(CITIES), _records())
    assert wrong == []
    page = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert build.bake(page, facts) == page
    assert facts["homes"] == f"{sum(c['h'] for c in CITIES):,}"


def _records():
    class Named:                                        # the site adds a suffix to the file name; story() reads it without
        def __truediv__(self, name):
            return STATE / name.replace(".csv", "-state-permit-records.csv")
    return Named()


def test_a_sentence_that_is_no_longer_true_stops():
    cities = copy.deepcopy(CITIES)
    next(c for c in cities if c["n"] == "Irvine")["h"] = 10
    assert any("one in four" in x for x in build.story(cities, _records())[1])


def test_page_and_facts_must_name_the_same_things():
    with pytest.raises(ValueError, match="disagree"):
        build.bake('<b data-fact="a">1</b>', {"b": "2"})


def test_every_city_says_when_each_source_was_collected():
    assert all(c["u"]["S"] and re.fullmatch(r"\d{4}-\d\d-\d\d", c["u"]["S"]) for c in CITIES)
    assert all(bool(c["u"]["P"]) == any(w[5] == "P" for w in c["w"]) for c in CITIES)


def test_same_day_medians_stay_marked_doubtful():
    assert next(c for c in CITIES if c["n"] == "Cypress")["w"][0][4]


@pytest.mark.parametrize("name, stage, says", [
    ("Buena Park", "issued", "called the housing application complete"), ("Buena Park", "application", "called the housing application complete"),
    ("Tustin", "issued", "Permit application to building permit."), ("Tustin", "finalized", "final date in the city portal")])
def test_download_describes_the_clock_its_source_really_uses(name, stage, says):
    row = next(r for r in build.totals_rows(city(name), "2018 to 2025") if r["section"] == "wait" and r["measure"] == stage)
    assert says in row["caution"]


STARTS = [("Irvine", "From plan check to building permit."), ("Costa Mesa", "From the linked application record to building permit."),
          ("Garden Grove", "From the day the record was created to building permit.")]


@pytest.mark.parametrize("name, says", STARTS)
def test_cities_with_another_start_date_say_so_in_the_download(name, says):
    rows = build.totals_rows(city(name), "2018 to 2025")
    for row in (r for r in rows if r["measure"] == "issued" and r["section"] in ("wait", "wait by type")):
        assert says in row["caution"] and "Permit application to" not in row["caution"], row


def test_a_start_note_never_describes_a_state_figure():
    c = city("Irvine")
    c["w"][1][5], c["b"] = "S", []
    assert "plan check" not in next(r for r in build.totals_rows(c, "2018 to 2025") if r["section"] == "wait" and r["measure"] == "issued")["caution"]
