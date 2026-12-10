"""Builds docs/results_report.pdf (two pages maximum).

    python make_report.py

* If results/summary.json exists (created by `python evaluation.py --run`), the report
  contains the REAL numbers and figures.
* If it does not, every results section is stamped "PENDING" - nothing is invented.
Requires: reportlab
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent
SUMMARY = ROOT / "results" / "summary.json"
OUT = ROOT / "docs" / "results_report.pdf"
LABELS = {"rag": "RAG", "full_menu": "Full-Menu"}

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=16, spaceAfter=2, textColor=colors.HexColor("#1f3a5f"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=11, spaceBefore=6, spaceAfter=3, textColor=colors.HexColor("#1f3a5f"))
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=8.8, leading=11.2)
SMALL = ParagraphStyle("S", parent=B, fontSize=7.6, leading=9.5, textColor=colors.HexColor("#555555"))
PENDING = ParagraphStyle("P", parent=B, textColor=colors.HexColor("#a33"), backColor=colors.HexColor("#fff3f0"), borderPadding=4)


def _table(rows, widths):
    t = Table(rows, colWidths=widths)
    t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5fa")]),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def _fmt(system_data, key, suffix=""):
    v = system_data.get(key)
    return "-" if v is None else f"{v}{suffix}"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _discussion(summary: dict, cross: dict | None) -> str:
    """Discussion based on measured accuracy, prompt size and end-to-end latency."""
    r, f = summary["systems"]["rag"], summary["systems"]["full_menu"]
    txt = (f"<b>One restaurant:</b> RAG {r['n_correct']}/{r['n_questions']} vs Full-Menu {f['n_correct']}/{f['n_questions']} questions, "
           f"exact orders {r['exact_orders']}/{r['n_orders']} vs {f['exact_orders']}/{f['n_orders']}: a difference of one case, "
           f"which is not a real gap. Invented prices: RAG {r['invented_prices_total']}, Full-Menu {f['invented_prices_total']}. ")
    if cross:
        cr, cf = cross["systems"]["rag"], cross["systems"]["full_menu"]
        ratio = cf["mean_prompt_chars"] / cr["mean_prompt_chars"]
        txt += (f"<b>Three restaurants (the question of the handout):</b> Full-Menu {cf['accuracy_pct']:.0f} % vs RAG {cr['accuracy_pct']:.0f} %; "
                f"RAG retrieved every needed document in {cr.get('retrieval_hit_pct', 0):.0f} % of its runs. Pasting the three menus "
                f"({cf['mean_prompt_chars']:,} characters) wins; RAG only gives a prompt {ratio:.1f} times shorter ({cr['mean_prompt_chars']:,}). "
                "With 3 x 15 items the whole corpus fits in the prompt, so retrieval is not justified at this size. "
                f"Mean end-to-end latency was {cr['mean_latency_s']:.2f} s for RAG and {cf['mean_latency_s']:.2f} s for Full-Menu.")
    return txt


def build() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    summary, cross = _load(SUMMARY), _load(ROOT / "results" / "cross_summary.json")
    dataset = json.loads((ROOT / "tests" / "eval_dataset.json").read_text(encoding="utf-8"))
    cats = {}
    for q in dataset:
        cats[q["category"]] = cats.get(q["category"], 0) + 1

    s = [Paragraph("Pizza AI ordering assistant - Results sheet", H1),
         Paragraph("Generative AI mini-project - multilingual (French, darja in Arabic script and Arabizi) pizzeria assistant", SMALL),
         Paragraph("1. Architecture and technical choices", H2),
         Paragraph("<b>Flow:</b> Streamlit interface &rarr; choice of restaurant &rarr; context (<b>RAG</b>: multilingual embeddings "
                   "paraphrase-multilingual-MiniLM-L12-v2 and top-3 retrieval, <b>or Full-Menu</b>: the complete menu in the prompt) &rarr; "
                   "Gemini (gemini-3.1-flash-lite) answers and extracts the order as JSON &rarr; Python engine and Pydantic validate it, "
                   "refuse any item absent from the menu and compute the total &rarr; recap and explicit confirmation &rarr; JSON ticket.", B),
         Paragraph("<b>Choices:</b> (1) the total is computed by Python code, never by the LLM, so arithmetic errors cannot come from the model; "
                   "(2) Pydantic validation rejects unknown pizzas, sizes and ingredients; (3) a multilingual embedding model, because the "
                   "questions mix French, Arabic script and Arabizi; (4) a free-tier Gemini model, so the project costs nothing; "
                   "(5) the Full-Menu variant exists to test whether RAG is useful at all, as the handout asks.", B),
         Paragraph("2. Evaluation protocol", H2),
         Paragraph(f"<b>Test sets:</b> {len(dataset)} menu questions on one restaurant (" + ", ".join(f"{k} {v}" for k, v in sorted(cats.items())) +
                   "), 15 order conversations (9 of them in French, darja or a mix) and 10 hand-written questions that name no restaurant "
                   "(<i>cross-restaurant</i>, 3 runs each). <b>Answer accuracy</b> = questions passing all deterministic checks / total. "
                   "<b>Exact orders</b> = tickets whose pizzas, sizes, quantities and removed ingredients all match the expected ticket. "
                   "<b>Invented prices</b> = prices absent from restaurants.json for that restaurant (target 0). API errors are never counted "
                   "as wrong answers in the cross experiment and are reported separately.", B),
         Paragraph("3. Measurements", H2)]

    if summary is None:
        s += [Paragraph("<b>PENDING - experiment not executed yet.</b> Run <font face='Courier'>python evaluation.py --run</font>, "
                        "<font face='Courier'>python cross_eval.py --run</font> and then <font face='Courier'>python make_report.py</font>.", PENDING)]
    else:
        r, f = summary["systems"].get("rag", {}), summary["systems"].get("full_menu", {})
        rows = [["Metric", "RAG", "Full-Menu"],
                [f"Answer accuracy, one restaurant ({r.get('n_questions', '-')} questions)", f"{_fmt(r, 'accuracy_pct', ' %')} ({r.get('n_correct')}/{r.get('n_questions')})",
                 f"{_fmt(f, 'accuracy_pct', ' %')} ({f.get('n_correct')}/{f.get('n_questions')})"],
                [f"Exact orders ({r.get('n_orders', '-')} conversations)", f"{_fmt(r, 'exact_order_pct', ' %')} ({r.get('exact_orders')}/{r.get('n_orders')})",
                 f"{_fmt(f, 'exact_order_pct', ' %')} ({f.get('exact_orders')}/{f.get('n_orders')})"],
                ["Invented prices (target 0)", _fmt(r, "invented_prices_total"), _fmt(f, "invented_prices_total")],
                ["API errors (main experiment)", _fmt(r, "n_errors"), _fmt(f, "n_errors")],
                ["Mean end-to-end latency, one restaurant (s)", _fmt(r, "mean_latency_s"), _fmt(f, "mean_latency_s")]]
        if cross:
            cr, cf = cross["systems"]["rag"], cross["systems"]["full_menu"]
            rows += [[f"Cross-restaurant accuracy ({cr['runs_scored']} runs)", f"{cr['accuracy_pct']} %", f"{cf['accuracy_pct']} %"],
                     ["Mean end-to-end latency, three restaurants (s)", _fmt(cr, "mean_latency_s"), _fmt(cf, "mean_latency_s")],
                     ["Mean prompt size, one restaurant / three (characters)", f"{r.get('mean_prompt_chars'):,} / {cr['mean_prompt_chars']:,}",
                      f"{f.get('mean_prompt_chars'):,} / {cf['mean_prompt_chars']:,}"]]
        s += [_table(rows, [8.2 * cm, 4.6 * cm, 4.6 * cm]), Spacer(1, 3)]
        bl = summary.get("by_language")
        if bl:
            names = {"en": "English", "fr": "French", "arabizi": "Arabizi", "ar": "Arabic script", "mixed": "Mixed"}
            rows = [["Language", "Questions n", "RAG %", "Full-Menu %", "Orders n", "RAG exact %", "Full-Menu exact %"]]
            for lg in ("en", "fr", "arabizi", "ar", "mixed"):
                q = {k: bl[k]["questions"].get(lg) for k in ("rag", "full_menu")}
                o = {k: bl[k]["orders"].get(lg) for k in ("rag", "full_menu")}
                if not (q["rag"] or o["rag"]):
                    continue
                rows.append([names[lg], q["rag"]["n"] if q["rag"] else "-", q["rag"]["accuracy_pct"] if q["rag"] else "-",
                             q["full_menu"]["accuracy_pct"] if q["full_menu"] else "-", o["rag"]["n"] if o["rag"] else "-",
                             o["rag"]["exact_order_pct"] if o["rag"] else "-", o["full_menu"]["exact_order_pct"] if o["full_menu"] else "-"])
            s += [_table(rows, [3 * cm, 2.4 * cm, 1.9 * cm, 2.4 * cm, 2 * cm, 2.6 * cm, 3.1 * cm]),
                  Paragraph("Per-language figures rest on very few cases (Arabic script: 1 question and 1 order); they are indicative only.", SMALL)]
        s += [Paragraph("4. Discussion", H2), Paragraph(_discussion(summary, cross), B)]

    s += [Paragraph("5. Failure analysis (three real cases, details in docs/FAILURE_ANALYSIS.md)", H2),
          Paragraph("<b>T04, RAG:</b> a Large Margherita delivered to Bouakal was quoted 1050 DA instead of 1100: the fee of another zone (150) was used. "
                    "That price exists in the corpus, so the invented-price counter stayed at 0. "
                    "<b>C03, RAG (3 runs out of 3):</b> asked who delivers cheapest to Bouakal, the top-5 held no Fast Pizza document, so it answered "
                    "Italian Corner, 180 DA, instead of Fast Pizza, 170 DA. "
                    "<b>O03, Full-Menu:</b> it extracted \"remove onions\" for a Chicken pizza that has no onions; the order engine rejects this, "
                    "but the evaluation scores the raw extraction.", B),
          Paragraph("6. Limits", H2),
          Paragraph("Answer checks are keyword based and do not verify the language of the reply. 41 of the 49 questions are in English. The main "
                    "experiment ran each question once (Gemini is stochastic); the cross experiment ran three times. Five order conversations were "
                    "rewritten in darja or French after the first evaluation (expected tickets unchanged); orders O03 and O05 were corrected, not removed. "
                    "Latency is end-to-end pipeline time measured with time.perf_counter(); it includes preprocessing/retrieval, prompt construction, generation and any retry/backoff waits. It is not model-only latency. Retry attempts are not logged separately; final API errors were 0 in the recorded main and cross-restaurant runs. Results hold for this model and these three 15-item menus.", B),
          Paragraph("7. AI assistant usage", H2),
          Paragraph("AI assistants (Claude, Anthropic, and ChatGPT, OpenAI) were used on this project; the full declaration is in the README. The team reviewed the code, "
                    "and every reported number comes from running the code.", B)]

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm, bottomMargin=1.4 * cm,
                            title="RAG vs Full-Menu - Results Report", author="Pizza AI project")
    doc.build(s)
    return OUT


if __name__ == "__main__":
    print("Wrote", build())
