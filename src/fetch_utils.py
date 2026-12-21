import time

import cloudscraper
import requests
from bs4 import BeautifulSoup

from src.constants import DEFAULT_BUNDLE_SLUG

MAX_RETRIES: int = 3
REQUEST_TIMEOUT_IN_SECONDS: float = 10


def get_domain_url() -> str:
    return "https://gg.deals"


def get_news_endpoint(news_category: str, news_item_slug: str) -> str:
    return f"/{news_category}/{news_item_slug}"


def get_bundle_endpoint(bundle_slug: str) -> str:
    return get_news_endpoint(news_category="bundle", news_item_slug=bundle_slug)


def get_bundle_url(bundle_slug: str) -> str:
    return get_domain_url() + get_bundle_endpoint(bundle_slug)


def get_product_url(product_href: str) -> str:
    return get_domain_url() + product_href


def fetch_html_page(
    url: str,
    scraper: cloudscraper.CloudScraper | None = None,
    *,
    max_retries: int = MAX_RETRIES,
    timeout: float = REQUEST_TIMEOUT_IN_SECONDS,
) -> BeautifulSoup:
    if scraper is None:
        scraper = cloudscraper.create_scraper()

    attempt = 0
    while True:
        attempt += 1
        try:
            response = scraper.get(url, timeout=timeout)
            response.raise_for_status()
        except (
            requests.RequestException,
            cloudscraper.exceptions.CloudflareException,
        ):
            if attempt >= max_retries:
                raise
            time.sleep(2 ** (attempt - 1))
        else:
            return BeautifulSoup(response.text, features="html.parser")


def fetch_bundle_page_with_given_slug(
    bundle_slug: str,
    scraper: cloudscraper.CloudScraper | None = None,
) -> BeautifulSoup:
    return fetch_html_page(url=get_bundle_url(bundle_slug), scraper=scraper)


def fetch_product_page_with_given_href(
    product_href: str,
    scraper: cloudscraper.CloudScraper | None = None,
) -> BeautifulSoup:
    return fetch_html_page(url=get_product_url(product_href), scraper=scraper)


def main() -> bool:
    fetch_bundle_page_with_given_slug(DEFAULT_BUNDLE_SLUG)
    return True


if __name__ == "__main__":
    main()
