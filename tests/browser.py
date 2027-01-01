"""Shops in a real browser the way a customer would. Needs Playwright and Chrome: python tests/browser.py"""
import functools, http.server, re, shutil, threading
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted(str(p.relative_to(ROOT)) for p in [*ROOT.glob("*.html"), *ROOT.glob("p/*.html")])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
HOME = f"http://127.0.0.1:{srv.server_port}/"


def every_page_fits(new):
    for width in (360, 768, 1440):
        g = new(width, 800)
        for page in PAGES:
            g.goto(HOME + page)
            assert g.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), f"{page} scrolls sideways at {width}px"


def the_bag_closes_every_way(new):
    """The first version of this store had a close button that did nothing."""
    for width in (390, 1280):
        g = new(width, 800); g.goto(HOME + "shop.html")
        for name, opener in (("bag", ".bag-btn"), ("search", "[data-open=search]"), *((("menu", "[data-open=menu]"),) if width < 821 else ())):
            sheet = g.locator(f"#{name}")
            for way in ("button", "escape", "backdrop"):
                g.locator(opener).first.click(); expect(sheet).to_be_visible(); g.wait_for_timeout(330)
                if way == "button": sheet.locator("[data-close]").first.click()
                elif way == "escape": g.keyboard.press("Escape")
                elif name == "bag" and width < 480: sheet.locator("[data-close]").first.click()   # the bag fills a phone screen, so there is no backdrop
                else: g.mouse.click(4 if name == "bag" else width - 4, 790)
                expect(sheet).to_be_hidden()
        g.goto(HOME + "p/midnight-panjabi.html")
        g.click("text=Size guide"); expect(g.locator("#guide")).to_be_visible(); g.click("#guide [data-close]"); expect(g.locator("#guide")).to_be_hidden()
        g.click("[data-zoom] >> nth=1"); expect(g.locator("#zoom")).to_be_visible(); g.click("#zoom [data-close]"); expect(g.locator("#zoom")).to_be_hidden()


def themes_are_black_and_white(new):
    g = new(1280, 800); g.goto(HOME)
    paper = lambda: g.evaluate("getComputedStyle(document.body).backgroundColor")
    assert paper() == "rgb(255, 255, 255)"
    g.click("[data-theme-toggle]"); assert paper() == "rgb(0, 0, 0)"
    g.goto(HOME + "shop.html"); assert paper() == "rgb(0, 0, 0)", "the theme is remembered on the next page"


def products_turn(new):
    g = new(1280, 900); g.goto(HOME + "p/ivory-jamdani-panjabi.html")
    spin = g.locator(".stage .spin"); spin.focus()
    g.keyboard.press("End"); assert spin.get_attribute("aria-valuetext") == "back"
    expect(spin).to_have_class(re.compile("turned"))
    g.keyboard.press("Home"); box = spin.bounding_box(); x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    g.mouse.move(x, y); g.mouse.down(); g.mouse.move(x + box["width"] * .3, y, steps=8); g.mouse.up()
    assert 60 <= int(spin.get_attribute("aria-valuenow")) <= 120


def filters_live_in_the_address(new):
    g = new(1280, 900); g.goto(HOME + "shop.html?category=shoes")
    assert g.locator(".shop-grid .card:visible").count() == 1
    g.goto(HOME + "shop.html"); g.select_option("[name=sort]", "low"); prices = g.locator(".shop-grid .price strong").all_inner_texts(); n = [int(re.sub(r"\D", "", p)) for p in prices]
    assert n == sorted(n) and len(n) == 12
    g.fill("[data-filters] [name=q]", "zzz"); expect(g.locator("[data-empty]")).to_be_visible(); g.click("[data-clear]"); assert g.locator(".shop-grid .card:visible").count() == 12
    g.goto(HOME + "#/product/dt-3"); g.wait_for_url("**/p/*hoodie.html")      # links from version 1 still work


def a_customer_buys_something(new):
    g = new(390, 844); g.goto(HOME + "p/midnight-panjabi.html")
    g.click("form[data-buy] .btn"); expect(g.locator("[data-size-error]")).to_be_visible()
    g.click(".sizes span:text-is('L')"); g.click("form[data-buy] .btn"); expect(g.locator("#bag")).to_be_visible()
    g.click("#bag [aria-label='One more']"); expect(g.locator("#bag .sum.total")).to_contain_text("3,780")
    g.click("#bag >> text=Check out"); g.click("text=Place order"); expect(g.locator("[data-for=name]")).not_to_be_empty()
    g.fill("#name", "Tania Rahman"); g.fill("#phone", "০১৭১২৩৪৫৬৭৮"); g.select_option("#district", "Sylhet"); g.fill("#address", "House 4, Zindabazar")
    g.click("text=Place order"); g.wait_for_url("**/orders.html?new=*")
    expect(g.locator(".order").first).to_contain_text("Thank you, Tania Rahman"); expect(g.locator(".order .total").first).to_contain_text("3,780")
    expect(g.locator("[data-bag-count]")).to_have_text("0")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("google-chrome"), args=["--no-sandbox"])
    problems = []

    def new(width, height):
        g = browser.new_context(viewport={"width": width, "height": height}, color_scheme="light").new_page()
        g.on("pageerror", lambda e: problems.append(str(e)))
        g.on("response", lambda r: r.status >= 400 and problems.append(f"{r.status} {r.url}"))
        return g

    for check in (every_page_fits, the_bag_closes_every_way, themes_are_black_and_white, products_turn, filters_live_in_the_address, a_customer_buys_something):
        check(new); print("ok  ", check.__name__.replace("_", " "))
    assert not problems, problems
    browser.close()
