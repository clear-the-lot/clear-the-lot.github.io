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
