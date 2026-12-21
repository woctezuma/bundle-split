import math
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

import pytest
import requests
from bs4 import BeautifulSoup

from src.disk_utils import load_prices_from_disk, save_prices_to_disk
from src.fetch_utils import fetch_html_page
from src.parse_utils import (
    convert_to_float,
    fix_decimal_convention,
    parse_price,
    strip_price_text,
)
from src.soup_prices import extract_metadata_for_all_prices, extract_price_items
from src.split_utils import (
    get_ask_price_for_single_product,
    get_ask_prices_for_whole_bundle,
    get_bundle_value,
    round_price_to_multiple_of_delta,
    round_price_to_the_closest_cent,
    split_bundle_cost,
)


class TestSoupUtilsMethods(TestCase):
    @staticmethod
    def test_price_of_unreleased_product() -> None:
        page_soup = BeautifulSoup(
            """
            <div class="game-header-current-prices">
                <div>
                    <div class="game-info-price-col">
                        <a class="game-price-anchor-link" href="/unavailable">
                            Unavailable
                        </a>
                    </div>
                </div>
            </div>
            """,
            features="html.parser",
        )

        price_items = extract_price_items(page_soup=page_soup)
        metadata = extract_metadata_for_all_prices(price_items=price_items)

        assert len(price_items) == 1
        assert not metadata


class TestFetchUtilsMethods(TestCase):
    def test_http_error_is_raised(self) -> None:
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("403 Forbidden")
        scraper = Mock()
        scraper.get.return_value = response

        with pytest.raises(requests.HTTPError):
            fetch_html_page(
                "https://example.com",
                scraper=scraper,
                max_retries=1,
            )

        response.raise_for_status.assert_called_once_with()


class TestDiskUtilsMethods(TestCase):
    @patch("src.disk_utils.get_price_fname")
    def test_save_prices_replaces_previous_snapshot(
        self,
        get_price_fname_mock: Mock,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            get_price_fname_mock.return_value = str(Path(temp_dir) / "prices.json")
            save_prices_to_disk({"stale": {"#keyshops": 5.0}}, "bundle")
            save_prices_to_disk({"current": {"#keyshops": 10.0}}, "bundle")

            prices = load_prices_from_disk("bundle")

        assert prices == {"current": {"#keyshops": 10.0}}


class TestParseUtilsMethods(TestCase):
    def test_strip_price_text(self) -> None:
        assert strip_price_text("~12,34 €") == "12,34 "
        assert strip_price_text("12.34 €") == "12.34 "

    def test_fix_decimal_convention(self) -> None:
        assert fix_decimal_convention("12,34") == "12.34"

    def test_convert_to_float(self) -> None:
        assert math.isclose(convert_to_float("12.34"), 12.34)
        assert convert_to_float("Unavailable") == 0

    def test_parse_price(self) -> None:
        assert math.isclose(parse_price("~12,34 €"), 12.34)
        assert parse_price("0 €") == 0


class TestSplitUtilsMethods(TestCase):
    def test_round_price_to_the_closest_cent(self) -> None:
        assert math.isclose(round_price_to_the_closest_cent(12.345), 12.35)

    def test_round_price_to_multiple_of_delta(self) -> None:
        assert math.isclose(round_price_to_multiple_of_delta(12.34), 12.35)
        assert math.isclose(round_price_to_multiple_of_delta(12.32), 12.30)

    def test_get_bundle_value(self) -> None:
        ask_prices = {"game-a": 10.0, "game-b": 5.555}
        assert math.isclose(get_bundle_value(ask_prices), 15.55)

    def test_get_ask_price_for_single_product(self) -> None:
        product_metadata = {"#keyshops": 12.34, "official": 20.0}
        assert math.isclose(get_ask_price_for_single_product(product_metadata), 12.34)
        assert get_ask_price_for_single_product({}) == 0

    def test_get_ask_prices_for_whole_bundle(self) -> None:
        price_metadata = {
            "game-a": {"#keyshops": 10.0},
            "game-b": {"#keyshops": 5.0},
        }
        assert get_ask_prices_for_whole_bundle(price_metadata) == {
            "game-a": 10.0,
            "game-b": 5.0,
        }

    def test_split_bundle_cost_scales_to_target(self) -> None:
        ask_prices = {"game-a": 10.0, "game-b": 10.0}
        target_cost = 10.0

        split_prices = split_bundle_cost(ask_prices, target_cost, verbose=False)

        assert get_bundle_value(split_prices) == target_cost
        assert split_prices["game-a"] == split_prices["game-b"]

    def test_split_bundle_cost_preserves_target_with_uneven_prices(self) -> None:
        ask_prices = {"game-a": 10.0, "game-b": 5.0, "game-c": 2.0}
        target_cost = 10.0

        split_prices = split_bundle_cost(ask_prices, target_cost, verbose=False)

        assert split_prices == {"game-a": 5.90, "game-b": 2.95, "game-c": 1.15}
        assert get_bundle_value(split_prices) == target_cost

    def test_split_bundle_cost_scales_with_unrounded_bundle_value(self) -> None:
        ask_prices = {"game-a": 0.797712803809969}
        target_cost = 28.62460800678115

        split_prices = split_bundle_cost(ask_prices, target_cost, verbose=False)

        expected_cost = round_price_to_the_closest_cent(target_cost)
        assert math.isclose(get_bundle_value(split_prices), expected_cost)

    def test_split_bundle_cost_preserves_non_nickel_target(self) -> None:
        ask_prices = {"game-a": 10.0, "game-b": 5.0, "game-c": 2.0}
        target_cost = 10.03

        split_prices = split_bundle_cost(ask_prices, target_cost, verbose=False)

        assert get_bundle_value(split_prices) == target_cost

    def test_split_bundle_cost_rejects_zero_bundle_value(self) -> None:
        with pytest.raises(ValueError, match="Bundle value must be greater than zero"):
            split_bundle_cost({"game-a": 0.0}, 10.0, verbose=False)

    def test_split_bundle_cost_rejects_negative_target(self) -> None:
        with pytest.raises(ValueError, match="Target cost must not be negative"):
            split_bundle_cost({"game-a": 10.0}, -1.0, verbose=False)
