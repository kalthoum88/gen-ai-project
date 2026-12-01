"""Offline tests for src/full_menu.py (NEW). No Gemini call is made."""
from unittest.mock import patch

import src.full_menu as fm
from src.rag import load_restaurants

R = load_restaurants()


def test_context_contains_every_item_price_and_zone():
    for rid, rest in R.items():
        ctx = fm.build_full_menu_context(rid)
        assert rest["name"] in ctx and rest["opening_hours"] in ctx and rest["promotion"] in ctx
        for item in rest["items"]:
            assert item["name"] in ctx
            for price in item["sizes"].values():
                assert str(price) in ctx
        for zone in rest["delivery_zones"]:
            assert zone in ctx


def test_context_does_not_leak_other_restaurants():
    ctx = fm.build_full_menu_context("pizza_house")
    assert "Italian Corner" not in ctx and "Fast Pizza" not in ctx


def test_prompt_has_question_and_rules():
    prompt = fm.build_full_menu_prompt("How much is a Large Margherita?", "pizza_house")
    assert "How much is a Large Margherita?" in prompt
    assert "Never invent prices" in prompt and "CONTEXT:" in prompt


def test_ask_uses_generate_text_once_with_full_prompt():
    with patch.object(fm, "generate_text", return_value="ok") as gen:
        assert fm.ask_restaurant_full_menu("hello", "pizza_house") == "ok"
    gen.assert_called_once()
    assert "Pizza: Margherita" in gen.call_args[0][0]


def test_restaurant_id_is_normalised():
    with patch.object(fm, "generate_text", return_value="ok") as gen:
        fm.ask_restaurant_full_menu("hi", "Pizza House")
    assert "Restaurant: Pizza House" in gen.call_args[0][0]
