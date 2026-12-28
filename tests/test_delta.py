from app import delta
from app.converter import Document


def doc(slug: str, digest: str = "h1") -> Document:
    return Document(slug, f"https://example.com/{slug}", "text", digest)


def slugs(documents: list) -> list[str]:
    return [d.slug for d in documents]


def test_compare_splits_added_updated_skipped():
    documents = [doc("1-new"), doc("2-changed", "h2"), doc("3-same")]
    plan = delta.compare(documents, {"2-changed": "h1", "3-same": "h1"})
    assert slugs(plan.added) == ["1-new"]
    assert slugs(plan.updated) == ["2-changed"]
    assert slugs(plan.skipped) == ["3-same"]


def test_second_run_changes_nothing():
    documents = [doc("1-a"), doc("2-b")]
    plan = delta.compare(documents, {d.slug: d.digest for d in documents})
    assert not plan.added and not plan.updated
    assert len(plan.skipped) == 2


def test_select_takes_pinned_then_newest_up_to_limit():
    documents = [doc("4-d"), doc("3-c"), doc("2-b"), doc("1-a")]
    assert slugs(delta.select(documents, {}, 2, ("1",))) == ["4-d", "1-a"]


def test_select_keeps_stored_articles_pushed_out_by_newer_ones():
    documents = [doc("5-e"), doc("4-d"), doc("3-c")]
    remote = {"4-d": "h1", "3-c": "h1"}
    assert slugs(delta.select(documents, remote, 2)) == ["5-e", "4-d", "3-c"]


def test_select_zero_means_no_limit():
    documents = [doc("2-b"), doc("1-a")]
    assert delta.select(documents, {}, 0) == documents


def test_renamed_article_is_added_and_old_slug_reported():
    documents = [doc("9-z"), doc("1-new-title")]
    remote = {"1-old-title": "h1"}
    selected = delta.select(documents, remote, 1)
    assert "1-new-title" in slugs(selected)
    assert "1-new-title" in slugs(delta.compare(selected, remote).added)
    assert delta.find_stale(documents, remote) == ["1-old-title"]
