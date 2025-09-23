"""HTML cleaning helpers for DOM extraction."""

from __future__ import annotations

from typing import Generator, Iterable, List, Optional

from bs4 import BeautifulSoup, NavigableString, Tag


def clean_html(html: str) -> BeautifulSoup:
    soup = BeautifulSoup(html, "lxml")
    for bad in soup(["script", "style", "noscript", "template"]):
        bad.decompose()
    return soup


def text_len(node: Optional[Tag]) -> int:
    if not node:
        return 0
    return len(node.get_text(" ", strip=True) or "")


def candidate_nodes(soup: BeautifulSoup) -> Iterable[Tag]:
    for selector in ("article", "main", "section", "div"):
        for node in soup.select(selector):
            yield node


def extract_title(soup: BeautifulSoup) -> Optional[str]:
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    heading = soup.find("h1")
    return heading.get_text(strip=True) if heading else None


def collect_links(node: Tag) -> List[str]:
    urls: List[str] = []
    for anchor in node.select("a[href]"):
        href = anchor.get("href")
        if href:
            urls.append(href.strip())
    return sorted({url for url in urls if url})


def iter_text_nodes(node: Tag) -> Generator[str, None, None]:
    for child in node.children:
        if isinstance(child, NavigableString):
            text = child.strip()
            if text:
                yield text
        elif isinstance(child, Tag):
            yield from iter_text_nodes(child)
