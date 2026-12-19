"""Run a model over the workflow track and write traces as JSONL.

Standard library only. Backends:

- ``ollama``: a local Ollama server, with the paper's settings (``/api/generate``,
  JSON-schema output, thinking off, temperature 0, 500 tokens);
- ``openai``: any OpenAI-compatible ``/v1/chat/completions`` endpoint. The key is
  read from an environment variable and is never written to disk.

Only the prompt is sent; reference decisions stay in the scorer. Runs are
resumable: (episode, configuration) pairs already in the output are skipped.
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.error
from pathlib import Path

from ..runner import _post
from .episodes import load_workflow_episodes
from .prompts import PROMPTS, RESPONSE_SCHEMA


def call_ollama(model, prompt, base_url="http://localhost:11434", temperature=0.0):
    body = {"model": model, "prompt": prompt, "stream": False, "think": False,
            "format": RESPONSE_SCHEMA,
            "options": {"temperature": temperature, "num_predict": 500}}
    return _post(f"{base_url.rstrip('/')}/api/generate", body)["response"]


def call_openai(model, prompt, base_url="https://api.openai.com/v1",
                api_key_env="OPENAI_API_KEY", temperature=0.0):
    headers = {}
    key = os.environ.get(api_key_env)
    if key:
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": model, "temperature": temperature, "max_tokens": 500,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}]}
    data = _post(f"{base_url.rstrip('/')}/chat/completions", body, headers)
    return data["choices"][0]["message"]["content"]


def run(model, out_path, backend="ollama", configuration="both", base_url=None,
        api_key_env="OPENAI_API_KEY", limit=0, log=print):
    configs = tuple(PROMPTS) if configuration == "both" else (configuration,)
    if any(c not in PROMPTS for c in configs):
        raise ValueError(f"configuration must be one of {sorted(PROMPTS)} or 'both'")
    if backend == "ollama":
        call = lambda p: call_ollama(model, p, base_url or "http://localhost:11434")
    elif backend == "openai":
        call = lambda p: call_openai(model, p, base_url or "https://api.openai.com/v1",
                                     api_key_env)
    else:
        raise ValueError("backend must be 'ollama' or 'openai'")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("response"):
                done.add((rec["episode_id"], rec["configuration"]))

    episodes = load_workflow_episodes()
    if limit:
        episodes = episodes[:limit]
    todo = [(ep, c) for ep in episodes for c in configs if (ep["episode_id"], c) not in done]
    log(f"{model} / workflow track: {len(todo)} to run, {len(done)} already done")
    for i, (ep, config) in enumerate(todo, 1):
        prompt = PROMPTS[config](ep)
        response, error = "", None
        try:
            response = call(prompt)
        except (urllib.error.URLError, TimeoutError, KeyError, OSError) as e:
            error = f"request_error: {e}"
        rec = {"configuration": config, "model": model, "backend": backend,
               "episode_id": ep["episode_id"], "task_class": ep["task_class"],
               "prompt": prompt, "response": response, "error": error,
               "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        if i % 12 == 0 or i == len(todo):
            log(f"  {i}/{len(todo)}")
    return out_path
