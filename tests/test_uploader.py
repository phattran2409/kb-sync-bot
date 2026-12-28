"""Uploader against an in-memory fake of the File Search API (no key needed)."""
from types import SimpleNamespace as NS

import pytest
from google.genai import types

from app import delta, uploader
from app.converter import Document

SETTINGS = NS(api_key="fake", store_name="kb")


class FakeClient:
    def __init__(self):
        self.stores, self.docs, self.log = [], [], []
        self.error = None
        self.file_search_stores = NS(
            list=lambda: self.stores,
            create=self._create,
            upload_to_file_search_store=self._upload,
            documents=NS(list=lambda parent: list(self.docs), delete=self._delete),
        )
        self.operations = NS(get=lambda op: NS(done=True, error=self.error))

    def _create(self, config):
        store = NS(name="fileSearchStores/1", display_name=config["display_name"])
        self.stores.append(store)
        return store

    def _upload(self, file_search_store_name, file, config):
        types.UploadToFileSearchStoreConfig(**config)  # rejects unknown fields
        meta = [NS(**m) for m in config["custom_metadata"]]
        self.docs.append(NS(name=f"doc/{len(self.log)}", custom_metadata=meta, state=None))
        self.log.append(("upload", meta[0].string_value))
        return NS(done=False, error=None)

    def _delete(self, name, config):
        self.docs = [d for d in self.docs if d.name != name]
        self.log.append(("delete", name))


@pytest.fixture
def client(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(uploader, "get_client", lambda key: fake)
    monkeypatch.setattr(uploader, "POLL_SECONDS", 0)
    return fake


def doc(slug, digest="h1"):
    return Document(slug, f"https://example.com/{slug}", "some text", digest)


def sync(documents):
    store = uploader.get_store(SETTINGS)
    plan = delta.compare(documents, uploader.list_remote(SETTINGS, store))
    uploader.apply(SETTINGS, store, plan)
    return len(plan.added), len(plan.updated), len(plan.skipped)


def test_first_run_uploads_second_run_skips(client):
    assert sync([doc("1-a"), doc("2-b")]) == (2, 0, 0)
    assert sync([doc("1-a"), doc("2-b")]) == (0, 0, 2)
    assert len(client.stores) == 1


def test_update_deletes_the_old_copy_before_uploading(client):
    sync([doc("1-a"), doc("2-b")])
    client.log.clear()
    assert sync([doc("1-a", "h2"), doc("2-b")]) == (0, 1, 1)
    assert client.log == [("delete", "doc/0"), ("upload", "1-a")]
    assert len(client.docs) == 2


def test_failed_and_duplicate_documents_are_replaced(client):
    sync([doc("1-a"), doc("2-b")])
    client.docs[0].state = types.DocumentState.STATE_FAILED
    client.docs.append(NS(**{**vars(client.docs[1]), "name": "doc/copy"}))
    assert sync([doc("1-a"), doc("2-b")]) == (0, 2, 0)
    assert len(client.docs) == 2


def test_indexing_error_stops_the_job(client):
    client.error = {"message": "boom"}
    with pytest.raises(RuntimeError, match="1-a"):
        sync([doc("1-a")])


@pytest.mark.parametrize("words, chunks", [(1, 1), (400, 1), (401, 2), (750, 2), (751, 3)])
def test_estimate_chunks(words, chunks):
    assert uploader.estimate_chunks("w " * words) == chunks
