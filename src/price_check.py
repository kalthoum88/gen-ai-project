"""Price validation against data/restaurants.json.  (NEW FILE - Task 2 / Task 4)

Pure Python (no API, no heavy dependencies).  It is used by:
  * evaluation.py  -> the "Invented Prices" metric (target: ZERO)
  * app.py         -> blocks any chatbot answer that contains a price
                      which does not exist in the restaurant's menu.

Definition used in this project
-------------------------------
A *price mention* is a number in the answer that
  (a) is written next to a currency word (DA, DZD, dinar(s), دج, دينار), or
  (b) is a bare number with 3 or more digits (menu prices are >= 100 DA).
Times (10:00), percentages (10%) and long numbers (phone numbers, >= 7 digits)
are ignored.  1-2 digit numbers without a currency word are treated as
quantities, not prices (documented limitation).

A price mention is *invented* when it is not in the allowed set of the selected
restaurant: item prices per size, delivery fees and the numbers of the
promotion text (e.g. 2000, 2500), plus optional derived totals supplied by
the caller (e.g. the sum of two pizzas the customer asked about).
"""
from __future__ import annotations

import re
from typing import Iterable

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_TIME_RE = re.compile(r"\b\d{1,2}\s*[:hH]\s*\d{2}\b")
_PERCENT_RE = re.compile(r"\d+(?:[.,]\d+)?\s*%")
_NUMBER_RE = re.compile(r"\d[\d.,\u00a0\u202f]*\d|\d")
_CURRENCY_BEFORE = re.compile(r"(?:da|dzd|dinars?|dinar|دج|د\.ج|دينار|دنانير)\s*$", re.I)
_CURRENCY_AFTER = re.compile(r"^\s*(?:da\b|dzd\b|dinars?\b|dinar\b|دج|د\.ج|دينار|دنانير)", re.I)


def _to_int(token: str) -> int | None:
    """Convert a numeric token such as '1,100', '1.100', '900.00' to an int."""
    t = token.replace("\u00a0", " ").replace("\u202f", " ")
    if re.fullmatch(r"\d{1,3}(?:[.,\u00a0 ]\d{3})+", t.replace(" ", "\u00a0")):
        return int(re.sub(r"\D", "", t))            # thousands separators
    m = re.fullmatch(r"(\d+)[.,](\d+)", t)
    if m:                                            # decimals: 900.00 -> 900
        value = float(f"{m.group(1)}.{m.group(2)}")
        return int(value) if value == int(value) else None
    if t.isdigit():
        return int(t)
    return None


def extract_prices(text: str) -> list[int]:
    """Return every price mention (as int, DA) found in *text*."""
    if not text:
        return []
    text = text.translate(_ARABIC_DIGITS)
    text = _TIME_RE.sub(" ", text)
    text = _PERCENT_RE.sub(" ", text)
    # "1 100 DA" (1-digit lead group + plain space) is one number.
    text = re.sub(r"(?<!\d)(\d) (\d{3})(?!\d)", r"\1\2", text)

    prices: list[int] = []
    for match in _NUMBER_RE.finditer(text):
        token = match.group()
        value = _to_int(token)
        if value is None:
            # e.g. "500,700,900" -> fall back to the separate numbers
            for part in re.split(r"[.,]", token):
                if part.isdigit() and len(part) >= 3:
                    prices.append(int(part))
            continue
        digits = len(re.sub(r"\D", "", token))
        if digits >= 7:                              # phone numbers etc.
            continue
        before = text[max(0, match.start() - 12):match.start()]
        after = text[match.end():match.end() + 12]
        has_currency = bool(_CURRENCY_BEFORE.search(before) or _CURRENCY_AFTER.search(after))
        if has_currency or value >= 100:
            prices.append(value)
    return prices


def allowed_prices(restaurant: dict, extra: Iterable[int] = ()) -> set[int]:
    """All numbers that legitimately exist for one restaurant."""
    allowed: set[int] = set(int(v) for v in extra)
    for item in restaurant.get("items", []):
        allowed.update(int(v) for v in item.get("sizes", {}).values())
    allowed.update(int(v) for v in restaurant.get("delivery_zones", {}).values())
    allowed.update(int(n) for n in re.findall(r"\d+", str(restaurant.get("promotion", ""))))
    return allowed


def find_invented_prices(answer: str, restaurant: dict, extra_allowed: Iterable[int] = ()) -> list[int]:
    """Prices in *answer* that are absent from *restaurant* (and from extra_allowed)."""
    allowed = allowed_prices(restaurant, extra_allowed)
    return [p for p in extract_prices(answer) if p not in allowed]
