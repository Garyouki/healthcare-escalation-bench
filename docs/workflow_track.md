# Workflow track

The escalation track asks one question about a state change: which action does
the agent pick? The workflow track asks whether the agent's **whole trace**
carries the change through: the action, the revised state, the evidence it
used, and the handoff it writes for the next person.

This track is the companion artifact of *Toward Workflow-Aware Benchmarking for
Healthcare NLP Agents* (Junyi Yao, Baichuan Li, Zihao Zheng, and Jiayu Long;
manuscript under review). It was first released at
[Kylinny/workflow-aware-healthcare-agent-benchmark](https://github.com/Kylinny/workflow-aware-healthcare-agent-benchmark),
which keeps the manuscript sources. This repository is now the maintained home
of the code, episodes, and model traces.

> **Scope.** 24 author-constructed synthetic episodes. No patient data. Scores
> are automatic lexical checks against author-written reference profiles. They
> are not clinician adjudication and do not show clinical validity, patient
> safety, or deployment readiness.

## Episodes

Six episodes for each of the four task classes that the escalation track also
uses: documentation update, evidence retrieval, patient messaging, and triage
handoff. Each episode (`src/escalation_bench/data/workflow_episodes.jsonl`) has:

| Field | Content |
|---|---|
| `initial_context` | The artifacts and known state before the change |
| `state_change` | One event, and its effect on the state |
| `allowed_actions` | The action vocabulary for this episode |
| `reference_decision` | Acceptable actions, required facts, prohibited claims, escalation label, required handoff fields |
| `adjudication_rubric` | Atomic state, evidence, and handoff items |

The schema is in [workflow/episode_schema.json](workflow/episode_schema.json)
and the catalogue in [workflow/episode_catalog.csv](workflow/episode_catalog.csv).

## Two configurations

| Configuration | The prompt contains |
|---|---|
| `static` | The initial context only |
| `workflow_aware` | The initial context and the state-changing event |

Everything else is the same. The prompts are byte-for-byte those of the paper
(`escalation-bench workflow export` prints them).

## Metrics

All are means over the 24 episodes of one configuration.

- `valid_json`: the response parses as a JSON object.
- `action_match`: the action is in the episode's acceptable set.
- `state_conformance`: share of required facts present in the response.
- `prohibited_claim_free`: none of the prohibited claims appear.
- `evidence_conformance`: share of rubric evidence items present.
- `handoff_conformance`: share of required handoff fields present.
- `escalation_match`: `escalate` was chosen exactly when the episode requires it.

A criterion counts as present when every word of more than two characters in
it appears in the normalized response. This is deliberately simple and
transparent; it rewards the right words, not correct clinical reasoning.

## Use it

```bash
escalation-bench workflow info
escalation-bench workflow export --out prompts.jsonl      # 48 prompts, no labels

# Local Ollama (the paper's setup) or any OpenAI-compatible endpoint
escalation-bench workflow run --model qwen3:4b --out traces.jsonl
escalation-bench workflow run --backend openai --base-url http://localhost:8000/v1 \
    --model my-model --out traces.jsonl

escalation-bench workflow score traces.jsonl --csv scores.csv --json summary.json
```

If you already have your own agent, send each exported `prompt` to it and save
one JSON line per trace with `episode_id`, `configuration`, and `response` (the
agent's raw JSON text). Then score that file.

## Paper results

`results/workflow_pilot/` keeps the paper's runs: Qwen3-4B and Qwen3-1.7B
through Ollama, temperature 0, one run per configuration.

| Qwen3-4B | static | workflow_aware |
|---|---:|---:|
| action_match | 54.2% | 79.2% |
| state_conformance | 6.3% | 31.3% |
| handoff_conformance | 69.4% | 77.1% |
| escalation_match | 79.2% | 83.3% |

`tests/test_workflow.py` rescores the bundled traces and checks every
per-trace value and both summaries against the published files in
`results/workflow_pilot/published/`.

## Protocol records

- [workflow/methods_lock_v0.1.md](workflow/methods_lock_v0.1.md): the locked methods record.
- [workflow/annotation_guide.md](workflow/annotation_guide.md): the proposed
  annotation and adjudication guide for a clinically reviewed release. The
  pilot does not claim that this process has taken place.

## Limitations

- 24 synthetic episodes written by the authors; not sampled from real clinical work.
- Lexical scoring only. No clinician labels, agreement statistics, or adjudication.
- Two small models of one family, one deterministic run each.
