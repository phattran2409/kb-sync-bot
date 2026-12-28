"""Run the pipeline once: scrape, convert, upload only the delta."""
from app import config, converter, delta, scraper, uploader


def main() -> None:
    settings = config.load()
    articles = scraper.fetch_articles(settings.articles_url)
    documents = [converter.to_document(a) for a in articles]

    store = uploader.get_store(settings)
    remote = uploader.list_remote(settings, store)  # {slug: hash}
    selected = delta.select(documents, remote, settings.max_articles, settings.pinned_ids)
    converter.save(selected, settings.data_dir)
    print(f"fetched={len(documents)} selected={len(selected)} on_store={len(remote)}")

    for slug in delta.find_stale(documents, remote):
        print(f"WARNING: {slug} is on the store but no longer on the site (kept)")

    plan = delta.compare(selected, remote)
    uploader.apply(settings, store, plan)

    print(f"added={len(plan.added)} updated={len(plan.updated)} skipped={len(plan.skipped)}")


if __name__ == "__main__":
    main()  # an unhandled error gives a non-zero exit code
