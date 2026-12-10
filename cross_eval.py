"""Cross-restaurant experiment: RAG vs Full-Menu when the question does NOT name a restaurant.

Self-contained and additive: it only IMPORTS from evaluation.py / src/, it changes nothing there.
Questions: tests/cross_tests.json (handwritten expected answers, facts verified against
data/restaurants.json by tests/test_cross_eval.py).

  python cross_eval.py --run --repeats 3 --top-k 5     # needs GOOGLE_API_KEY
  python cross_eval.py --report                         # recompute from results/cross_raw.jsonl
Outputs: results/cross_raw.jsonl, cross_results.csv, cross_summary.json, cross_failures.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import evaluation as ev  # noqa: E402
from src.price_check import allowed_prices, extract_prices  # noqa: E402

TESTS_PATH = ROOT / "tests" / "cross_tests.json"
RESULTS = ROOT / "results"
RAW = RESULTS / "cross_raw.jsonl"
SYSTEMS = ("rag", "full_menu")


def load_cross_tests() -> list[dict]:
    return json.load(open(TESTS_PATH, encoding="utf-8"))


def _doc_label(doc: dict) -> str:
    if doc["type"] == "general":
        return f"{doc['restaurant_id']}:general"
    m = re.search(r"Pizza:\s*(.+)", doc["text"])
    return f"{doc['restaurant_id']}:{m.group(1).strip() if m else '?'}"


def retrieve_all(question: str, top_k: int) -> list[dict]:
    """Same retrieval as src.rag.retrieve_documents, but over the documents of ALL restaurants."""
    from src import rag
    docs, emb, model = rag.build_documents(), rag.get_document_embeddings(), rag.get_embedding_model()
    q = model.encode([question], convert_to_numpy=True, normalize_embeddings=True)[0]
    scores = emb @ q
    best = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)[:top_k]
    results = [{**docs[i], "score": float(scores[i])} for i in best]
    if not any(r["type"] == "general" for r in results):          # same rule as the original pipeline
        gi = max((i for i, d in enumerate(docs) if d["type"] == "general"), key=lambda i: scores[i])
        results.append({**docs[gi], "score": float(scores[gi])})
    return results


def run_rag_cross(question: str, top_k: int = 5) -> dict:
    from src.rag import build_rag_prompt, generate_text, normalize_question
    t0 = time.perf_counter()
    docs = retrieve_all(normalize_question(question), top_k)
    prompt = build_rag_prompt(question, docs)
    answer = generate_text(prompt)
    return {"answer": answer, "latency_s": time.perf_counter() - t0, "prompt_chars": len(prompt),
            "retrieved": [_doc_label(d) for d in docs]}


def run_full_cross(question: str) -> dict:
    from src.full_menu import ANSWER_RULES, build_full_menu_context
    from src.rag import generate_text, load_restaurants
    t0 = time.perf_counter()
    context = "\n\n".join(build_full_menu_context(rid) for rid in load_restaurants())
    prompt = f"""
You are a helpful multilingual pizza ordering assistant.

Answer using ONLY the information in the context.

{ANSWER_RULES}

CONTEXT:
{context}

CUSTOMER QUESTION:
{question}

ANSWER:
"""
    answer = generate_text(prompt)
    return {"answer": answer, "latency_s": time.perf_counter() - t0, "prompt_chars": len(prompt)}


def _all_restaurants_view(R: dict) -> dict:
    """A fake 'restaurant' whose allowed prices are the union over the three restaurants."""
    union = set().union(*(allowed_prices(r) for r in R.values()))
    return {"items": [{"sizes": {str(p): p for p in union}}], "delivery_zones": {}, "promotion": ""}


def score_answer(spec: dict, answer: str, R: dict | None = None) -> dict:
    R = R or ev.load_restaurant_data()
    res = ev.evaluate_answer(spec, answer, _all_restaurants_view(R))
    prices = extract_prices(answer)
    for p in spec["checks"].get("prices_all", []):
        if p not in prices:
            res["failed_checks"].append(f"missing_price:{p}")
    res["correct"] = not res["failed_checks"]
    return res


def _load_raw() -> dict:
    out = {}
    if RAW.exists():
        for line in open(RAW, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                out[(r["system"], r["id"], r["rep"])] = r
    return out


def run(repeats: int, top_k: int, sleep_s: float, limit: int | None) -> dict:
    RESULTS.mkdir(exist_ok=True)
    tests = load_cross_tests()[:limit] if limit else load_cross_tests()
    done, stats = _load_raw(), {"calls": 0, "errors": 0}
    for rep in range(1, repeats + 1):
        for spec in tests:
            for system in SYSTEMS:
                key = (system, spec["id"], rep)
                if key in done and not done[key].get("error"):
                    continue
                rec = {"system": system, "id": spec["id"], "rep": rep, "top_k": top_k,
                       "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}
                try:
                    rec.update(run_rag_cross(spec["question"], top_k) if system == "rag" else run_full_cross(spec["question"]))
                except Exception as error:  # noqa: BLE001
                    rec["error"] = f"{type(error).__name__}: {error}"
                    stats["errors"] += 1
                stats["calls"] += 1
                with open(RAW, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"[{system:9s}] {spec['id']} rep{rep} {'ERROR' if rec.get('error') else 'ok'}")
                time.sleep(sleep_s)
    return stats


def report() -> dict:
    import pandas as pd
    R, raw, rows = ev.load_restaurant_data(), _load_raw(), []
    for spec in load_cross_tests():
        for (system, qid, rep), rec in sorted(raw.items(), key=lambda kv: kv[0][2]):
            if qid != spec["id"]:
                continue
            row = {"id": qid, "language": spec["language"], "system": system, "rep": rep, "question": spec["question"],
                   "answer": rec.get("answer"), "error": rec.get("error"), "latency_s": rec.get("latency_s"),
                   "prompt_chars": rec.get("prompt_chars")}
            if rec.get("error") or rec.get("answer") is None:
                row.update(correct=False, failed_checks=["api_error"], invented_prices=[])
            else:
                row.update(score_answer(spec, rec["answer"], R))
            if system == "rag":
                got = set(rec.get("retrieved") or [])
                row["retrieved"] = sorted(got)
                row["retrieval_hit"] = all(n in got for n in spec["needed_docs"])
            else:
                row["retrieved"], row["retrieval_hit"] = None, None
            row["n_invented"] = len(row["invented_prices"])
            rows.append(row)
    df = pd.DataFrame(rows)
    if df.empty:
        print("No results yet. Run: python cross_eval.py --run")
        return {}
    df.to_csv(RESULTS / "cross_results.csv", index=False, encoding="utf-8-sig")
    summary: dict = {"n_questions": len(load_cross_tests()), "systems": {}, "by_language": {}, "by_question": {}}
    for system, g_all in df.groupby("system"):
        g = g_all[g_all["error"].isna()]          # API errors (503, timeouts) are NOT wrong answers: excluded from accuracy
        n_err = int(g_all["error"].notna().sum())
        entry = {"runs_total": int(len(g_all)), "api_errors": n_err, "runs_scored": int(len(g))}
        if len(g):
            entry.update(accuracy_pct=round(100 * g["correct"].mean(), 1),
                         invented_prices_total=int(g["n_invented"].sum()),
                         mean_prompt_chars=int(g["prompt_chars"].mean()), mean_latency_s=round(float(g["latency_s"].mean()), 2))
            if system == "rag":
                entry["retrieval_hit_pct"] = round(100 * g["retrieval_hit"].astype(float).mean(), 1)
            summary["by_language"][system] = {k: round(100 * v, 1) for k, v in g.groupby("language")["correct"].mean().items()}
            summary["by_question"][system] = {k: round(100 * v, 1) for k, v in g.groupby("id")["correct"].mean().items()}
        summary["systems"][system] = entry
    if any(v["api_errors"] for v in summary["systems"].values()):
        print("WARNING: some runs failed with API errors. Re-run `python cross_eval.py --run` until api_errors is 0.")
    json.dump(summary, open(RESULTS / "cross_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    bad = df[df["error"].isna() & ~df["correct"]]
    lines = ["# Cross-restaurant failures (real outputs of results/cross_raw.jsonl)\n"]
    lines += [f"_No failures recorded._\n"] if bad.empty else []
    for _, r in bad.head(12).iterrows():
        lines += [f"## {r['id']} - {r['system']} (rep {r['rep']})", f"**Question:** {r['question']}",
                  f"**Failed checks:** {r['failed_checks']}", f"**Retrieved:** {r['retrieved']}",
                  f"**Answer:** {r['answer']}\n"]
    (RESULTS / "cross_failures.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--sleep", type=float, default=4.0)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    if a.run:
        print(run(a.repeats, a.top_k, a.sleep, a.limit))
    report() if (a.report or a.run) else ap.print_help()


if __name__ == "__main__":
    main()
