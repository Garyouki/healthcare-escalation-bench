"""Load the workflow track's 24 synthetic episodes."""
from __future__ import annotations

import hashlib
import json
from importlib import resources

TASK_CLASSES = ("documentation_update", "evidence_retrieval", "patient_messaging",
                "triage_handoff")


def episodes_path():
    return resources.files("escalation_bench") / "data" / "workflow_episodes.jsonl"


def load_workflow_episodes(task_class: str | None = None) -> list[dict]:
    """Return the episodes in id order, optionally for one task class."""
    text = episodes_path().read_text(encoding="utf-8")
    episodes = [json.loads(line) for line in text.splitlines() if line.strip()]
    if task_class is not None:
        if task_class not in TASK_CLASSES:
            raise ValueError(f"task_class must be one of {TASK_CLASSES}")
        episodes = [e for e in episodes if e["task_class"] == task_class]
    return episodes


def dataset_sha256() -> str:
    return hashlib.sha256(episodes_path().read_bytes()).hexdigest()
