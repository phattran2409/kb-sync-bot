"""Part 1: HTML to clean Markdown."""
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from bs4 import BeautifulSoup
from markdownify import markdownify


@dataclass(frozen=True)
class Document:
    slug: str
    url: str
    text: str
    digest: str  # sha256 of text


def make_slug(html_url: str) -> str:
    """.../articles/123-How-to-X -> 123-how-to-x (safe as a file name)."""
    last = unquote(html_url.rstrip("/").split("/")[-1]).lower()
    return re.sub(r"[^a-z0-9]+", "-", last).strip("-")[:120]


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav"]):
        tag.decompose()
    # Keep embedded videos as links instead of losing them.
    for frame in soup("iframe"):
        src = frame.get("src")
        if src:
            link = soup.new_tag("a", href=src)
            link.string = "Embedded video"
            frame.replace_with(link)
        else:
            frame.decompose()
    return str(soup)


def to_document(article: dict) -> Document:
    url = article["html_url"]
    body = markdownify(
        clean_html(article.get("body") or ""),  # body can be null
        heading_style="ATX",
        bullets="-",
    )
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    text = f"Article URL: {url}\n\n# {article['title']}\n\n{body}\n"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Document(make_slug(url), url, text, digest)


def save(documents: list[Document], data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    for doc in documents:
        (data_dir / f"{doc.slug}.md").write_text(doc.text, encoding="utf-8")
