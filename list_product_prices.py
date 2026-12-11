import argparse

import cloudscraper

from src.constants import DEFAULT_BUNDLE_SLUG
from src.disk_utils import load_bundle_from_disk, save_prices_to_disk
from src.fetch_utils import fetch_product_page_with_given_href
from src.soup_prices import extract_metadata_for_all_prices, extract_price_items


def main(bundle_slug: str, scraper: cloudscraper.CloudScraper | None = None) -> bool:
    bundle_metadata = load_bundle_from_disk(bundle_slug)

    price_metadata = {}

    if scraper is None:
        scraper = cloudscraper.create_scraper()

    for i, slug in enumerate(bundle_metadata, start=1):
        print(f"{i:02d}) {slug}")

        product = bundle_metadata[slug]
        page_soup = fetch_product_page_with_given_href(
            product_href=product["href"],
            scraper=scraper,
        )

        price_items = extract_price_items(page_soup=page_soup)
        price_metadata[slug] = extract_metadata_for_all_prices(price_items=price_items)

    print(price_metadata)
    save_prices_to_disk(data=price_metadata, bundle_slug=bundle_slug)

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Fetch the prices of all games in a bundle from gg.deals.",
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
