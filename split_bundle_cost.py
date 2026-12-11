import argparse

from src.constants import DEFAULT_BUNDLE_SLUG
from src.disk_utils import load_bundle_from_disk, load_prices_from_disk
from src.print_utils import export_ask_prices_for_spreadsheet, print_prices
from src.split_utils import get_ask_prices_for_whole_bundle, split_bundle_cost
from src.tier_utils import load_target_cost


def main(bundle_slug: str, target_cost_in_euros: float) -> bool:
    price_metadata = load_prices_from_disk(bundle_slug)

    ask_prices = get_ask_prices_for_whole_bundle(price_metadata)
    split_prices = split_bundle_cost(ask_prices, target_cost_in_euros)

    bundle_metadata = load_bundle_from_disk(bundle_slug)
    export_ask_prices_for_spreadsheet(bundle_metadata, prices=ask_prices)
    print_prices(bundle_metadata, prices=split_prices)

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Split the cost of a bundle across its games.",
    )
    parser.add_argument(
        "--bundle",
        dest="bundle_slug",
        type=str,
        default=DEFAULT_BUNDLE_SLUG,
        help="Bundle slug at gg.deals",
    )
    parser.add_argument(
        "--cost",
        dest="target_cost_in_euros",
        type=float,
        default=None,
        help="Target cost of the bundle, e.g. the retail price of the bundle, or the cost of the highest tier. Defaults to the highest tier price.",
    )
    args = parser.parse_args()

    bundle_slug = args.bundle_slug
    target_cost_in_euros = args.target_cost_in_euros
    if target_cost_in_euros is None:
        target_cost_in_euros = load_target_cost(bundle_slug)

    main(bundle_slug, target_cost_in_euros)
