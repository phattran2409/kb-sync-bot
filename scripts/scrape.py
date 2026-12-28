"""Run part 1 only (no API key needed): python scripts/scrape.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import converter, scraper  # noqa: E402

URL = "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100"

articles = scraper.fetch_articles(URL)
documents = [converter.to_document(a) for a in articles]
converter.save(documents, ROOT / "data")
print(f"fetched={len(articles)} saved={len(documents)} -> {ROOT / 'data'}")
