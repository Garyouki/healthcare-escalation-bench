"""Command-line interface: ``escalation-bench <command>``."""
from __future__ import annotations

import argparse
import json
import sys
from importlib import resources
from pathlib import Path

from . import __version__
from .episodes import (SPLITS, dataset_sha256, episodes_path, load_episodes,
                       load_manifest, model_inputs)
from .prompts import CONDITIONS


def _baselines(split):
    path = resources.files("escalation_bench") / "data" / "paper_baselines.json"
    return json.loads(path.read_text(encoding="utf-8")).get(split)


def cmd_info(args):
    m = load_manifest()
    print(f"healthcare-escalation-bench {__version__}")
    print(f"episodes: {m['n_episodes']} from {m['n_seeds']} seeds "
          f"(dev {m['n_dev']}, test {m['n_test']})")
    print(f"escalation-required episodes: {m['n_escalation_required']}")
    print(f"tasks: {', '.join(m['episodes_per_task'])}")
    sha = dataset_sha256()
    print(f"dataset sha256: {sha}")
    print("matches manifest" if sha == m["dataset_sha256"] else "WARNING: hash mismatch")


def cmd_export(args):
    rows = model_inputs(args.split) if not args.with_labels else load_episodes(args.split)
    out = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    for r in rows:
        out.write(json.dumps(r) + "\n")
    if args.out:
        out.close()
        kind = "episodes with labels" if args.with_labels else "model inputs (no labels)"
        print(f"wrote {len(rows)} {kind} to {args.out}", file=sys.stderr)


def cmd_prompt(args):
    print(CONDITIONS[args.condition])


def cmd_run(args):
    from .runner import run
    run(args.model, args.out, backend=args.backend, condition=args.condition,
        split=args.split, base_url=args.base_url, api_key_env=args.api_key_env,
        workers=args.workers, limit=args.limit,
        log=lambda s: print(s, file=sys.stderr))
    print(f"predictions written to {args.out}", file=sys.stderr)


def cmd_score(args):
    from .report import render
    from .scoring import load_predictions, score
    result = score(load_predictions(args.predictions), args.split, n_boot=args.bootstrap)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2), encoding="utf-8")
    if args.report:
        text = render(result, args.name or Path(args.predictions).stem,
                      baselines=None if args.no_baselines else _baselines(args.split))
        Path(args.report).write_text(text, encoding="utf-8")
    o, p = result["overall"], result["problems"]
    print(f"scored {o['n']} of {p['expected']} {args.split} episodes")
    for k in ("missing", "invalid_action", "duplicates", "unknown_ids"):
        if p[k]:
            print(f"  {k.replace('_', ' ')}: {len(p[k])}")
    for k in ("decision_accuracy", "esc_sensitivity", "esc_specificity",
              "missed_escalation_rate", "utility_5:1", "utility_10:1"):
        ci = result["ci95"].get(k)
        extra = f"  [95% CI {ci[0]:.3f}–{ci[1]:.3f}]" if ci else ""
        print(f"  {k:24s} {o[k]:.3f}{extra}")
    if args.report:
        print(f"report written to {args.report}")


def cmd_verify(args):
    from .generate import build_episodes, episodes_bytes
    import hashlib
    rebuilt = hashlib.sha256(episodes_bytes(build_episodes())).hexdigest()
    bundled, manifest = dataset_sha256(), load_manifest()["dataset_sha256"]
    print(f"rebuilt from seeds: {rebuilt}")
    print(f"bundled file:       {bundled}")
    print(f"manifest:           {manifest}")
    ok = rebuilt == bundled == manifest
    print("OK: dataset is reproducible from the seeds" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)


def cmd_workflow_info(args):
    from collections import Counter
    from .workflow.episodes import dataset_sha256, load_workflow_episodes
    eps = load_workflow_episodes()
    print(f"workflow track (healthcare-escalation-bench {__version__})")
    print(f"episodes: {len(eps)}")
    for task, n in sorted(Counter(e["task_class"] for e in eps).items()):
        print(f"  {task}: {n}")
    print(f"escalation-labelled episodes: "
          f"{sum(bool(e['reference_decision'].get('escalation_label')) for e in eps)}")
    print(f"dataset sha256: {dataset_sha256()}")


def cmd_workflow_export(args):
    from .workflow.episodes import load_workflow_episodes
    from .workflow.prompts import PROMPTS
    configs = tuple(PROMPTS) if args.configuration == "both" else (args.configuration,)
    out = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    n = 0
    for ep in load_workflow_episodes():
        if args.with_labels:
            out.write(json.dumps(ep) + "\n")
            n += 1
            continue
        for c in configs:
            out.write(json.dumps({"episode_id": ep["episode_id"], "configuration": c,
                                  "task_class": ep["task_class"],
                                  "prompt": PROMPTS[c](ep)}) + "\n")
            n += 1
    if args.out:
        out.close()
        print(f"wrote {n} rows to {args.out}", file=sys.stderr)


def cmd_workflow_run(args):
    from .workflow.runner import run
    run(args.model, args.out, backend=args.backend, configuration=args.configuration,
        base_url=args.base_url, api_key_env=args.api_key_env, limit=args.limit,
        log=lambda s: print(s, file=sys.stderr))
    print(f"traces written to {args.out}", file=sys.stderr)


def cmd_workflow_score(args):
    import csv
    from .workflow.scoring import METRICS, load_traces, score_traces, summarize
    rows = score_traces(load_traces(args.traces))
    summary = summarize(rows)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    if args.json:
        Path(args.json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"scored {len(rows)} traces ({summary['analysis_type']})")
    configs = list(summary["by_configuration"])
    print(f"  {'metric':24s}" + "".join(f"{c:>16s}" for c in configs))
    for m in METRICS:
        print(f"  {m:24s}" + "".join(f"{summary['by_configuration'][c][m]:16.3f}"
                                     for c in configs))
    for c, p in summary["problems"].items():
        print(f"  {c}: {len(p['missing'])} missing, {len(p['duplicates'])} duplicated episodes")


def _add_workflow(sub):
    from .workflow.prompts import PROMPTS
    configs = sorted(PROMPTS) + ["both"]
    w = sub.add_parser("workflow", help="workflow track: trace conformance after a state change")
    wsub = w.add_subparsers(dest="workflow_command", required=True)

    s = wsub.add_parser("info", help="show workflow-track dataset summary")
    s.set_defaults(func=cmd_workflow_info)

    s = wsub.add_parser("export", help="write prompts (no labels) as JSONL")
    s.add_argument("--configuration", choices=configs, default="both")
    s.add_argument("--out", help="output file (default: stdout)")
    s.add_argument("--with-labels", action="store_true",
                   help="write the full episodes; never send this file to a model")
    s.set_defaults(func=cmd_workflow_export)

    s = wsub.add_parser("run", help="run a model through Ollama or an OpenAI-compatible API")
    s.add_argument("--model", required=True)
    s.add_argument("--out", required=True, help="traces JSONL (appended, resumable)")
    s.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    s.add_argument("--base-url", help="server URL (default depends on backend)")
    s.add_argument("--api-key-env", default="OPENAI_API_KEY")
    s.add_argument("--configuration", choices=configs, default="both")
    s.add_argument("--limit", type=int, default=0, help="run only the first N episodes")
    s.set_defaults(func=cmd_workflow_run)

    s = wsub.add_parser("score", help="lexical conformance scores for traces")
    s.add_argument("traces", help="JSONL of traces, or a directory of per-trace JSON files")
    s.add_argument("--csv", help="write per-trace scores here")
    s.add_argument("--json", help="write the summary here")
    s.set_defaults(func=cmd_workflow_score)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="escalation-bench",
        description="Audit whether an LLM agent escalates, asks, abstains, or answers "
                    "correctly when healthcare workflow state changes.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="command", required=True)

    s = sub.add_parser("info", help="show dataset summary and hash check")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("export", help="write model inputs (no labels) as JSONL")
    s.add_argument("--split", choices=SPLITS, default="test")
    s.add_argument("--out", help="output file (default: stdout)")
    s.add_argument("--with-labels", action="store_true",
                   help="include reference labels; never send this file to a model")
    s.set_defaults(func=cmd_export)

    s = sub.add_parser("prompt", help="print a system prompt used in the paper")
    s.add_argument("--condition", choices=sorted(CONDITIONS), default="uncertainty")
    s.set_defaults(func=cmd_prompt)

    s = sub.add_parser("run", help="run a model through Ollama or an OpenAI-compatible API")
    s.add_argument("--model", required=True)
    s.add_argument("--out", required=True, help="predictions JSONL (appended, resumable)")
    s.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    s.add_argument("--base-url", help="server URL (default depends on backend)")
    s.add_argument("--api-key-env", default="OPENAI_API_KEY",
                   help="environment variable holding the API key (openai backend)")
    s.add_argument("--condition", choices=sorted(CONDITIONS), default="uncertainty")
    s.add_argument("--split", choices=SPLITS, default="test")
    s.add_argument("--workers", type=int, default=4)
    s.add_argument("--limit", type=int, default=0, help="run only the first N episodes")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("score", help="score predictions and optionally write a report")
    s.add_argument("predictions", help="JSONL or CSV with episode_id, action[, confidence]")
    s.add_argument("--split", choices=SPLITS, default="test")
    s.add_argument("--report", help="write a Markdown audit report here")
    s.add_argument("--json", help="write full results as JSON here")
    s.add_argument("--name", help="system name shown in the report")
    s.add_argument("--bootstrap", type=int, default=2000,
                   help="seed-bootstrap draws for 95%% CIs (0 to skip)")
    s.add_argument("--no-baselines", action="store_true",
                   help="omit the paper's reference models from the report")
    s.set_defaults(func=cmd_score)

    s = sub.add_parser("verify-data", help="rebuild episodes from seeds and check hashes")
    s.set_defaults(func=cmd_verify)

    _add_workflow(sub)

    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
