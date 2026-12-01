"""Offline tests for src/price_check.py (NEW)."""
from src.price_check import allowed_prices, extract_prices, find_invented_prices

RESTAURANT = {
    "items": [{"name": "Margherita", "sizes": {"Small": 500, "Medium": 700, "Large": 900}}],
    "delivery_zones": {"Bouakal": 200},
    "promotion": "10% discount for orders above 2000 DA.",
}


def test_basic_extraction():
    assert extract_prices("A Large Margherita costs 900 DA.") == [900]
    assert extract_prices("Small 500, Medium 700, Large 900") == [500, 700, 900]


def test_thousand_separators_and_decimals():
    assert extract_prices("1,100 DA") == [1100]
    assert extract_prices("1 100 DA") == [1100]
    assert extract_prices("900.00 DA") == [900]


def test_arabic_digits_and_currency():
    assert extract_prices("شحال ٩٠٠ دج") == [900]


def test_times_percent_quantities_phones_ignored():
    assert extract_prices("Open 10:00 - 23:00, 10% off") == []
    assert extract_prices("Two pizzas please") == []
    assert extract_prices("2 pizzas") == []
    assert extract_prices("call 0550000001") == []


def test_small_number_with_currency_is_a_price():
    assert extract_prices("it costs 50 DA") == [50]


def test_allowed_set_contains_items_delivery_promo():
    assert allowed_prices(RESTAURANT) == {500, 700, 900, 200, 10, 2000}


def test_invented_price_detection():
    assert find_invented_prices("Large Margherita: 900 DA", RESTAURANT) == []
    assert find_invented_prices("Large Margherita: 950 DA", RESTAURANT) == [950]
    assert find_invented_prices("Total 1100 DA", RESTAURANT) == [1100]
    assert find_invented_prices("Total 1100 DA", RESTAURANT, extra_allowed=[1100]) == []
