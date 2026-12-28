"""Part 2: sanity check. Usage: python scripts/ask.py "your question" [--raw]

--raw also prints the JSON response of the API, without the long signatures.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import config, uploader  # noqa: E402

MAX_CITATIONS = 3
FALLBACK_MODEL = "gemini-3.5-flash-lite"  # used when the main model is overloaded
MODEL_TIMEOUT_SECONDS = 40
TEMPORARY_STATUS = {429, 500, 502, 503, 504}


def read_answer(interaction) -> tuple[str, list[str]]:
    """Return the answer text and the URLs of the articles it is grounded on."""
    texts: list[str] = []
    urls: list[str] = []
    for step in interaction.steps or []:
        if step.type != "model_output":
            continue
        for block in step.content or []:
            if block.type != "text":
                continue
            texts.append(block.text)
            for note in block.annotations or []:
                if note.type == "file_citation":
                    url = (note.custom_metadata or {}).get("url")
                    if url and url not in urls:
                        urls.append(url)
    return "".join(texts).strip(), urls


def with_citations(answer: str, urls: list[str]) -> str:
    """Only the first chunk of an article contains its "Article URL:" line, so
    the model may not see it. Then add the lines from the citation metadata.
    """
    if "Article URL:" in answer or not urls:
        return answer
    return answer + "\n\n" + "\n".join(f"Article URL: {u}" for u in urls[:MAX_CITATIONS])


def create_interaction(client, model: str, **request):
    """Ask `model`; if it is overloaded or too slow, ask the fallback model."""
    models = list(dict.fromkeys([model, FALLBACK_MODEL]))
    for name in models:
        try:
            return client.interactions.create(model=name, timeout=MODEL_TIMEOUT_SECONDS, **request)
        except Exception as error:
            status = getattr(error, "status_code", None)  # None for a timeout
            if name == models[-1] or (status and status not in TEMPORARY_STATUS):
                raise
            print(f"{name} is unavailable ({status or 'timeout'}), trying another model", file=sys.stderr)


def main(question: str, raw: bool = False) -> None:
    system_prompt = (ROOT / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
    settings = config.load()
    store = uploader.find_store(settings)
    if store is None:
        raise SystemExit(f"Store {settings.store_name!r} not found. Run python main.py first.")
    interaction = create_interaction(
        uploader.get_client(settings.api_key, attempts=1),
        settings.model,
        system_instruction=system_prompt,
        input=question,
        tools=[{"type": "file_search", "file_search_store_names": [store]}],
    )
    if raw:
        response = json.loads(interaction.model_dump_json(exclude_none=True))
        for step in response.get("steps", []):
            step.pop("signature", None)
        print(json.dumps(response, indent=2, ensure_ascii=False))
        print("\n===== ANSWER =====")
    print(with_citations(*read_answer(interaction)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    args = [a for a in sys.argv[1:] if a != "--raw"]
    main(args[0] if args else "How do I add a YouTube video?", raw="--raw" in sys.argv)
