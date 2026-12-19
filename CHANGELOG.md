# Changelog

## Unreleased

- New **workflow track** (`escalation-bench workflow info|export|run|score`):
  the 24 synthetic episodes, prompts, and lexical conformance scorer from
  *Toward Workflow-Aware Benchmarking for Healthcare NLP Agents*, merged from
  [Kylinny/workflow-aware-healthcare-agent-benchmark](https://github.com/Kylinny/workflow-aware-healthcare-agent-benchmark).
  Adds an OpenAI-compatible backend alongside Ollama.
- `results/workflow_pilot/`: the paper's 96 Qwen3-4B and Qwen3-1.7B traces;
  tests rescore them against the published per-trace and summary values.
- Docs: `docs/workflow_track.md` and the protocol records in `docs/workflow/`.

## 0.1.1

- Add Zenodo metadata so each release is archived with a citable DOI.
- Inspect AI task: `src/escalation_bench/inspect_task.py` (`pip install -e ".[inspect]"`), with a log exporter for the package scorer.

## 0.1.0

First public release of the benchmark artifact.

- Dataset identical to the paper (SHA-256 `c705eab4…`): 400 episodes from 40 seeds.
- `escalation-bench` command: `info`, `export`, `prompt`, `run`, `score`, `verify-data`.
- Dependency-free scorer that reproduces the paper's main-table values.
- Markdown audit reports with seed-bootstrap confidence intervals.
- Paper reproduction scripts in `reproduce/` and the five models' raw outputs in `results/`.
