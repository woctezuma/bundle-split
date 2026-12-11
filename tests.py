import math
from unittest import TestCase

from src.fetch_utils import fetch_product_page_with_given_href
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
        # This tests what happens when prices are marked as "Unavailable".
        # Reference: https://gg.deals/game/in-the-valley-of-gods/
        href = "/game/in-the-valley-of-gods/"
        page_soup = fetch_product_page_with_given_href(product_href=href)

        price_items = extract_price_items(page_soup=page_soup)
        metadata = extract_metadata_for_all_prices(price_items=price_items)

        assert not metadata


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
