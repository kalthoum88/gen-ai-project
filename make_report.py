"""Builds docs/results_report.pdf (two pages)  (NEW FILE - Task 5).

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
from evaluation import describe_results as discussion  # same text as the notebook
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


def build() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    summary = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else None
    dataset = json.loads((ROOT / "tests" / "eval_dataset.json").read_text(encoding="utf-8"))
    cats = {}
    for q in dataset:
        cats[q["category"]] = cats.get(q["category"], 0) + 1

    s = [Paragraph("RAG vs Full-Menu Prompting - Results Report", H1),
         Paragraph("Pizza AI multilingual ordering assistant - Generative AI university project", SMALL),
         Paragraph("1. Objective and methods", H2),
         Paragraph("The project answers menu questions with a <b>RAG</b> pipeline (multilingual sentence embeddings, top-3 retrieval, "
                   "Gemini). This work adds <b>Full-Menu prompting</b>: the complete menu of the selected restaurant is placed in the "
                   "prompt, with no retrieval. Both systems use the same restaurants.json, the same Gemini model, the same answer rules "
                   "and the same questions; only the context differs. Orders are extracted as JSON by both systems from identical "
                   "conversations.", B),
         Paragraph("2. Evaluation protocol", H2),
         Paragraph(f"<b>Dataset:</b> {len(dataset)} questions generated from restaurants.json ("
                   + ", ".join(f"{k}: {v}" for k, v in sorted(cats.items())) + "), including French, Arabic-script and Arabizi questions; "
                   "plus the team's order conversations (O03 and O05 excluded because their expected orders are invalid/ambiguous). "
                   "<b>Answer accuracy</b> = questions passing all deterministic checks / total (API errors count as wrong). "
                   "<b>Exact orders</b> = orders whose pizza names, sizes, quantities and removed ingredients all match. "
                   "<b>Invented prices</b> = prices in an answer that do not exist for that restaurant in restaurants.json "
                   "(derived totals of the question are allowed); target 0.", B),
         Paragraph("3. Results", H2)]

    if summary is None:
        s += [Paragraph("<b>PENDING - experiment not executed yet.</b> No Gemini API key was available when this report was generated, "
                        "so no result is shown and none has been invented. Run <font face='Courier'>python evaluation.py --run</font> "
                        "and then <font face='Courier'>python make_report.py</font> to regenerate this page with the real measurements.", PENDING)]
    else:
        r, f = summary["systems"].get("rag", {}), summary["systems"].get("full_menu", {})
        rows = [["Metric", "RAG", "Full-Menu"],
                ["Answer accuracy", _fmt(r, "accuracy_pct", " %"), _fmt(f, "accuracy_pct", " %")],
                ["Correct / total", f"{r.get('n_correct', '-')}/{r.get('n_questions', '-')}", f"{f.get('n_correct', '-')}/{f.get('n_questions', '-')}"],
                ["Exact orders", _fmt(r, "exact_order_pct", " %"), _fmt(f, "exact_order_pct", " %")],
                ["Name / size / qty / modif. accuracy",
                 " / ".join(_fmt(r, k) for k in ("name_acc_pct", "size_acc_pct", "quantity_acc_pct", "modification_acc_pct")),
                 " / ".join(_fmt(f, k) for k in ("name_acc_pct", "size_acc_pct", "quantity_acc_pct", "modification_acc_pct"))],
                ["Invented prices (target 0)", _fmt(r, "invented_prices_total"), _fmt(f, "invented_prices_total")],
                ["API errors", _fmt(r, "n_errors"), _fmt(f, "n_errors")],
                ["Mean latency / prompt size", f"{_fmt(r, 'mean_latency_s', ' s')} / {_fmt(r, 'mean_prompt_chars', ' ch')}",
                 f"{_fmt(f, 'mean_latency_s', ' s')} / {_fmt(f, 'mean_prompt_chars', ' ch')}"]]
        s += [_table(rows, [7 * cm, 5 * cm, 5 * cm]), Spacer(1, 4)]
        for fig, w in (("fig_overall_metrics.png", 16.5 * cm), ("fig_accuracy_by_category.png", 14 * cm)):
            path = ROOT / "results" / fig
            if path.exists():
                s.append(Image(str(path), width=w, height=w * (0.31 if "overall" in fig else 0.4)))
        s += [Paragraph("4. Discussion (computed from the measurements)", H2), Paragraph(discussion(summary), B)]

    # dataset table (real data from tests/eval_dataset.json)
    example = {}
    for q in dataset:
        example.setdefault(q["category"], q)
    rows = [["Category", "N", "Example question (restaurant)"]]
    for cat in sorted(cats):
        q = example[cat]
        rows.append([cat, str(cats[cat]), Paragraph(f"{q['question']} <i>({q['restaurant']})</i>", SMALL)])
    s += [Paragraph("Evaluation dataset", H2), _table(rows, [3.2 * cm, 1 * cm, 13 * cm]),
          Paragraph("Dataset issues found and handled (never silently edited): order test <b>O03</b> expects 'no onions' on Pizza House "
                    "<i>Chicken</i>, which has no onions; order test <b>O05</b> never states the Margherita size. Both are excluded from "
                    "scoring and reported. Expected answers for the 49 questions are derived from restaurants.json, and unit tests check "
                    "that every reference answer passes its own checks.", SMALL),
          Paragraph("Reproduction", H2),
          Paragraph("<font face='Courier'>pip install -r requirements.txt</font> &rarr; set GOOGLE_API_KEY &rarr; "
                    "<font face='Courier'>python evaluation.py --run</font> (about 186 Gemini calls) &rarr; "
                    "<font face='Courier'>python make_report.py</font>. Offline unit tests: <font face='Courier'>pytest tests -q</font>.", B),
          Paragraph("5. Failure analysis and limitations", H2),
          Paragraph("Real failure cases are listed in <font face='Courier'>failure_analysis.md</font> (generated from the executed run). "
                    "Limitations: one run per question (Gemini is stochastic), a 49-question dataset, rule-based answer checks, "
                    "a price detector that treats 1-2 digit numbers without currency as quantities, and RAG top-k fixed at 3 as in the "
                    "original project. Results apply to this model (gemini-3.1-flash-lite) and these three 15-item menus.", B),
          Paragraph("6. AI assistant usage declaration", H2),
          Paragraph("An AI assistant (Claude, Anthropic) helped to design and write the code, tests, notebook and documentation. "
                    "The student reviewed the code and is responsible for the submitted work. All reported numbers are produced by "
                    "running the code, never typed by hand.", B)]

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm, bottomMargin=1.4 * cm,
                            title="RAG vs Full-Menu - Results Report", author="Pizza AI project")
    doc.build(s)
    return OUT


if __name__ == "__main__":
    print("Wrote", build())
