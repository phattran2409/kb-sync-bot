"""Part 2: Gemini File Search store.

Docs: https://ai.google.dev/gemini-api/docs/file-search
"""
import io
import math
import time
from functools import lru_cache

from google import genai
from google.genai import types

# The API counts whitespace-separated words as tokens and allows at most 512.
CHUNK_TOKENS = 400
CHUNK_OVERLAP = 50

POLL_SECONDS = 2
UPLOAD_TIMEOUT_SECONDS = 300


@lru_cache
def get_client(api_key: str, attempts: int = 5) -> genai.Client:
    retry = types.HttpRetryOptions(attempts=attempts, http_status_codes=[429, 500, 502, 503, 504])
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(retry_options=retry))


def find_store(settings) -> str | None:
    """Resource name of the store with our display name, or None."""
    for store in get_client(settings.api_key).file_search_stores.list():
        if store.display_name == settings.store_name:
            return store.name
    return None


def get_store(settings) -> str:
    """Find the store by display name, create it if missing."""
    name = find_store(settings)
    if name is None:
        name = get_client(settings.api_key).file_search_stores.create(
            config={"display_name": settings.store_name}
        ).name
        print(f"created store {name}")
    return name


def _stored_documents(settings, store: str):
    """Yield (slug, digest, resource name, state) for documents we uploaded."""
    for doc in get_client(settings.api_key).file_search_stores.documents.list(parent=store):
        meta = {m.key: m.string_value for m in doc.custom_metadata or []}
        if meta.get("slug"):
            yield meta["slug"], meta.get("digest") or "", doc.name, doc.state


def list_remote(settings, store: str) -> dict[str, str]:
    """Return {slug: digest} from the metadata of stored documents.

    A failed document, or several copies of one slug (an interrupted run), gets
    an empty digest: compare() then sees a change and apply() replaces it.
    """
    remote: dict[str, str] = {}
    for slug, digest, _, state in _stored_documents(settings, store):
        broken = slug in remote or state == types.DocumentState.STATE_FAILED
        remote[slug] = "" if broken else digest
    return remote


def estimate_chunks(text: str) -> int:
    """The API does not return a chunk count, so derive it from the word count."""
    words = len(text.split())
    if words <= CHUNK_TOKENS:
        return 1
    return 1 + math.ceil((words - CHUNK_TOKENS) / (CHUNK_TOKENS - CHUNK_OVERLAP))


def _upload(client: genai.Client, store: str, doc) -> None:
    operation = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store,
        file=io.BytesIO(doc.text.encode("utf-8")),
        config={
            "display_name": f"{doc.slug}.md",
            "mime_type": "text/markdown",
            "custom_metadata": [
                {"key": "slug", "string_value": doc.slug},
                {"key": "digest", "string_value": doc.digest},
                {"key": "url", "string_value": doc.url},
            ],
            "chunking_config": {
                "white_space_config": {
                    "max_tokens_per_chunk": CHUNK_TOKENS,
                    "max_overlap_tokens": CHUNK_OVERLAP,
                }
            },
        },
    )
    deadline = time.monotonic() + UPLOAD_TIMEOUT_SECONDS
    while not operation.done:
        if time.monotonic() > deadline:
            raise TimeoutError(f"indexing {doc.slug} took over {UPLOAD_TIMEOUT_SECONDS}s")
        time.sleep(POLL_SECONDS)
        operation = client.operations.get(operation)
    if operation.error:
        raise RuntimeError(f"indexing {doc.slug} failed: {operation.error}")


def apply(settings, store: str, plan) -> None:
    """Upload plan.added; for plan.updated delete the old copy first."""
    client = get_client(settings.api_key)

    if plan.updated:
        changed = {doc.slug for doc in plan.updated}
        old = [name for slug, _, name, _ in _stored_documents(settings, store) if slug in changed]
        for name in old:
            client.file_search_stores.documents.delete(name=name, config={"force": True})

    todo = [("added", d) for d in plan.added] + [("updated", d) for d in plan.updated]
    chunks = 0
    for number, (kind, doc) in enumerate(todo, start=1):
        _upload(client, store, doc)
        count = estimate_chunks(doc.text)
        chunks += count
        print(f"[{number}/{len(todo)}] {kind} {doc.slug} (~{count} chunks)", flush=True)
    print(f"uploaded files={len(todo)} chunks~{chunks} (estimated)")
