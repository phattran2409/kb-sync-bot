from google.genai import interactions

from scripts import ask

URL = "https://example.com/1-a"


def answer(text: str) -> str:
    note = {"type": "file_citation", "custom_metadata": {"url": URL}}
    step = {"type": "model_output", "content": [{"type": "text", "text": text, "annotations": [note, note]}]}
    interaction = interactions.Interaction.model_validate(
        {"id": "x", "status": "completed", "created": "2026-01-01T00:00:00Z",
         "updated": "2026-01-01T00:00:00Z", "steps": [step]}
    )
    return ask.with_citations(*ask.read_answer(interaction))


def test_missing_citation_is_added_once():
    assert answer("Open the app.") == f"Open the app.\n\nArticle URL: {URL}"


def test_citation_written_by_the_model_is_left_alone():
    text = f"Open the app.\nArticle URL: {URL}"
    assert answer(text) == text
