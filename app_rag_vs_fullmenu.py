"""Stand-alone demo: RAG vs Full-Menu + validated ordering.

Run from the project root:   streamlit run app_rag_vs_fullmenu.py

This file is SEPARATE from the team's app.py (which is not modified). It re-uses the team's
backend unchanged: PizzaAssistant (src/assistant.py) for orders/recap/ticket and
src/rag.py through PizzaAssistant.ask(); it adds Full-Menu prompting and a price guard.
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.assistant import PizzaAssistant
from src.rag import ask_all_restaurants_assistant
from src.full_menu import (
    ask_restaurant_full_menu,
    ask_all_restaurants_full_menu,
)
from src.price_check import find_invented_prices

ROOT = Path(__file__).resolve().parent
RESTAURANTS = json.loads((ROOT / "data" / "restaurants.json").read_text(encoding="utf-8"))
MODES = ["Ask (RAG)", "Ask (Full-Menu)", "Compare RAG vs Full-Menu", "Place / modify an order"]

st.set_page_config(page_title="Pizza AI - RAG vs Full-Menu", page_icon="🍕", layout="wide")


def guard(answer: str, restaurant_id: str) -> tuple[str, list[int]]:
    """Never show a price absent from the official restaurant data."""

    if restaurant_id == "all_restaurants":
        combined_data = {
            "items": [
                item
                for restaurant in RESTAURANTS.values()
                for item in restaurant.get("items", [])
            ],
            "delivery_zones": {
                zone: price
                for restaurant in RESTAURANTS.values()
                for zone, price in restaurant.get("delivery_zones", {}).items()
            },
            "promotion": " ".join(
                str(restaurant.get("promotion", ""))
                for restaurant in RESTAURANTS.values()
            ),
        }
        restaurant_data = combined_data
    else:
        restaurant_data = RESTAURANTS[restaurant_id]

    invented = find_invented_prices(answer, restaurant_data)

    if invented:
        return (
            "⚠️ The answer contained prices not found in the official "
            "restaurant database. Please check the menu.",
            invented,
        )

    return answer, []

def answer_question(
    question: str,
    rid: str,
    mode: str,
    assistant: PizzaAssistant | None,
) -> str:

    if rid == "all_restaurants":
        systems = {
            "Ask (RAG)": [
                ("RAG", lambda: ask_all_restaurants_assistant(question))
            ],
            "Ask (Full-Menu)": [
                ("Full-Menu", lambda: ask_all_restaurants_full_menu(question))
            ],
            "Compare RAG vs Full-Menu": [
                ("RAG", lambda: ask_all_restaurants_assistant(question)),
                ("Full-Menu", lambda: ask_all_restaurants_full_menu(question)),
            ],
        }[mode]

    else:
        systems = {
            "Ask (RAG)": [
                ("RAG", lambda: assistant.ask(question))
            ],
            "Ask (Full-Menu)": [
                ("Full-Menu", lambda: ask_restaurant_full_menu(question, rid))
            ],
            "Compare RAG vs Full-Menu": [
                ("RAG", lambda: assistant.ask(question)),
                ("Full-Menu", lambda: ask_restaurant_full_menu(question, rid)),
            ],
        }[mode]

    parts = []

    for label, ask in systems:
        try:
            text, invented = guard(str(ask()), rid)

            badge = (
                "✅ prices verified"
                if not invented
                else f"⚠️ invented: {invented}"
            )

        except Exception as error:
            text = f"Error: `{type(error).__name__}: {error}`"
            badge = "⚠️ no answer"

        if len(systems) > 1:
            parts.append(f"**{label}** · _{badge}_\n\n{text}")
        else:
            parts.append(text)

    return "\n\n---\n\n".join(parts)


def order_reply(result) -> str:
    if isinstance(result, dict):
        return str(result.get("next_message") or result.get("message") or result.get("status") or json.dumps(result, ensure_ascii=False))
    return str(result)


# ---------------- state ----------------
st.session_state.setdefault("assistants", {})
st.session_state.setdefault("chats", {})
st.session_state.setdefault("tickets", {})

st.title("🍕 Pizza AI - RAG vs Full-Menu")
RESTAURANT_OPTIONS = list(RESTAURANTS) + ["all_restaurants"]

rid = st.selectbox(
    "Restaurant",
    RESTAURANT_OPTIONS,
    format_func=lambda k: (
        "All Restaurants"
        if k == "all_restaurants"
        else RESTAURANTS[k]["name"]
    ),
)

if rid == "all_restaurants":
    assistant = None
    available_modes = MODES[:3]
else:
    if rid not in st.session_state.assistants:
        st.session_state.assistants[rid] = PizzaAssistant(rid)

    assistant = st.session_state.assistants[rid]
    available_modes = MODES

chat = st.session_state.chats.setdefault(rid, [])

mode = st.radio(
    "Mode",
    available_modes,
    horizontal=True,
)
left, right = st.columns([2, 1], gap="large")

with left:
    for m in chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    prompt = st.chat_input("Ask about the menu or place an order...")
    if prompt:
        chat.append({"role": "user", "content": prompt})
        with st.spinner("Thinking..."):
            try:
                reply = (order_reply(assistant.process_order_message(prompt)) if mode == MODES[3]
                         else answer_question(prompt, rid, mode, assistant))
            except Exception as error:
                reply = f"Could not process that message: `{type(error).__name__}: {error}`"
        chat.append({"role": "assistant", "content": reply})
        st.session_state.tickets.pop(rid, None)
        st.rerun()

with right:

    if rid == "all_restaurants":
        st.subheader("Restaurant Comparison")
        st.info(
            "You are exploring all three restaurants. "
            "Order placement is available only after selecting "
            "one specific restaurant."
        )

    else:
        st.subheader("Order recap")

        try:
            recap = assistant.show_recap()

            st.write(
                f"**Restaurant:** "
                f"{recap.get('restaurant', RESTAURANTS[rid]['name'])}"
            )

            for item in recap.get("items", []):
                st.write(
                    f"• {item.get('quantity', 1)} × "
                    f"{item.get('size', '')} "
                    f"{item.get('name', '')}"
                )

            st.write(
                f"**Subtotal:** {recap.get('subtotal')} DA · "
                f"**Discount:** {recap.get('discount')} DA · "
                f"**Delivery:** {recap.get('delivery_fee')} DA"
            )

            st.markdown(f"### Total: {recap.get('total')} DA")

            if recap.get("promotion_reward"):
                st.success(str(recap["promotion_reward"]))

            if st.button("Confirm this order", type="primary"):
                assistant.confirm(True)
                st.session_state.tickets[rid] = assistant.get_ticket()
                st.rerun()

        except Exception:
            st.info(
                "The recap appears when the basket and delivery details "
                "(zone, address, phone) are complete. "
                "Use the 'Place / modify an order' mode."
            )

        ticket = st.session_state.tickets.get(rid)

        if ticket:
            st.subheader("Validated JSON ticket")
            st.json(ticket)

    summary_path = ROOT / "results" / "summary.json"

    with st.expander("RAG vs Full-Menu experiment results"):

        if summary_path.exists():

            summary = json.loads(
                summary_path.read_text(encoding="utf-8")
            )

            for label, key in (
                ("RAG", "rag"),
                ("Full-Menu", "full_menu"),
            ):

                d = summary.get("systems", {}).get(key, {})

                st.write(
                    f"**{label}** - "
                    f"accuracy {d.get('accuracy_pct', '-')} % · "
                    f"exact orders {d.get('exact_order_pct', '-')} % · "
                    f"invented prices "
                    f"{d.get('invented_prices_total', '-')}"
                )

        else:
            st.info(
                "No results yet. Run `python evaluation.py --run`."
            )
