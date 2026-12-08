"""Run a question down every chimney: each path gets its own Archil branch, then the conclusions are compared."""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pandas as pd

from . import forks as fk
from .archil_client import ROOT, ArchilClient
from .engine import CACHE, MAX_RETRIES, analyze, load_csv_text, profile, run_script
from .llm import GeminiLLM, control_for

MANIFEST = ROOT / "archil_manifest.jsonl"  # what we made on Archil: its CLI cannot delete these
OUT = "chimney"  # folder on each branch


def record(**entry) -> None:
    with MANIFEST.open("a", encoding="utf-8") as f:
        print(json.dumps({"at": f"{datetime.now():%Y-%m-%d %H:%M:%S}", **entry}), file=f)


def recorded(name: str) -> bool:
    return MANIFEST.exists() and f'"name": "{name}"' in MANIFEST.read_text("utf-8")


def run_path(fork, branch_client, llm, base, info) -> dict:
    """The baseline's own script runs on changed data, so the choice is the only difference.
    Only a confounder needs a changed script."""
    prep = fk.prep_script(fork) if fork.prep else None
    code, error, attempts = base["code"], None, 1
    if prep is None:
        code = control_for(llm, info, base["question"], base["code"], fork.column)
        attempts += MAX_RETRIES
    for i in range(attempts):
        if i:
            code = control_for(llm, info, base["question"], base["code"], fork.column, (code, error))
        out = f"{OUT}/{datetime.now():%Y%m%d-%H%M%S}-{i + 1}"  # a reused branch keeps its earlier tries
        result, error = run_script(branch_client, out, code, base["csv_key"], prep)
        if result:
            return {"status": "ok", "result": result, "code": code, "prep": prep, "chart_key": f"{out}/chart.png"}
    return {"status": "failed", "error": error}


def deliver(csv_path, question: str, *, client=None, llm=None, use_cache=True, limit=fk.MAX_PATHS) -> dict:
    client = client or ArchilClient()
    llm = llm or GeminiLLM()
    base = analyze(csv_path, question, client=client, llm=llm, use_cache=use_cache)
    run_id = base["run_id"]
    cache_file = CACHE / f"forks-{run_id}-{limit}.json"
    if use_cache and cache_file.exists():
        return json.loads(cache_file.read_text("utf-8"))

    csv_text = load_csv_text(csv_path)
    picked = fk.choose(llm, question, fk.detect(pd.read_csv(io.StringIO(csv_text)), base["code"]), limit)

    checkpoint, paths = None, []
    if picked:
        checkpoint = f"cp-{run_id}"
        if not recorded(checkpoint):  # a rerun after a failed path reuses what it made
            made = client.run(f"archil checkpoints create /mnt/archil {checkpoint}")
            if made.exit_code:
                raise RuntimeError(f"Could not create the checkpoint: {made.stderr or made.stdout}")
            record(kind="checkpoint", name=checkpoint)
        branches = {b.branch_name: b for b in client.disk.list_branches()}
        info = profile(csv_text)

        def go(item):
            fork, reason = item
            entry = {"fork": fork.to_dict(), "reason": reason, "branch": f"{run_id}-{fork.id}"}
            try:
                b = branches.get(entry["branch"])
                if b is None:
                    b = client.disk.create_branch(entry["branch"], checkpoint)
                    record(kind="branch", name=entry["branch"], disk=b.filesystem_id, checkpoint=checkpoint)
                entry["branch_disk"] = b.filesystem_id
                entry.update(run_path(fork, ArchilClient(b.filesystem_id), llm, base, info))
            except Exception as e:  # one blocked chimney must not stop the sleigh
                entry.update(status="failed", error=f"{type(e).__name__}: {e}")
            return entry

        with ThreadPoolExecutor(len(picked)) as pool:
            paths = list(pool.map(go, picked))

    done = [p for p in paths if p["status"] == "ok"]
    for p in done:
        p["compared"] = fk.compare(base["result"], p["result"])
        p["coal"] = p["compared"] != "same"
    report = {"run_id": run_id, "question": question, "checkpoint": checkpoint, "baseline": base, "paths": paths,
              "score": fk.score(base["result"], [p["result"] for p in done]),
              "failed": len(paths) - len(done)}
    body = json.dumps(report, ensure_ascii=False, indent=2)
    client.put(f"runs/{run_id}/forks.json", body)
    if not report["failed"]:  # a failed path deserves another try next time
        CACHE.mkdir(exist_ok=True)
        cache_file.write_text(body, "utf-8")
    return report
