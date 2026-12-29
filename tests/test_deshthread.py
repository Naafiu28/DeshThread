"""Sanity tests for DeshThread luxury multipage BD fashion storefront."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_storefront_files_exist() -> None:
    for rel in ("index.html", "css/styles.css", "js/products.js", "js/app.js", "vercel.json", "LICENSE", "README.md"):
        assert (ROOT / rel).is_file(), f"Missing {rel}"


def test_close_button_hidden_override_and_themes_present() -> None:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "css/styles.css").read_text(encoding="utf-8")
    assert "[hidden]" in css and "display: none !important" in css
    assert 'id="closeCartBtn"' in html
    assert 'id="themeToggle"' in html
    assert '[data-theme="light"]' in css
    assert '[data-theme="dark"]' in css


def test_multipage_routes_and_product_rotation_present() -> None:
    app_js = (ROOT / "js/app.js").read_text(encoding="utf-8")
    for token in ("#/shop", "#/lookbook", "#/about", "/product/", "rotateY", "autoSpinBtn", "Escape"):
        assert token in app_js, f"Missing {token} in js/app.js"
