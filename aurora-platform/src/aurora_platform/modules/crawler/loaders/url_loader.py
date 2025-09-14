from __future__ import annotations

from typing import Any, Dict, List, Optional


class MissingDependencyError(RuntimeError):
    pass


def _ensure_playwright():
    try:
        from playwright.sync_api import sync_playwright  # type: ignore

        return sync_playwright
    except Exception as e:
        raise MissingDependencyError(
            "Playwright não está instalado. Instale com: `pip install playwright` "
            "e execute `playwright install chromium`."
        ) from e


def fetch_html(
    url: str,
    wait_until: str = "networkidle",
    scroll: bool = True,
    scroll_steps: int = 8,
    extra_headers: Optional[Dict[str, str]] = None,
    cookies: Optional[List[Dict[str, Any]]] = None,
    timeout_ms: int = 30000,
) -> str:
    """
    Retorna o HTML pós-renderização (lazy-loading suportado).
    Requer Playwright instalado no ambiente.
    """
    sync_playwright = _ensure_playwright()
    with sync_playwright()() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        if cookies:
            context.add_cookies(cookies)
        if extra_headers:
            context.set_extra_http_headers(extra_headers)
        page = context.new_page()
        page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        if scroll:
            for _ in range(scroll_steps):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_load_state("networkidle", timeout=timeout_ms)
        html = page.content()
        context.close()
        browser.close()
        return html
