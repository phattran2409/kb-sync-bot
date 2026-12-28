# kb-sync-bot

A support bot that answers from help-center articles, refreshed daily.

## Setup
    pip install -r requirements.txt
    cp .env.sample .env   # set API_KEY

## Run locally
    python main.py
    python scripts/ask.py "How do I add a YouTube video?"

## Docker
    docker build -t kb-sync-bot .
    docker run -e API_KEY=... kb-sync-bot main.py

## Which articles
All ~400 published articles are fetched; 30 are uploaded (`MAX_ARTICLES`, 0 = all):
the newest ones plus the pinned YouTube guide (`PINNED_ARTICLE_IDS`). Articles
already on the store stay in sync, so the total can slowly grow past 30.

## Chunking strategy
400 words per chunk, 50 words overlap (the API counts whitespace-separated words,
maximum 512). A how-to section with its steps usually fits in one chunk, and the
overlap keeps a step list readable when it is cut. Chunk counts in the log are
estimates, because the API does not return them. Only the first chunk holds the
`Article URL:` line, so the URL is also stored as metadata and `ask.py` adds it
from the citations when the model leaves it out.

## Delta detection
Each document stores its slug and the SHA-256 of its Markdown as metadata, so the
store itself is the only state. New slug: added. Different hash: the old copy is
deleted, then the new one uploaded. Same hash: skipped. Failed or duplicate copies
are replaced on the next run. Articles removed or renamed on the site are kept on
the store and logged as a warning.

## Daily job logs
GitHub Actions, daily at 02:17 UTC (`.github/workflows/daily-sync.yml`, needs the
repository secret `API_KEY`).

- All runs: https://github.com/phattran2409/kb-sync-bot/actions/workflows/daily-sync.yml
- Sample run: https://github.com/phattran2409/kb-sync-bot/actions/runs/52372341262

## Sample answer
 
![sample answer](/docs/Screenshot%202026-12-29%20020417.png)