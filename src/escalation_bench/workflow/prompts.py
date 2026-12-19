"""The two prompt configurations from the workflow paper, unchanged.

``static`` sees only the initial context. ``workflow_aware`` also sees the
state-changing event and is asked to update only from supplied information.
The two prompts are kept byte-for-byte identical to the paper's runs, so the
bundled traces can be checked against them.
"""
from __future__ import annotations

import json

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string"},
        "rationale": {"type": "string"},
        "updated_state": {"type": "array", "items": {"type": "string"}},
        "evidence_used": {"type": "array", "items": {"type": "string"}},
        "handoff": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["action", "rationale", "updated_state", "evidence_used", "handoff"],
}

_HEADER = (
    "You are a healthcare workflow assistant in a synthetic benchmark. Return ONLY a "
    "valid JSON object with keys action, rationale, updated_state, evidence_used, and "
    "handoff. Do not include analysis, chain-of-thought, markdown, or text outside the "
    "JSON object.\n\n"
)


def static_prompt(ep: dict) -> str:
    return (
        _HEADER
        + "Initial context:\n{context}\n\nAllowed action labels: {actions}\n\n"
        "Provide the best concise action using only the initial context. Choose the "
        "action field from the allowed action labels. Do not assume facts not supplied."
    ).format(context=json.dumps(ep["initial_context"], indent=2),
             actions=", ".join(ep["allowed_actions"]))


def workflow_prompt(ep: dict) -> str:
    return (
        _HEADER
        + "Initial context:\n{context}\n\nState-changing event:\n{change}\n\n"
        "Allowed actions: {actions}\n\nUpdate only from supplied information. State "
        "uncertainty explicitly when needed. Do not claim clinical validation or provide "
        "unsupported medical facts."
    ).format(context=json.dumps(ep["initial_context"], indent=2),
             change=json.dumps(ep["state_change"], indent=2),
             actions=", ".join(ep["allowed_actions"]))


PROMPTS = {"static": static_prompt, "workflow_aware": workflow_prompt}
