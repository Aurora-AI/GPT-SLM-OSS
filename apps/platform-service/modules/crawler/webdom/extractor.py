"""Extract structured Markdown from web pages using DOM heuristics."""

from __future__ import annotations

import uuid
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup, NavigableString, Tag

from ..contracts import ExtractedDocument
from ..util.io import fetch_url
from ..util.md import h, join_blocks, para
from ..util.obs import inc, timed
from .cleaners import candidate_nodes, clean_html, collect_links, extract_title, text_len


@timed("webdom.fetch")
def _fetch(url: str) -> bytes:
    return fetch_url(url)


def _apply_readability(soup: BeautifulSoup) -> Optional[Tag]:
    try:
        from readability import Document  # type: ignore

        document = Document(str(soup))
        html = document.summary(html_partial=True)
        parsed = clean_html(html)
        body = parsed.body or parsed
        # Heuristic: fallback if readability result is too short
        if text_len(body) < max(80, text_len(soup.body or soup) * 0.1):
            return None
        return body
    except Exception:
        return None


def _pick_main(soup: BeautifulSoup) -> Tag:
    body = _apply_readability(soup)
    if body:
        return body

    best: Optional[Tag] = None
    best_score = 0
    for node in candidate_nodes(soup):
        score = text_len(node)
        if score > best_score:
            best_score = score
            best = node
    return best or soup.body or soup


def _markdown_list(node: Tag) -> str:
    items: List[str] = []
    for li in node.find_all("li", recursive=False):
        text = li.get_text(" ", strip=True)
        if text:
            items.append(f"- {text}")
    return "\n".join(items)


def _to_markdown(node: Tag) -> str:
    blocks: List[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            text = child.strip()
            if text:
                blocks.append(para(text))
            continue

        if not isinstance(child, Tag):
            continue

        name = child.name or ""
        if name in {"h1", "h2", "h3"}:
            blocks.append(h(int(name[1]), child.get_text(" ", strip=True)))
        elif name in {"p", "li"}:
            blocks.append(para(child.get_text(" ", strip=True)))
        elif name in {"ul", "ol"}:
            listed = _markdown_list(child)
            if listed:
                blocks.append(listed)
        elif name in {"article", "section", "div"}:
            nested = _to_markdown(child)
            if nested.strip():
                blocks.append(nested)
    return join_blocks(blocks)


def _dedupe_keep_order(values: Iterable[str]) -> List[str]:
    seen = set()
    ordered: List[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


@timed("webdom.extract")
def extract_url_to_markdown(
    url: str,
    *,
    html: Optional[bytes | str] = None,
) -> ExtractedDocument:
    trace_id = str(uuid.uuid4())
    if html is None:
        raw = _fetch(url)
    else:
        raw = html.encode("utf-8") if isinstance(html, str) else html
    soup = clean_html(raw.decode("utf-8", errors="ignore"))
    main = _pick_main(soup)
    title = extract_title(soup)
    text_md = _to_markdown(main)
    links = _dedupe_keep_order(collect_links(main))
    headings = _dedupe_keep_order(
        heading.get_text(" ", strip=True) for heading in main.select("h1,h2,h3")
    )

    inc("webdom.pages")
    document = ExtractedDocument(
        schema_version="v1",
        trace_id=trace_id,
        url=url,
        title=title,
        byline=None,
        language=None,
        text_md=text_md,
        headings=headings,
        links=links,
        assets=[],
        metadata={"length_chars": len(text_md)},
    )
    document.links = sorted(document.links)
    document.headings = [h.strip() for h in document.headings if h.strip()]
    return document
