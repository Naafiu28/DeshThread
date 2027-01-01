"""Makes the icons and the pictures shown when a link is shared. Needs Playwright and Chrome: python scripts/images.py"""
import functools, http.server, json, shutil, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "src/products.json").read_text())
tiles = {"alta": ("#c4161c", "#fff"), "leaf": ("#0c6b47", "#fff"), "marigold": ("#f2b21c", "#000"), "indigo": ("#1f2f5c", "#fff")}
tile_of = {c["id"]: c["tile"] for c in data["categories"]}
FONTS = """<style>@font-face{font-family:L;src:url(/assets/fonts/anek-latin.woff2);font-weight:400 800;font-stretch:75% 125%}@font-face{font-family:B;src:url(/assets/fonts/anek-bangla.woff2);font-weight:400 800;unicode-range:U+0980-09FF,U+200C-200D}
*{margin:0;box-sizing:border-box}body{font-family:L,B;width:1200px;height:630px;overflow:hidden;position:relative}</style>"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("google-chrome"), args=["--no-sandbox"])
    g = b.new_page(viewport={"width": 1200, "height": 630})

    def shot(html, out, size=(1200, 630), **kw):
        g.set_viewport_size({"width": size[0], "height": size[1]})
        (ROOT / "_shot.html").write_text("<!doctype html><meta charset=utf-8>" + FONTS + html)
        g.goto(f"http://127.0.0.1:{srv.server_port}/_shot.html?{out}"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(120)   # a new address each time, or Chrome shows the last page again
        assert g.evaluate("[...document.images].every((i) => i.complete && i.naturalWidth)"), out
        g.screenshot(path=str(ROOT / out), **kw)

    for q in data["products"]:
        t, on = tiles[tile_of[q["category"]]]
        shot(f"""<body style="background:{t};color:{on}"><img src="/assets/products/{q['id']}/front.webp" style="position:absolute;right:30px;top:-60px;height:760px;filter:drop-shadow(0 20px 20px #0005)">
          <div style="position:absolute;left:64px;top:60px;font-weight:800;font-stretch:125%;font-size:34px;letter-spacing:-.04em">DeshThread</div>
          <div style="position:absolute;left:64px;bottom:58px;width:600px"><div style="font-size:44px;font-weight:650">{q['bn']}</div><div style="font-size:76px;font-weight:800;font-stretch:112%;letter-spacing:-.03em;line-height:1;margin:10px 0 18px">{q['name']}</div>
          <div style="font-size:52px;font-weight:800">৳{q['price']:,} <s style="font-weight:450;font-size:36px;opacity:.8">৳{q['was']:,}</s></div></div>""", f"assets/products/{q['id']}/share.jpg", type="jpeg", quality=84)
    shot("""<body style="background:#fff;color:#000"><div style="position:absolute;inset:-60px 0 0 430px;font-size:560px;font-weight:800;color:#c4161c;line-height:1.1;text-align:center">দেশ</div>
      <img src="/assets/products/dt-2/front.webp" style="position:absolute;right:150px;top:-50px;height:740px;filter:drop-shadow(0 20px 20px #0005)">
      <div style="position:absolute;left:64px;bottom:60px;width:430px"><div style="font-weight:800;font-stretch:125%;font-size:60px;letter-spacing:-.045em">DeshThread</div><div style="font-size:36px;line-height:1.2;margin-top:8px">Bangladeshi cloth, cut for now.</div></div>""", "assets/images/share.jpg", type="jpeg", quality=86)
    for n in (180, 192, 512):
        shot(f'<body style="width:{n}px;height:{n}px"><img src="/assets/images/favicon.svg" style="width:{n}px;height:{n}px;display:block">', f"assets/images/icon-{n}.png", (n, n))
    b.close()
(ROOT / "_shot.html").unlink()
