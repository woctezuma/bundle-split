import argparse

import cloudscraper
from bs4 import BeautifulSoup

from src.constants import DEFAULT_BUNDLE_SLUG
from src.disk_utils import save_bundle_to_disk
from src.fetch_utils import fetch_bundle_page_with_given_slug
from src.soup_games import extract_game_items, extract_metadata_for_all_games


def main(
    bundle_slug: str,
    page_soup: BeautifulSoup | None = None,
    scraper: cloudscraper.CloudScraper | None = None,
) -> bool:
    if page_soup is None:
        page_soup = fetch_bundle_page_with_given_slug(bundle_slug, scraper=scraper)

    game_items = extract_game_items(page_soup=page_soup)
    metadata = extract_metadata_for_all_games(game_items=game_items)

    print(metadata)
    save_bundle_to_disk(data=metadata, bundle_slug=bundle_slug)

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Fetch the content of a bundle from gg.deals.",
    )
    parser.add_argument(
        "--bundle",
        dest="bundle_slug",
        type=str,
        default=DEFAULT_BUNDLE_SLUG,
        help="Bundle slug at gg.deals",
    )
    args = parser.parse_args()

    main(args.bundle_slug)
