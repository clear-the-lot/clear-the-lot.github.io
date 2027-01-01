"""What counts as a change a person must explain before it is published."""
import copy

import pytest

from pipeline.changes import big_changes, report

CITY = {"n": "Testville", "h": 1000, "w": [[6.0, 4.0, 9.0, 120, 0, "S"], [5.0, 3.0, 8.0, 200, 0, "P"], [12.0, 9.0, 15.0, 90, 0, "P"]]}


def changed(**waits):
    new = copy.deepcopy(CITY)
    new["h"] = waits.pop("h", new["h"])
    for i, w in waits.items():
        new["w"][int(i[1])] = w
    return new


def test_nothing_changed_needs_no_reason():
    assert big_changes(CITY, CITY) == []


@pytest.mark.parametrize("new", [
    changed(w1=[5.6, 3.2, 8.4, 240, 0, "P"]),      # an ordinary quarter: more permits, slightly longer
    changed(w2=[14.5, 9.0, 18.0, 99, 0, "P"]),     # 2.5 months, but only 21% of a 12-month wait
    changed(h=1090)])
def test_ordinary_change_passes(new):
    assert big_changes(CITY, new) == []


@pytest.mark.parametrize("new, says", [
    (changed(w1=[9.0, 3.0, 12.0, 210, 0, "P"]), "5.0 to 9.0 months"),
    (changed(w1=[5.0, 3.0, 8.0, 150, 0, "P"]), "records fell from 200 to 150"),
    (changed(w1=[None, None, None, 4, 0, "P"]), "now has no figure"),
    (changed(w1=[5.0, 3.0, 8.0, 200, 0, "S"]), "from city portal to state report"),
    (changed(h=1200), "Homes permitted: 1,000 to 1,200"),
    (changed(h=800), "Homes permitted: 1,000 to 800")])
def test_suspicious_change_stops(new, says):
    assert says in " ".join(big_changes(CITY, new))


def test_report_shows_before_and_after_and_every_reason():
    new = changed(w1=[9.0, 3.0, 12.0, 210, 0, "P"])
    text = report([CITY], [new], {"Testville": "type list corrected"}, {"Othertown": "portal timed out"}, ["Testville"])
    for part in ("5.0 (200, city portal)", "9.0 (210, city portal)", "type list corrected", "portal timed out", "**check**", "Notes to read again"):
        assert part in text


def test_report_counts_unchanged_cities():
    assert "1 of 1 areas have the same" in report([CITY], [CITY], {}, {}, [])
