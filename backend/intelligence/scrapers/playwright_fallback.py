"""Playwright renderer invoked ONLY when JavaScript rendering is required."""
from bs4 import BeautifulSoup


def needs_js_rendering(pages: list[dict]) -> bool:
    """Detect whether crawled HTML is an unhydrated JS SPA shell or blocked static render."""
    if not pages:
        return True
    home_html = pages[0].get("html", "") or ""
    if not home_html.strip():
        return True

    soup = BeautifulSoup(home_html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    visible_text = " ".join(soup.get_text(" ", strip=True).split())

    lower_html = home_html.lower()
    spa_markers = ('id="root"', 'id="__next"', 'id="app"', "<app-root", "enable javascript")
    if len(visible_text) < 280 and any(m in lower_html for m in spa_markers):
        return True
    if pages[0].get("status", 200) in (403, 429) and len(visible_text) < 200:
        return True
    return False


def render_with_playwright(urls: list[str]) -> list[dict]:
    """Render target URLs with headless Chromium only when static Scrapy crawl needs JS hydration."""
    rendered_pages = []
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return rendered_pages

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()
            for url in urls[:4]:
                try:
                    page.goto(url, wait_until="networkidle", timeout=15000)
                    page.wait_for_timeout(800)
                    rendered_pages.append({
                        "url": page.url,
                        "status": 200,
                        "html": page.content()[:350000],
                    })
                except Exception:
                    continue
            browser.close()
    except Exception:
        pass

    return rendered_pages
