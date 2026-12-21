import math

from src.parse_utils import get_currency_symbol


def get_keyshop_label() -> str:
    return "#keyshops"


def get_ask_price_for_single_product(product_metadata: dict[str, float]) -> float:
    keyshop_label = get_keyshop_label()
    return product_metadata.get(keyshop_label, 0)


def get_ask_prices_for_whole_bundle(
    price_metadata: dict[str, dict[str, float]],
) -> dict[str, float]:
    return {
        slug: get_ask_price_for_single_product(product_metadata)
        for slug, product_metadata in price_metadata.items()
    }


def round_price_to_the_closest_cent(price: float) -> float:
    num_decimal_digits = 2
    return round(price, num_decimal_digits)


def round_price_to_multiple_of_delta(price: float, delta: float = 0.05) -> float:
    return delta * round(price / delta)


def get_bundle_value(ask_prices: dict[str, float]) -> float:
    total = sum(ask_prices.values())
    return round_price_to_the_closest_cent(total)


def _adjust_split_prices_to_target(
    split_prices: dict[str, float],
    ranked_slugs: list[str],
    target_cost: float,
) -> dict[str, float]:
    adjusted_prices = split_prices.copy()
    cents_per_euro = 100
    residual_cents = round(
        (target_cost - get_bundle_value(adjusted_prices)) * cents_per_euro,
    )
    if residual_cents == 0:
        return adjusted_prices

    step = 1 if residual_cents > 0 else -1
    adjustment = step / cents_per_euro
    ordered_slugs = ranked_slugs if step > 0 else ranked_slugs[::-1]

    for index in range(abs(residual_cents)):
        for offset in range(len(ordered_slugs)):
            slug = ordered_slugs[(index + offset) % len(ordered_slugs)]
            adjusted_price = round_price_to_the_closest_cent(
                adjusted_prices[slug] + adjustment,
            )
            if adjusted_price < 0:
                continue
            adjusted_prices[slug] = adjusted_price
            break

    return adjusted_prices


def split_bundle_cost(
    ask_prices: dict[str, float],
    target_cost: float,
    *,
    verbose: bool = True,
) -> dict[str, float]:
    bundle_value = sum(ask_prices.values())
    if bundle_value <= 0:
        msg = "Bundle value must be greater than zero."
        raise ValueError(msg)
    if target_cost < 0:
        msg = "Target cost must not be negative."
        raise ValueError(msg)

    target_total = round_price_to_the_closest_cent(target_cost)
    cost_value_ratio = target_total / bundle_value

    if verbose:
        print(f"Bundle value: {bundle_value:.2f} {get_currency_symbol()}")

    delta = 0.05
    target_units = round(target_total / delta)
    exact_units = {
        slug: ask * cost_value_ratio / delta for slug, ask in ask_prices.items()
    }
    split_units = {slug: math.floor(units) for slug, units in exact_units.items()}
    remaining_units = target_units - sum(split_units.values())
    remainders = {slug: exact_units[slug] - split_units[slug] for slug in ask_prices}
    ranked_slugs = sorted(
        ask_prices,
        key=lambda slug: (-remainders[slug], slug),
    )

    for slug in ranked_slugs[:remaining_units]:
        split_units[slug] += 1

    split_prices = {
        slug: round_price_to_the_closest_cent(units * delta)
        for slug, units in split_units.items()
    }
    split_prices = _adjust_split_prices_to_target(
        split_prices,
        ranked_slugs=ranked_slugs,
        target_cost=target_total,
    )

    if verbose:
        total = get_bundle_value(split_prices)
        print(f"Bundle cost: {total:.2f} {get_currency_symbol()}")

    return split_prices
