# RAG vs Full-Menu - my contribution to gen-ai-project

> This file documents **only my added work**. The team's `README.md`, `app.py` and `src/rag.py`, `assistant.py`, `engine.py`, `ticket.py` are unchanged.

**Pizza AI** answers menu questions and takes orders in English, French and Algerian Darija (Arabic script and Arabizi) for three restaurants. This repository now also contains a **controlled comparison between RAG and Full-Menu prompting** (see [Experiments](#4-evaluation-methodology)).

## 1. Objectives

1. Answer questions about menus, ingredients, allergens, prices and delivery without inventing information.
2. Take and modify orders in natural language, then produce a validated JSON ticket.
3. **Compare two ways of giving the menu to the LLM** - retrieval (RAG) versus the complete menu in the prompt - using the same data, model and questions.
4. Measure three mandatory metrics: **answer accuracy**, **exact orders**, **invented prices (target 0)**.

## 2. Architecture

```
data/restaurants.json ──► src/rag.py ──► ask_restaurant_assistant()      (RAG, existing)
        │                      │
        │                      └──► generate_text() ◄── src/full_menu.py (Full-Menu, new)
        │
        ├──► src/assistant.py (PizzaAssistant) ─► src/engine.py (OrderEngine) ─► src/ticket.py (validated JSON ticket)
        ├──► src/price_check.py   (new: every price must exist in the JSON)
        ├──► app.py + styles.css  (team interface, unchanged)
        └──► app_rag_vs_fullmenu.py (new demo)                    evaluation.py (new: experiments)
```

| Component | Role |
|---|---|
| `data/restaurants.json` | 3 restaurants × 15 pizzas: sizes/prices, ingredients, allergens, hours, delivery zones, promotion |
| `src/rag.py` | embeddings (`paraphrase-multilingual-MiniLM-L12-v2`), retrieval, prompts, Gemini calls (`gemini-3.1-flash-lite`) |
| `src/assistant.py`, `engine.py`, `ticket.py` | conversational order handling, deterministic validation and pricing (Pydantic) |
| `src/full_menu.py` | **new** Full-Menu prompting |
| `src/price_check.py` | **new** price validator used by the metric and by the app |
| `evaluation.py`, `make_report.py` | **new** experiment pipeline and PDF report |
| `app.py`, `styles.css` | the team's Streamlit interface (**not modified**) |
| `app_rag_vs_fullmenu.py` | **new** separate demo: RAG / Full-Menu / comparison + price guard + ordering |

## 3. The two approaches

**RAG (existing).** `ask_restaurant_assistant()` → `normalize_question()` (Gemini translates the question to English) → `retrieve_documents()` (cosine similarity between the question and per-pizza documents of the selected restaurant, top-3, plus the restaurant's general-information document) → `build_rag_prompt()` → `generate_text()`. Two LLM calls, short prompt, but the answer can only be as good as the retrieval.

**Full-Menu (new).** `ask_restaurant_full_menu()` → `build_full_menu_prompt()` puts the *entire* record of the selected restaurant (hours, delivery zones, promotion and all 15 pizzas) into the prompt → `generate_text()`. One LLM call, no embeddings, nothing can be missed by retrieval, but the prompt is longer. The answer rules are word-for-word the same as in `build_rag_prompt()`, so the **only** difference is the context.

## 4. Evaluation methodology

* **Same everything:** same `restaurants.json`, same Gemini model/settings (`generate_text`), same 49 questions, same 13 order conversations.
* **Dataset** (`tests/eval_dataset.json`): the team's 15 original questions (verbatim) + 34 new ones across price, ingredient, allergen, general information, missing-item, multilingual (FR / Arabic script / Arabizi) and order-total questions. Expected answers are **derived from `restaurants.json`**, not typed by hand.
* **Answer accuracy** = questions passing all deterministic checks (required price, required keywords, forbidden text, "not on the menu" statement) ÷ total. API errors count as wrong and are reported.
* **Exact orders:** both systems extract the final order as JSON from the same conversation (RAG with the retrieved documents, Full-Menu with the whole menu). An order is exact only if pizza names, sizes, quantities and removed ingredients all match, with no missing or extra pizza. Per-field accuracy is also reported.
* **Invented prices:** every price in an answer must exist for that restaurant (item prices, delivery fees, promotion numbers, plus totals derived from the question). Target: **0**.
* **Known test-set problems (excluded, not edited):** order test `O03` (no onions on *Chicken*, which has none) and `O05` (Margherita size never stated).
* **Limitations:** single run per question (Gemini is stochastic), rule-based checks, 1-2 digit numbers without a currency word are treated as quantities, three menus of 15 items.

## 5. Experimental results

<!-- RESULTS_START -->
_Measured on 2026-12-05 with `python evaluation.py --run` (49 questions)._

| Metric | RAG | Full-Menu |
|---|---|---|
| Answer accuracy (%) | 100.0 | 100.0 |
| Correct / total | 49/49 | 49/49 |
| Exact orders (%) | 100.0 | 100.0 |
| Exact orders incl. delivery (%) | 100.0 | 100.0 |
| Pizza-name accuracy (%) | 100.0 | 100.0 |
| Size accuracy (%) | 100.0 | 100.0 |
| Quantity accuracy (%) | 100.0 | 100.0 |
| Modification accuracy (%) | 100.0 | 100.0 |
| Invented prices (count, target 0) | 1 | 0 |
| Answers with invented prices | 1 | 0 |
| API errors | 0 | 0 |
| Mean latency / question (s) | 3.3 | 2.24 |
| Mean prompt size (chars) | 1744 | 4938 |

Answer accuracy: RAG 100.0% vs Full-Menu 100.0% - tie. Exact orders: RAG 100.0% vs Full-Menu 100.0%. Invented prices: RAG 1, Full-Menu 0 - the zero-invented-prices target was NOT met by every system. Prompt size: RAG 1744 chars vs Full-Menu 4938 chars (mean latency 3.3 s vs 2.24 s).
<!-- RESULTS_END -->

Detailed outputs: `results/results.csv`, `results/summary.json`, `results/fig_*.png`, `failure_analysis.md`, `docs/results_report.pdf`.

## 6. Installation

```powershell
git clone https://github.com/kalthoum88/gen-ai-project.git
cd gen-ai-project
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

The first RAG call downloads the multilingual embedding model (a few hundred MB).

## 7. API configuration

Get a Gemini key from Google AI Studio and keep it **outside the code**:

```powershell
$env:GOOGLE_API_KEY = "your-key"    # Linux/macOS: export GOOGLE_API_KEY="your-key"
```

In Google Colab store it as a secret named `GOOGLE_API_KEY`. Never commit keys (`.env` is already in `.gitignore`).

## 8. Launch the application

```powershell
streamlit run app_rag_vs_fullmenu.py     # my demo (the team's app: streamlit run app.py)
```

Choose a restaurant, then use the four modes: *Ask a menu question* (RAG), *Ask a menu question (Full-Menu)*, *Compare RAG vs Full-Menu*, *Place / modify an order* (uses the team's `PizzaAssistant`, unchanged). Any answer containing a price absent from `restaurants.json` is withheld. The live basket, order recap and JSON ticket are on the right.

## 9. Run the experiments

```powershell
pytest tests -q                              # 28 offline tests, no API needed (use `tests`, not bare pytest)
python evaluation.py --build-dataset         # regenerate tests/eval_dataset.json
python evaluation.py --run --limit 3 --sleep 5   # smoke test
python evaluation.py --run                   # full experiment (124 system runs ≈ 186 Gemini calls, resumable)
python make_report.py                        # 2-page PDF in docs/
jupyter lab                                  # open My_Assigned_Tasks_RAG_vs_FullMenu.ipynb
```

Integration instructions for teammates: [`docs/INTEGRATION_GUIDE.md`](docs/INTEGRATION_GUIDE.md).

## 10. AI assistant usage declaration

An AI assistant (Claude, by Anthropic) was used to help design and write `src/full_menu.py`, `src/price_check.py`, `evaluation.py`, `make_report.py`, the tests, the separate demo interface `app_rag_vs_fullmenu.py`, the notebook `My_Assigned_Tasks_RAG_vs_FullMenu.ipynb` and this documentation. The student reviewed, ran and is responsible for the submitted work. All experimental numbers are produced by running the code; none were written by hand.
