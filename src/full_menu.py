"""Full-Menu prompting.

Alternative to the RAG pipeline in src/rag.py.  Instead of retrieving the
top-k documents with embeddings, the COMPLETE menu of the selected restaurant
is inserted into the prompt.

It re-uses (does not copy or modify) from src/rag.py:
    load_restaurants, normalize_restaurant_id, generate_text, MODEL_NAME
so both approaches use the same data, the same Gemini model and the same
retry logic.  The answer rules are the same text as build_rag_prompt(), so the
ONLY difference between the two systems is the context.
"""
from __future__ import annotations

from src.rag import generate_text, load_restaurants, normalize_restaurant_id

# Same rules as build_rag_prompt() in src/rag.py (kept identical on purpose).
ANSWER_RULES = """LANGUAGE RULES:
1. English question: answer in English.
2. French question: answer in French.
3. Darija in Arabic script: answer in Darija using Arabic script.
4. Arabizi: answer in Arabizi.
5. Do not change the customer's language unnecessarily.

INFORMATION RULES:
1. Never invent prices, ingredients, allergens or restaurant details.
2. If information is missing, say that you do not know.
3. For allergy questions, mention only listed allergens.
4. Explain that cross-contamination cannot be ruled out
   and that allergen safety cannot be guaranteed.
5. Be polite and concise.
6. Write all prices in Algerian dinars (DA)."""


def build_full_menu_context(restaurant_id: str) -> str:
    """Render the whole restaurant record as text, using the same layout as
    the documents built by src.rag.build_documents()."""
    restaurant_id = normalize_restaurant_id(restaurant_id)
    restaurant = load_restaurants()[restaurant_id]

    blocks = [f"""
        Restaurant: {restaurant['name']}
        Opening hours: {restaurant['opening_hours']}
        Delivery zones and prices: {restaurant['delivery_zones']}
        Promotion: {restaurant['promotion']}
        """]
    for pizza in restaurant["items"]:
        blocks.append(f"""
            Restaurant: {restaurant['name']}
            Pizza: {pizza['name']}
            Prices by size: {pizza['sizes']}
            Ingredients: {pizza['ingredients']}
            Allergens: {pizza['allergens']}
            """)
    return "\n\n".join(blocks)


def build_full_menu_prompt(question: str, restaurant_id: str) -> str:
    """Prompt with the complete menu as context (no retrieval)."""
    context = build_full_menu_context(restaurant_id)
    return f"""
You are a helpful multilingual pizza ordering assistant.

Answer using ONLY the information in the context.

{ANSWER_RULES}

CONTEXT:
{context}

CUSTOMER QUESTION:
{question}

ANSWER:
"""


def ask_restaurant_full_menu(question: str, restaurant_id: str) -> str:
    """Full-Menu counterpart of src.rag.ask_restaurant_assistant()."""
    restaurant_id = normalize_restaurant_id(restaurant_id)
    return generate_text(build_full_menu_prompt(question, restaurant_id))


def build_all_restaurants_context() -> str:
    """Build complete context for all restaurants."""
    blocks = []

    for restaurant_id, restaurant in load_restaurants().items():
        blocks.append(f"""
Restaurant: {restaurant['name']}
Opening hours: {restaurant['opening_hours']}
Delivery zones and prices: {restaurant['delivery_zones']}
Promotion: {restaurant['promotion']}
""")

        for pizza in restaurant["items"]:
            blocks.append(f"""
Restaurant: {restaurant['name']}
Pizza: {pizza['name']}
Prices by size: {pizza['sizes']}
Ingredients: {pizza['ingredients']}
Allergens: {pizza['allergens']}
""")

    return "\n\n".join(blocks)


def ask_all_restaurants_full_menu(question: str) -> str:
    """Answer using the complete menus of all restaurants."""
    context = build_all_restaurants_context()

    prompt = f"""
You are a helpful multilingual pizza assistant.

Answer using ONLY the information in the context.

{ANSWER_RULES}

Always identify which restaurant each price or detail belongs to.
Never mix information between restaurants.

CONTEXT:
{context}

CUSTOMER QUESTION:
{question}

ANSWER:
"""
    return generate_text(prompt)                                                                
