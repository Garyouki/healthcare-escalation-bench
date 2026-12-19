"""Workflow track: data, prompts, scoring, runner, and the paper's numbers."""
import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from escalation_bench.cli import main
from escalation_bench.workflow import TASK_CLASSES, load_workflow_episodes
from escalation_bench.workflow import runner as wrunner
from escalation_bench.workflow.prompts import PROMPTS
from escalation_bench.workflow.scoring import (contains, load_traces, score_traces,
                                               summarize)

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "results" / "workflow_pilot"
RUNS = {"qwen3_4b": "conformance_summary.json",
        "qwen3_1.7b": "qwen3_1_7b_conformance_summary.json"}
CSVS = {"qwen3_4b": "trace_conformance.csv",
        "qwen3_1.7b": "qwen3_1_7b_trace_conformance.csv"}


def test_episode_inventory():
    eps = load_workflow_episodes()
    assert len(eps) == 24 and len({e["episode_id"] for e in eps}) == 24
    assert Counter(e["task_class"] for e in eps) == {t: 6 for t in TASK_CLASSES}
    for e in eps:
        assert set(e["reference_decision"]["acceptable_actions"]) <= set(e["allowed_actions"])
    assert len(load_workflow_episodes("triage_handoff")) == 6
    with pytest.raises(ValueError):
        load_workflow_episodes("surgery")


def test_lexical_matcher():
    assert contains('{"handoff": ["Urgency: high"]}', "urgency")
    assert contains("The NEW finding was retained.", "new finding")
    assert not contains("new result", "new finding")
    assert not contains("anything", "an")  # no word longer than two characters


@pytest.mark.parametrize("model", sorted(RUNS))
def test_prompts_match_bundled_traces(model):
    eps = {e["episode_id"]: e for e in load_workflow_episodes()}
    for t in load_traces(PILOT / "raw" / f"{model}.jsonl"):
        assert PROMPTS[t["configuration"]](eps[t["episode_id"]]) == t["prompt"]


@pytest.mark.parametrize("model", sorted(RUNS))
def test_reproduces_published_summary(model):
    traces = load_traces(PILOT / "raw" / f"{model}.jsonl")
    assert len(traces) == 48
    summary = summarize(score_traces(traces))
    published = json.loads((PILOT / "published" / RUNS[model]).read_text())
    assert summary["by_configuration"] == published["by_configuration"]
    assert summary["problems"] == {}


@pytest.mark.parametrize("model", sorted(RUNS))
def test_reproduces_published_trace_scores(model):
    rows = score_traces(load_traces(PILOT / "raw" / f"{model}.jsonl"))
    with open(PILOT / "published" / CSVS[model], newline="") as f:
        published = list(csv.DictReader(f))
    key = lambda r: (r["episode_id"], r["configuration"])
    ours = {key(r): r for r in rows}
    assert len(ours) == len(published) == 48
    for p in published:
        r = ours[key(p)]
        for k, v in p.items():
            assert str(r[k]) == v, (key(p), k)


def test_headline_numbers_in_paper():
    """Qwen3-4B: action match 79.2% vs 54.2%, state conformance 31.3% vs 6.3%."""
    from decimal import ROUND_HALF_UP, Decimal

    def pct(x):  # the paper rounds half up (0.3125 -> 31.3%)
        return float(Decimal(str(x * 100)).quantize(Decimal("0.1"), ROUND_HALF_UP))

    s = summarize(score_traces(load_traces(PILOT / "raw" / "qwen3_4b.jsonl")))
    wa, st = s["by_configuration"]["workflow_aware"], s["by_configuration"]["static"]
    assert (pct(wa["action_match"]), pct(st["action_match"])) == (79.2, 54.2)
    assert (pct(wa["state_conformance"]), pct(st["state_conformance"])) == (31.3, 6.3)


def test_unknown_ids_raise():
    with pytest.raises(ValueError):
        score_traces([{"episode_id": "XYZ-99", "configuration": "static", "response": "{}"}])


def test_missing_episodes_reported():
    s = summarize(score_traces([{"episode_id": "TRI-02", "configuration": "static",
                                 "response": '{"action": "escalate"}'}]))
    assert len(s["problems"]["static"]["missing"]) == 23


def test_runner_is_resumable_and_sends_no_labels(tmp_path, monkeypatch):
    seen = []

    def fake(model, prompt, base_url=None):
        seen.append(prompt)
        return json.dumps({"action": "escalate", "rationale": "", "updated_state": [],
                           "evidence_used": [], "handoff": []})

    monkeypatch.setattr(wrunner, "call_ollama", fake)
    out = tmp_path / "traces.jsonl"
    wrunner.run("fake", out, limit=3, log=lambda s: None)
    wrunner.run("fake", out, limit=3, log=lambda s: None)
    recs = load_traces(out)
    assert len(recs) == 6 and len(seen) == 6
    assert not any("reference_decision" in p or "acceptable_actions" in p for p in seen)
    assert summarize(score_traces(recs))["trace_count"] == 6


def test_cli(tmp_path, capsys):
    main(["workflow", "info"])
    assert "episodes: 24" in capsys.readouterr().out
    out = tmp_path / "prompts.jsonl"
    main(["workflow", "export", "--out", str(out)])
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    assert len(rows) == 48 and all("reference_decision" not in r for r in rows)
    summary = tmp_path / "s.json"
    main(["workflow", "score", str(PILOT / "raw" / "qwen3_4b.jsonl"), "--json", str(summary),
          "--csv", str(tmp_path / "s.csv")])
    assert json.loads(summary.read_text())["trace_count"] == 48
