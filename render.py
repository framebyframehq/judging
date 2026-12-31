"""Render index.html directly to a 1-page A4 cv.pdf and verify links & overflow."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "index.html"
PDF_PATH = BASE_DIR / "cv.pdf"
VERIFY_DIR = Path(tempfile.gettempdir()) / "wcs_cv_verify"

PDFTOPPM_CANDIDATES = [
    r"C:\Program Files\MiKTeX\miktex\bin\x64\pdftoppm.exe",
    "pdftoppm",
]

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

REQUIRED_URIS = [
    "mailto:mpzaborski@gmail.com",
    "https://worldsdc.com/registry/?wsdc=17659",
    "https://www.instagram.com/zaborski.mateusz/",
]


def find_existing(candidates: list[str]) -> str | None:
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def verify_pdf_uris(pdf_path: Path) -> list[str]:
    data = pdf_path.read_bytes().decode("latin-1", errors="ignore")
    return [u for u in REQUIRED_URIS if u not in data]


def main() -> None:
    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Missing {HTML_PATH}")

    browser_path = find_existing(BROWSER_CANDIDATES)
    pdftoppm = find_existing(PDFTOPPM_CANDIDATES) or "pdftoppm"
    print(f"Using browser: {browser_path or 'Playwright bundled Chromium'}")

    with sync_playwright() as p:
        launch_kwargs = {"headless": True}
        if browser_path:
            launch_kwargs["executable_path"] = browser_path

        browser = p.chromium.launch(**launch_kwargs)
        try:
            context = browser.new_context(
                viewport={"width": 794, "height": 1123}, device_scale_factor=2
            )
            page = context.new_page()
            page.emulate_media(media="print", reduced_motion="reduce")
            page.goto(HTML_PATH.resolve().as_uri(), wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")

            stat_texts = page.evaluate(
                "() => [...document.querySelectorAll('.stat-value')].map(el => el.textContent.trim())"
            )
            hidden_els = page.evaluate(
                """() => [...document.querySelectorAll('[data-reveal], [data-reveal-child], [data-hero-stagger]')]
                    .filter(el => getComputedStyle(el).opacity !== '1')
                    .map(el => el.className || el.tagName)"""
            )
            if stat_texts != ["24", "12", "11 yrs"]:
                raise RuntimeError(f"Unexpected PDF stat values: {stat_texts}")
            if hidden_els:
                raise RuntimeError(f"Hidden elements detected in print mode: {hidden_els}")

            loaded_fonts = page.evaluate(
                """() => [...document.fonts]
                    .filter(f => f.status === 'loaded')
                    .map(f => `${f.family}:${f.weight}`)"""
            )
            overflow = page.evaluate(
                """() => {
                    const el = document.querySelector('.page');
                    const body = document.querySelector('.body');
                    return {
                        pageScrollH: el.scrollHeight,
                        pageClientH: el.clientHeight,
                        bodyScrollH: body.scrollHeight,
                        bodyClientH: body.clientHeight,
                        pageScrollW: el.scrollWidth,
                        pageClientW: el.clientWidth,
                    };
                }"""
            )
            page.pdf(
                path=str(PDF_PATH),
                format="A4",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
                prefer_css_page_size=True,
            )
            context.close()
        finally:
            browser.close()

    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    for old in VERIFY_DIR.glob("cv_page*.png"):
        old.unlink()

    subprocess.run(
        [pdftoppm, "-png", "-r", "180", str(PDF_PATH), str(VERIFY_DIR / "cv_page")],
        check=True,
    )
    pages = sorted(VERIFY_DIR.glob("cv_page-*.png"))
    missing_uris = verify_pdf_uris(PDF_PATH)

    print(f"PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")
    print(f"Rendered pages: {len(pages)} -> {[p.name for p in pages]}")
    print(f"Overflow check: {overflow}")
    print(f"Loaded fonts: {sorted(set(loaded_fonts))}")
    print(f"Missing URIs: {missing_uris}")

    if len(pages) != 1:
        raise RuntimeError(f"Expected 1 page, got {len(pages)}")
    if missing_uris:
        raise RuntimeError(f"Missing clickable URIs: {missing_uris}")
    if (
        overflow["pageScrollH"] > overflow["pageClientH"]
        or overflow["bodyScrollH"] > overflow["bodyClientH"]
    ):
        raise RuntimeError(f"Overflow detected: {overflow}")


if __name__ == "__main__":
    main()
