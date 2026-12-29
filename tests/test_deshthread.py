"""Sanity tests for DeshThread BD fashion storefront."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_storefront_files_exist() -> None:
    for rel in ("index.html", "css/styles.css", "js/products.js", "js/app.js", "vercel.json", "LICENSE", "README.md"):
        assert (ROOT / rel).is_file(), f"Missing {rel}"


def test_dual_theme_and_bd_pricing_present() -> None:
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "css/styles.css").read_text(encoding="utf-8")
    assert 'id="themeToggle"' in html
    assert "৳" in html
    assert '[data-theme="light"]' in css
    assert '[data-theme="dark"]' in css
