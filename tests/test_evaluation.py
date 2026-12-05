"""Offline tests for evaluation.py (NEW). No API call, no embeddings."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import evaluation as ev

R = ev.load_restaurant_data()
DATASET = ev.build_eval_dataset()
BY_ID = {s["id"]: s for s in DATASET}


# ---------- dataset ----------
def test_dataset_size_ids_and_categories():
    assert len(DATASET) == 49
    assert len({s["id"] for s in DATASET}) == 49
    cats = {s["category"] for s in DATASET}
    assert {"price", "ingredient", "allergen", "general", "missing_item", "multilingual", "order_total"} <= cats
    assert {s["language"] for s in DATASET} >= {"en", "fr", "ar", "arabizi"}


def test_team_questions_are_kept_verbatim():
    team = json.load(open(ev.MENU_TESTS_PATH, encoding="utf-8"))
    for t in team:
        assert BY_ID[t["id"]]["question"] == t["question"]
        assert BY_ID[t["id"]]["expected_answer"] == t["expected_answer"]
        assert BY_ID[t["id"]]["restaurant"] == t["restaurant"]


def test_every_expected_answer_passes_its_own_checks():
    """Oracle test: the reference answer must be accepted by the checks (no false negatives)."""
    for s in DATASET:
        res = ev.evaluate_answer(s, s["expected_answer"], R[s["restaurant"]])
        assert res["correct"], (s["id"], res["failed_checks"])
        assert res["invented_prices"] == [], (s["id"], res["invented_prices"])


def test_wrong_price_is_rejected():
    assert not ev.evaluate_answer(BY_ID["M02"], "A Large Margherita costs 700 DA.")["correct"]


def test_missing_item_must_be_refused():
    assert not ev.evaluate_answer(BY_ID["X01"], "Yes, we have pasta.")["correct"]
    assert ev.evaluate_answer(BY_ID["X01"], "Sorry, we do not have sushi or pasta.")["correct"]


def test_time_matching_is_boundary_aware():
    assert not ev.evaluate_answer(BY_ID["M14"], "Open every day 11:00 - 00:00.")["correct"]


def test_invented_price_counted_even_when_answer_is_correct():
    res = ev.evaluate_answer(BY_ID["M02"], "A Large Margherita costs 900 DA (Medium: 777 DA).")
    assert res["correct"] and res["invented_prices"] == [777]


def test_derived_total_is_not_invented():
    res = ev.evaluate_answer(BY_ID["T01"], "900 + 1100 = 2000 DA in total.")
    assert res["correct"] and res["invented_prices"] == []


def test_all_menu_items_exist_for_targets():
    for s in DATASET:
        names = {i["name"] for i in R[s["restaurant"]]["items"]}
        assert set(s["target_items"]) <= names, s["id"]


# ---------- orders ----------
ORDER = {"restaurant": "pizza_house", "items": [
    {"name": "Margherita", "size": "Large", "quantity": 2, "remove_ingredients": ["basil"]}],
    "delivery_zone": "Bouakal", "phone": "0550000001"}
PRED = {"items": [{"name": "margherita", "size": "Large", "quantity": 2, "remove_ingredients": ["Basil"]}],
        "delivery_zone": "Bouakal", "phone": "0550 00 00 01"}


def test_exact_order_is_case_insensitive_on_names_but_strict_on_fields():
    assert ev.evaluate_order(ORDER, PRED, R["pizza_house"])["exact_items"]
    for field, value in [("size", "Small"), ("quantity", 1), ("remove_ingredients", [])]:
        bad = {**PRED, "items": [{**PRED["items"][0], field: value}]}
        res = ev.evaluate_order(ORDER, bad, R["pizza_house"])
        assert not res["exact_items"]


def test_extra_or_missing_items_break_exactness():
    extra = {**PRED, "items": PRED["items"] + [{"name": "Tuna", "size": "Large", "quantity": 1, "remove_ingredients": []}]}
    assert not ev.evaluate_order(ORDER, extra, R["pizza_house"])["exact_items"]
    assert not ev.evaluate_order(ORDER, {"items": []}, R["pizza_house"])["exact_items"]
    assert not ev.evaluate_order(ORDER, None)["exact_items"]


def test_invalid_item_name_counted():
    bad = {**PRED, "items": [{**PRED["items"][0], "name": "Pepperoni Supreme"}]}
    assert ev.evaluate_order(ORDER, bad, R["pizza_house"])["invalid_item_names"] == 1


def test_parse_order_json_handles_fences():
    assert ev.parse_order_json('```json\n{"items": []}\n```') == {"items": []}
    try:
        ev.parse_order_json("no json here")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_known_order_test_issues_are_detected_and_excluded():
    problems = ev.validate_order_tests(json.load(open(ev.ORDER_TESTS_PATH, encoding="utf-8")), R)
    assert "O03" in problems
    usable, excluded = ev.load_order_tests()
    assert set(excluded) == {"O03", "O05"} and len(usable) == 13
    assert len(ev.load_order_tests(exclude_known_issues=False)[0]) == 15


# ---------- full pipeline with FAKE systems (checks the plumbing, not the LLMs) ----------
def _fake_qa(system):
    def run(question, rid, *a):
        spec = next(s for s in DATASET if s["question"] == question and s["restaurant"] == rid)
        answer = spec["expected_answer"]
        if system == "rag" and spec["id"] == "M02":
            answer = "A Large Margherita costs 777 DA."          # a deliberate fake failure
        return {"answer": answer, "latency_s": 0.1, "prompt_chars": 100,
                "retrieved_pizzas": spec["target_items"]}
    return run


def _fake_order(conversation, rid, *a):
    t = next(t for t in json.load(open(ev.ORDER_TESTS_PATH, encoding="utf-8")) if t["conversation"] == conversation)
    return {"raw": json.dumps(t["expected_order"]), "latency_s": 0.1, "prompt_chars": 100, "retrieved_pizzas": []}


def test_full_pipeline_with_fake_systems():
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(ev, "RESULTS_DIR", Path(tmp)), patch.object(ev, "RAW_PATH", Path(tmp) / "raw.jsonl"), \
                patch.object(ev, "run_rag_question", _fake_qa("rag")), \
                patch.object(ev, "run_full_menu_question", _fake_qa("full")), \
                patch.object(ev, "run_rag_order", _fake_order), patch.object(ev, "run_full_menu_order", _fake_order):
            stats = ev.run_experiment(sleep_s=0, verbose=False)
            assert stats["errors"] == 0 and stats["calls"] == 2 * 49 + 2 * 13
            assert ev.run_experiment(sleep_s=0, verbose=False)["calls"] == 0        # resume skips finished work
            qa, orders = ev.score_results()
            summary = ev.summarize(qa, orders)
            rag, full = summary["systems"]["rag"], summary["systems"]["full_menu"]
            assert full["accuracy_pct"] == 100.0 and rag["n_correct"] == 48
            assert rag["invented_prices_total"] == 1 and full["invented_prices_total"] == 0
            assert rag["exact_order_pct"] == 100.0 and full["modification_acc_pct"] == 100.0
            wide = ev.wide_qa_table(qa)
            assert len(wide) == 49 and {"rag_answer", "full_menu_answer", "rag_correct"} <= set(wide.columns)
            table = ev.comparison_table(summary)
            assert "Invented prices (count, target 0)" in table.index
            ev.save_outputs(qa, orders, summary)
            assert (Path(tmp) / "results.csv").exists() and (Path(tmp) / "summary.json").exists()
            failures = ev.select_failures(qa, orders)
            assert len(failures) == 1 and failures[0]["id"] == "M02" and failures[0]["system"] == "rag"
            md = Path(tmp) / "fa.md"
            ev.write_failure_analysis(qa, orders, md)
            text = md.read_text(encoding="utf-8")
            assert "777" in text and "Only 1 failure" in text


def test_api_errors_are_recorded_and_retried():
    def boom(*a, **k):
        raise RuntimeError("429 quota")
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(ev, "RESULTS_DIR", Path(tmp)), patch.object(ev, "RAW_PATH", Path(tmp) / "raw.jsonl"), \
                patch.object(ev, "run_rag_question", boom), patch.object(ev, "run_full_menu_question", boom):
            stats = ev.run_experiment(limit=2, sleep_s=0, include_orders=False, verbose=False)
            assert stats["errors"] == 4
            qa, _ = ev.score_results()
            assert not qa["correct"].any() and qa["error"].notna().all()
            assert ev.run_experiment(limit=2, sleep_s=0, include_orders=False, verbose=False)["calls"] == 4   # retried
