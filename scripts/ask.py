"""Part 2: sanity check. Usage: python scripts/ask.py "your question" """
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import config, uploader  # noqa: E402

MAX_CITATIONS = 3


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


def main(question: str) -> None:
    system_prompt = (ROOT / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
    settings = config.load()
    store = uploader.find_store(settings)
    if store is None:
        raise SystemExit(f"Store {settings.store_name!r} not found. Run python main.py first.")
    interaction = uploader.get_client(settings.api_key).interactions.create(
        model=settings.model,
        system_instruction=system_prompt,
        input=question,
        tools=[{"type": "file_search", "file_search_store_names": [store]}],
    )
    print(with_citations(*read_answer(interaction)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
    main(sys.argv[1] if len(sys.argv) > 1 else "How do I add a YouTube video?")
