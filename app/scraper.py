"""Part 1: read articles from the Zendesk Help Center API."""
import requests


def fetch_articles(url: str) -> list[dict]:
    """Return all published articles, following Zendesk pagination."""
    articles: list[dict] = []
    with requests.Session() as session:
        while url:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            page = response.json()
            articles += [a for a in page["articles"] if not a.get("draft")]
            url = page.get("next_page")  # null on the last page
    return articles
