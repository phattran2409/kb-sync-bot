"""Part 3: decide what to upload."""
from dataclasses import dataclass, field


@dataclass
class Plan:
    added: list = field(default_factory=list)
    updated: list = field(default_factory=list)
    skipped: list = field(default_factory=list)


def article_id(slug: str) -> str:
    """123-how-to-x -> 123. The id survives a title change, the slug does not."""
    return slug.split("-", 1)[0]


def select(documents: list, remote: dict[str, str], limit: int, pinned: tuple = ()) -> list:
    """Pick the documents to keep in sync: pinned ones, then the first `limit`
    in source order (newest first), plus everything already on the store, so an
    uploaded article keeps getting updates after newer ones push it out.
    """
    if limit <= 0:
        return list(documents)
    ranked = sorted(documents, key=lambda d: article_id(d.slug) not in pinned)
    keep = {d.slug for d in ranked[:limit]}
    stored_ids = {article_id(slug) for slug in remote}
    return [d for d in documents if d.slug in keep or article_id(d.slug) in stored_ids]


def compare(documents: list, remote: dict[str, str]) -> Plan:
    """Slug not in remote -> added; different digest -> updated;
    same digest -> skipped.
    """
    plan = Plan()
    for doc in documents:
        if doc.slug not in remote:
            plan.added.append(doc)
        elif remote[doc.slug] != doc.digest:
            plan.updated.append(doc)
        else:
            plan.skipped.append(doc)
    return plan


def find_stale(documents: list, remote: dict[str, str]) -> list[str]:
    """Slugs on the store that the site no longer has (removed or renamed)."""
    return sorted(set(remote) - {d.slug for d in documents})
