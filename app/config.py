"""Settings from environment variables. No keys in code."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# "How to Use YouTube with OptiSigns": needed for the sample question, but too
# old to be among the newest articles.
DEFAULT_PINNED = "360051014713"


@dataclass(frozen=True)
class Settings:
    api_key: str
    store_name: str
    articles_url: str
    data_dir: Path
    max_articles: int  # 0 = no limit
    pinned_ids: tuple[str, ...]
    model: str


def load() -> Settings:
    load_dotenv()
    api_key = os.getenv("API_KEY", "").strip()
    if not api_key:
        raise SystemExit("API_KEY is not set. Copy .env.sample to .env and fill it in.")
    return Settings(
        api_key=api_key,
        store_name=os.getenv("STORE_NAME") or "kb-sync-store",
        articles_url=os.getenv("ARTICLES_URL")
        or "https://support.optisigns.com/api/v2/help_center/en-us/articles.json?per_page=100",
        data_dir=Path(os.getenv("DATA_DIR") or "data"),
        max_articles=int(os.getenv("MAX_ARTICLES") or 30),
        pinned_ids=tuple((os.getenv("PINNED_ARTICLE_IDS") or DEFAULT_PINNED).split(",")),
        model=os.getenv("MODEL") or "gemini-3.8-flash",
    )
