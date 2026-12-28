from types import SimpleNamespace as NS

import pytest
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


class ApiError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code


def client_failing_with(status, calls):
    def create(model, **request):
        calls.append(model)
        if model == "main":
            raise ApiError(status)
        return "ok"

    return NS(interactions=NS(create=create))


def test_overloaded_model_falls_back():
    calls = []
    assert ask.create_interaction(client_failing_with(503, calls), "main") == "ok"
    assert calls == ["main", ask.FALLBACK_MODEL]


def test_permanent_error_is_not_hidden():
    calls = []
    with pytest.raises(ApiError):
        ask.create_interaction(client_failing_with(400, calls), "main")
    assert calls == ["main"]
