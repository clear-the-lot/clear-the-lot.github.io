"""The site as a visitor gets it, in Chrome: the version with empty settings, and the version ready to publish."""
import csv
import functools
import http.server
import io
import re
import shutil
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parent.parent / "site"
FILLED = {"correctionsForm": "https://example.org/form", "issues": "https://example.org/issues", "goatcounter": "example"}


class Quiet(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"      # as real hosts do. With the 1.0 default, Chrome lost about 1 request in 6 page loads here

    def log_message(self, *_):
        pass


def serve(folder):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}/"


@pytest.fixture(scope="module")
def chrome():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        yield b
        b.close()


@pytest.fixture(scope="module")
def filled(tmp_path_factory):
    site = shutil.copytree(SITE, tmp_path_factory.mktemp("b") / "site")
    text = (site / "settings.js").read_text(encoding="utf-8")
    for k, v in FILLED.items():
        text, n = re.subn(rf'^(  {k}: )"[^"]*"', rf'\1"{v}"', text, flags=re.M)
        assert n == 1
    (site / "settings.js").write_text(text, encoding="utf-8")
    s, url = serve(site)
    yield url
    s.shutdown()


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    site = shutil.copytree(SITE, tmp_path_factory.mktemp("p") / "site")
    text = re.sub(r'^(  (?:correctionsForm|issues|goatcounter): )"[^"]*"', r'\1""', (site / "settings.js").read_text(encoding="utf-8"), flags=re.M)
    (site / "settings.js").write_text(text, encoding="utf-8")
    s, url = serve(site)
    yield url
    s.shutdown()


def visit(chrome, url, **how):
    """Opens the page. Requests to other sites are recorded and blocked, so tests never count as visits."""
    page = chrome.new_page(**how)
    page.errors, page.outside = [], []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and "ERR_FAILED" not in m.text else None)

    def route(r):
        if r.request.url.startswith(url.split("#")[0]):
            return r.continue_()
        page.outside.append(r.request.url)
        r.abort()
    page.route("**/*", route)
    page.goto(url)
    page.wait_for_selector("html[data-ready]", timeout=30000)
    return page


def test_empty_settings_hide_their_parts_and_nothing_loads_from_elsewhere(chrome, plain):
    page = visit(chrome, plain)
    assert not page.is_visible("#corrections") and not page.is_visible("#counts")
    assert page.errors == [] and page.outside == []
    page.close()


def test_credit_says_who_and_not_affiliated_in_both_places(chrome, plain):
    page = visit(chrome, plain)
    want = "Clear the Lot is an independent project by Ashton Peng. It is not affiliated with any city, the county or the state."
    for where in ("#about [data-credit]", "#credit"):
        assert page.inner_text(where).strip() == want
        assert page.get_attribute(f"{where} a", "href") == "https://ayawningp.github.io/"
    page.close()


def test_filled_settings_show_form_issues_and_counter(chrome, filled):
    page = visit(chrome, filled)
    assert page.get_attribute("#form", "href") == FILLED["correctionsForm"] and page.is_visible("#form")
    assert page.get_attribute("#issues", "href") == FILLED["issues"] and page.is_visible("#issues")
    assert page.is_visible("#counts") and page.outside == ["https://gc.zgo.at/count.js"] and page.errors == []
    page.close()


def test_both_downloads_save_for_every_city(chrome, plain):
    page = visit(chrome, plain)
    links = page.eval_on_selector_all("#tb a.dl", "a => a.map(x => x.href)")
    assert len(links) == 68
    assert [u for u in links if page.request.get(u).status != 200] == []
    for i in (0, 1, 67):
        with page.expect_download() as d:
            page.locator("#tb a.dl").nth(i).click()
        assert d.value.suggested_filename == links[i].rsplit("/", 1)[1]
        assert len(list(csv.DictReader(io.StringIO(Path(d.value.path()).read_text(encoding="utf-8"))))) > 5
    page.close()


@pytest.mark.parametrize("name, size", [("desktop", (1440, 900)), ("phone", (390, 844))])
def test_every_scene_and_a_city_card_work(chrome, plain, name, size):
    page = visit(chrome, plain, viewport={"width": size[0], "height": size[1]})
    for i in range(page.locator("main section").count()):
        page.evaluate("i => scrollTo(0, document.querySelectorAll('main section')[i].offsetTop + 50)", i)
        page.wait_for_timeout(120)
    page.select_option("#find", label="Irvine")
    card = page.inner_text("#city")
    assert "City portal records collected December" in card and "State report downloaded" in card
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "the page scrolls sideways"
    assert page.errors == []
    page.close()


def test_link_to_one_city_opens_it(chrome, plain):
    page = visit(chrome, plain + "#santa-ana")
    assert page.inner_text("#city h2") == "Santa Ana"
    page.close()


def test_page_still_reads_without_webgl(chrome, plain):
    page = chrome.new_page()
    page.add_init_script("const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /webgl/.test(t)?null:g.call(this,t,...a)}")
    page.goto(plain)
    page.wait_for_selector("html[data-ready]")
    assert page.locator("#tb tr").count() == 34
    page.close()


@pytest.mark.parametrize("name", ["cities.json", "pits.json"])
def test_visitor_is_told_when_the_figures_do_not_load(chrome, plain, name):
    page = chrome.new_page()
    page.route(f"**/{name}", lambda r: r.fulfill(status=503))
    page.goto(plain)
    page.wait_for_selector("#failed", timeout=10000)
    assert "did not load" in page.inner_text("#failed")
    page.close()


# ---------- what the three waits mean ----------
def test_each_wait_column_links_to_its_definition(chrome, plain):
    page = visit(chrome, plain)
    for name in ("application", "issued", "finalized"):
        assert page.get_attribute(f"thead a[href='#how-{name}']", "href")
        text = page.inner_text(f"#how-{name}")
        for part in ("Starts", "Ends", "State report", "City portal"):
            assert part in text, f"{name} does not say {part}"
    how = page.inner_text("#how")
    for part in ("median", "January 1, 2023", "under 10", "still waiting", "applicant", "assumption"):
        assert part.lower() in how.lower(), part
    page.close()


def test_state_figures_are_never_described_with_the_portal_clock(chrome, plain):
    page = visit(chrome, plain)
    page.select_option("#find", label="Buena Park")       # Issued comes from the state report
    assert "called the housing application complete" in page.inner_text("#city")
    page.select_option("#find", label="Tustin")           # Issued comes from the city portal
    assert "From permit application to building permit" in page.inner_text("#city .clock")
    page.close()


# ---------- design rules, checked on the page itself ----------
AUDIT = r"""() => {
  const lum = c => { const a = c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; };
  const rgb = s => (s.match(/[\d.]+/g) || []).map(Number), seen = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const back = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length === 3 || c[3] > .9) return c.slice(0, 3); } return [13, 17, 23]; };
  const out = { contrast: [], small: [], sizes: new Set(), sideways: document.documentElement.scrollWidth > innerWidth, nameless: [] };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || e.closest('script,style,noscript,option,#labels,.sizes') || !seen(e)) continue;
    const s = getComputedStyle(e), L = [lum(rgb(s.color)), lum(back(e))].sort((a, b) => b - a);
    if ((L[0] + .05) / (L[1] + .05) < 4.5) out.contrast.push(w.currentNode.data.trim().slice(0, 40)); if (!e.closest('h1,h2,.big,#clock')) out.sizes.add(s.fontSize); }
  for (const e of document.querySelectorAll('a,button,select,summary')) { if (!seen(e) || e.closest('#labels')) continue; const r = e.getBoundingClientRect(), inline = e.closest('p,dd,li.in') && !e.matches('.go');
    if (!inline && (r.height < 43.5 || r.width < 24)) out.small.push((e.id || e.textContent.trim().slice(0, 20) || e.className) + ' ' + r.width.toFixed(0) + 'x' + r.height.toFixed(0)); }
  out.cut = [...document.querySelectorAll('main p,footer p,footer li,footer dd,footer h2,footer h3,footer h4,#city p')].filter(e => seen(e) && (e.getBoundingClientRect().right > innerWidth + 1)).map(e => e.textContent.slice(0, 30));
  out.sizes = [...out.sizes]; return out; }"""


@pytest.mark.parametrize("size", [(1440, 900), (390, 844), (320, 640)])
def test_contrast_tap_size_type_sizes_and_width(chrome, plain, size):
    page = visit(chrome, plain, viewport={"width": size[0], "height": size[1]})
    page.select_option("#find", label="Irvine")
    found = page.evaluate(AUDIT)
    assert found["cut"] == [] and found["contrast"] == [] and found["small"] == [] and not found["sideways"]
    assert len(found["sizes"]) <= 5, found["sizes"]
    page.close()


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)])
def test_layer_marks_say_their_name_and_where_you_are(chrome, plain, size):
    page = visit(chrome, plain, viewport={"width": size[0], "height": size[1]})
    names = page.eval_on_selector_all("#nav a", "a => a.map(x => x.getAttribute('aria-label'))")
    assert names[1] == "Homes, 2 of 8" and len(names) == 8
    page.evaluate("scrollTo(0, document.querySelector('#record').offsetTop + 50)")
    page.wait_for_selector("#nav a[href='#record'][aria-current]")
    assert page.is_visible("#nav a[aria-current] span") and "3 of 8" in page.inner_text("#nav a[aria-current] span")
    for i in range(page.locator("main section").count()):       # the name never covers the words beside it
        page.evaluate("i => { const s = document.querySelectorAll('main section')[i]; scrollTo(0, s.offsetTop + (s.offsetHeight - innerHeight) * .5); }", i)
        page.wait_for_timeout(60)
        hit = page.evaluate("""() => { const q = document.querySelector('#nav a.on span'); if (getComputedStyle(q).visibility === 'hidden' || !q.offsetWidth) return []; const a = q.getBoundingClientRect();
          return [...document.querySelectorAll('.cap p,.cap h1,.cap h2,.cap li,.cap small,.cap .go')].filter(e => { const b = e.getBoundingClientRect(); return b.width && a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top; }).map(e => e.textContent.slice(0, 30)); }""")
        assert hit == [], (i, hit)
    page.close()


def test_keyboard_can_skip_the_scroll_story(chrome, plain):
    page = visit(chrome, plain)
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.textContent") == "Skip to the table"
    page.keyboard.press("Enter")
    page.wait_for_timeout(200)
    assert page.evaluate("Math.abs(document.querySelector('#table').getBoundingClientRect().top) < 200")
    page.close()


def test_the_one_missing_city_is_named(chrome, plain):
    page = visit(chrome, plain)
    options = page.inner_text("#find")
    assert "Laguna Woods" not in options and "Laguna Woods is not listed" in page.inner_text("footer")
    page.close()


def test_cities_with_another_start_date_say_so_under_the_number(chrome, plain):
    page = visit(chrome, plain)
    for name, says in (("Irvine", "From plan check"), ("Costa Mesa", "From the linked application record"), ("Garden Grove", "From the day the record was created")):
        page.select_option("#find", label=name)
        text = page.inner_text("#city .clock")
        assert says in text and "From permit application" not in text
    page.close()
