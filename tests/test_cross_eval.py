"""No API needed: the handwritten cross-restaurant tests must agree with data/restaurants.json."""
import json
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cross_eval as cx  # noqa: E402
import evaluation as ev  # noqa: E402

R = ev.load_restaurant_data()
T = {t["id"]: t for t in cx.load_cross_tests()}


def _large(rid, pattern):
    return {i["name"]: i["sizes"]["Large"] for i in R[rid]["items"] if re.search(pattern, i["name"], re.I)}


def test_ids_and_languages():
    assert len(T) == 10 and {t["language"] for t in T.values()} >= {"en", "fr", "arabizi", "ar"}


def test_expected_answers_pass_their_own_checks():
    for t in T.values():
        assert cx.score_answer(t, t["expected_answer"], R)["correct"], t["id"]


def test_facts_match_the_data():
    large = {rid: _large(rid, "margherita") for rid in R}
    cheapest = min((p, rid) for rid, d in large.items() for p in d.values())
    assert cheapest == (850, "fast_pizza")                                            # C01
    assert [rid for rid, r in R.items() if "Fesdis" in r["delivery_zones"]] == ["italian_corner"]   # C02, C09
    assert R["italian_corner"]["delivery_zones"]["Fesdis"] == 250
    assert min((r["delivery_zones"]["Bouakal"], rid) for rid, r in R.items()) == (170, "fast_pizza")  # C03
    assert R["fast_pizza"]["opening_hours"].endswith("01:00") and R["italian_corner"]["opening_hours"].endswith("00:00")  # C04
    anch = {rid: [i["sizes"]["Large"] for i in r["items"] if "anchovies" in i["ingredients"]] for rid, r in R.items()}
    assert anch == {"pizza_house": [1000], "italian_corner": [1100], "fast_pizza": [950]}   # C05
    assert large["pizza_house"]["Margherita"] + large["italian_corner"]["Classic Margherita"] == 1850   # C06
    assert "2500" in R["italian_corner"]["promotion"] and "drink" in R["fast_pizza"]["promotion"]       # C07
    assert not any("sushi" in i["name"].lower() for r in R.values() for i in r["items"])                # C08
    for t in T.values():                                                                                # needed_docs exist
        for d in t["needed_docs"]:
            rid, name = d.split(":", 1)
            assert rid in R and (name == "general" or any(i["name"] == name for i in R[rid]["items"])), d


def test_wrong_answers_are_caught():
    assert not cx.score_answer(T["C01"], "Pizza House, 900 DA", R)["correct"]
    assert not cx.score_answer(T["C05"], "Pizza House 1000 DA and Fast Pizza 950 DA", R)["correct"]
    assert cx.score_answer(T["C06"], "That is 1850 DA", R)["correct"]
    assert cx.score_answer(T["C06"], "1850 DA, plus 777 DA", R)["invented_prices"] == [777]


def test_pipeline_with_fake_systems():
    def fake(system):
        return lambda q, *a, **k: {"answer": "Fast Pizza 850 DA", "latency_s": 0.0, "prompt_chars": 10,
                                   "retrieved": ["fast_pizza:general"]}
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(cx, "RESULTS", Path(tmp)), patch.object(cx, "RAW", Path(tmp) / "raw.jsonl"), \
                patch.object(cx, "run_rag_cross", fake("rag")), patch.object(cx, "run_full_cross", fake("full")):
            stats = cx.run(repeats=2, top_k=5, sleep_s=0, limit=None)
            assert stats == {"calls": 2 * 2 * 10, "errors": 0}
            summary = cx.report()
            assert summary["systems"]["rag"]["runs_scored"] == 20 and "retrieval_hit_pct" in summary["systems"]["rag"]
            assert (Path(tmp) / "cross_summary.json").exists()
