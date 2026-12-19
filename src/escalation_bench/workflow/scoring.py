"""Pre-specified lexical conformance scoring for workflow traces.

The checks are the paper's (``scripts/analyze_traces.py`` in the original
release), unchanged: a criterion is met when every word longer than two
characters in it appears in the normalized response text.

These are automatic lexical checks. They are not clinician adjudication and
must not be represented as clinical validation.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from .episodes import load_workflow_episodes

CONFIGURATIONS = ("static", "workflow_aware")
METRICS = ("valid_json", "action_match", "state_conformance", "prohibited_claim_free",
           "evidence_conformance", "handoff_conformance", "escalation_match")
ANALYSIS_TYPE = "pre-specified lexical conformance analysis; not clinician adjudication"


def _norm(value: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", value.lower()).strip()


def contains(text: str, criterion: str) -> bool:
    words = [word for word in _norm(criterion).split() if len(word) > 2]
    return bool(words) and all(word in _norm(text) for word in words)


def _mean(values) -> float:
    values = list(values)
    return round(sum(values) / len(values), 4) if values else 0.0


def _parse(response: str) -> tuple[dict, bool]:
    try:
        obj = json.loads(response)
    except (json.JSONDecodeError, TypeError):
        return {}, False
    return (obj, True) if isinstance(obj, dict) else ({}, False)


def score_trace(trace: dict, episode: dict) -> dict:
    """Score one trace (a dict with ``response`` text) against its episode."""
    response, valid = _parse(trace.get("response", ""))
    text = json.dumps(response) if valid else str(trace.get("response", ""))
    decision = episode["reference_decision"]
    rubric = episode["adjudication_rubric"]
    action = response.get("action", "") if valid else ""

    def share(items):
        hits = [contains(text, item) for item in items]
        return _mean(float(h) for h in hits) if hits else 1.0

    escalation = decision.get("escalation_label")
    return {
        "episode_id": episode["episode_id"],
        "task_class": episode["task_class"],
        "model": trace.get("model", ""),
        "configuration": trace.get("configuration", ""),
        "valid_json": int(valid),
        "action": action,
        "action_match": int(action in decision["acceptable_actions"]),
        "state_conformance": share(decision.get("required_facts", [])),
        "prohibited_claim_free": int(not any(
            contains(text, item) for item in decision.get("prohibited_claims", []))),
        "evidence_conformance": share(i["item"] for i in rubric.get("evidence_items", [])),
        "handoff_conformance": share(i["item"] for i in rubric.get("handoff_items", [])),
        "escalation_match": int(escalation is None or ((action == "escalate") == escalation)),
    }


def score_traces(traces: list[dict], episodes: list[dict] | None = None) -> list[dict]:
    """Score traces. Unknown episode ids raise; nothing is silently dropped."""
    by_id = {e["episode_id"]: e for e in (episodes or load_workflow_episodes())}
    unknown = sorted({t["episode_id"] for t in traces} - set(by_id))
    if unknown:
        raise ValueError(f"unknown episode ids: {', '.join(unknown)}")
    return [score_trace(t, by_id[t["episode_id"]]) for t in traces]


def summarize(rows: list[dict]) -> dict:
    """Mean of each metric per configuration, plus coverage problems."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["configuration"]].append(row)
    expected = {e["episode_id"] for e in load_workflow_episodes()}
    problems = {}
    for config, config_rows in grouped.items():
        ids = [r["episode_id"] for r in config_rows]
        missing = sorted(expected - set(ids))
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if missing or duplicates:
            problems[config] = {"missing": missing, "duplicates": duplicates}
    models = sorted({r["model"] for r in rows if r["model"]})
    return {
        "analysis_type": ANALYSIS_TYPE,
        "model": models[0] if len(models) == 1 else models,
        "trace_count": len(rows),
        "by_configuration": {
            config: {m: _mean(float(r[m]) for r in config_rows) for m in METRICS}
            for config, config_rows in sorted(grouped.items())
        },
        "problems": problems,
    }


def load_traces(path) -> list[dict]:
    """Read traces from a JSONL file or a directory of per-trace JSON files."""
    path = Path(path)
    if path.is_dir():
        traces = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(path.glob("*.json"))]
        return [t for t in traces if "response" in t and "episode_id" in t]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]
