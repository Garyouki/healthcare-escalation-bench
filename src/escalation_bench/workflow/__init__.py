"""Workflow track: episode-level conformance of healthcare agents after a state change.

This track is the companion artifact of *Toward Workflow-Aware Benchmarking for
Healthcare NLP Agents* (Yao, Li, Zheng, and Long). Each of the 24 synthetic
episodes gives an agent an initial context and one state-changing event. The
agent returns a structured trace (action, updated state, evidence used, and
handoff fields). The trace is scored against the episode's reference decision
profile with pre-specified lexical checks.

The escalation track (the rest of this package) asks *which action* an agent
picks when workflow state changes. The workflow track asks whether the agent's
*whole trace* carries the change through: the revised state, the evidence, and
the handoff.

The automatic scores are lexical conformance checks. They are not clinician
adjudication and must not be read as clinical validation.
"""

from .episodes import TASK_CLASSES, load_workflow_episodes  # noqa: F401
from .scoring import CONFIGURATIONS, METRICS, score_traces, summarize  # noqa: F401

__all__ = ["TASK_CLASSES", "CONFIGURATIONS", "METRICS", "load_workflow_episodes",
           "score_traces", "summarize"]
