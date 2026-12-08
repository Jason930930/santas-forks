"""Send a question down every chimney: each path gets its own Archil branch, then the conclusions are compared.

plan() runs the baseline and finds the choices; ride() runs the chosen ones. Both remember what they have done."""
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pandas as pd

from . import forks as fk
from .archil_client import ROOT, ArchilClient
from .engine import CACHE, MAX_RETRIES, analyze, load_csv_text, profile, run_script
from .llm import GeminiLLM, control_for, write_conclusion

MANIFEST = ROOT / "archil_manifest.jsonl"  # what we made on Archil: its CLI cannot delete these
OUT = "chimney"  # folder on each branch
STORES = (CACHE, ROOT / "demo")  # each holds reports/*.json and charts/*.png; demo/ is in git


def record(**entry) -> None:
    with MANIFEST.open("a", encoding="utf-8") as f:
        print(json.dumps({"at": f"{datetime.now():%Y-%m-%d %H:%M:%S}", **entry}), file=f)


def recorded(name: str) -> bool:
    return MANIFEST.exists() and f'"name": "{name}"' in MANIFEST.read_text("utf-8")


def save(path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")


def load_reports() -> list[dict]:
    """The demos in their own order, then the rest, newest first. A run in both stores shows once, as the demo."""
    found = {}
    for store in STORES:  # demo/ is last, so it wins
        for f in store.glob("reports/*.json"):
            found[f.stem] = json.loads(f.read_text("utf-8"))
    order = ROOT / "demo" / "order.json"
    pinned = [k for k in json.loads(order.read_text("utf-8")) if k in found] if order.exists() else []
    return [found[k] for k in pinned + [k for k in sorted(found, reverse=True) if k not in pinned]]


def chart_path(run_id: str, path_id: str):
    for store in STORES:
        f = store / "charts" / f"{run_id}-{path_id}.png"
        if f.exists():
            return f
    return None


def plan(csv_path, question: str, *, client=None, llm=None, progress=lambda *_: None) -> dict:
    """progress(chimney id, stage, face) is called as work moves on; see job.py."""
    client = client or ArchilClient()
    llm = llm or GeminiLLM()
    base = analyze(csv_path, question, client=client, llm=llm, progress=progress)
    run_id = base["run_id"]
    cache_file = CACHE / f"plan-{run_id}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text("utf-8"))
    progress("main", "scouting")
    df = pd.read_csv(io.StringIO(load_csv_text(csv_path)))
    forks = fk.detect(df, base["code"])
    picked = {f.id: reason for f, reason in fk.choose(llm, question, forks)}
    if chart_path(run_id, "main") is None:
        save(CACHE / "charts" / f"{run_id}-main.png", client.read(base["chart_key"]))
    result = {"baseline": base, "options": [
        {"fork": f.to_dict(), "reason": picked.get(f.id, f.why), "picked": f.id in picked} for f in forks]}
    save(cache_file, result)
    return result


def run_path(fork, client, llm, base, info, progress) -> dict:
    """The baseline's own script runs on changed data, so the choice is the only difference.
    Only a confounder needs a changed script."""
    prep = fk.prep_script(fork) if fork.prep else None
    code, error, attempts = base["code"], None, 1
    if prep is None:
        progress(fork.id, "writing")
        code = control_for(llm, info, base["question"], base["code"], fork.column)
        attempts += MAX_RETRIES
    for i in range(attempts):
        if i:
            progress(fork.id, "fixing")
            code = control_for(llm, info, base["question"], base["code"], fork.column, (code, error))
        out = f"{OUT}/{datetime.now():%Y%m%d-%H%M%S}-{i + 1}"  # a reused branch keeps its earlier tries
        progress(fork.id, "running")
        result, error = run_script(client, out, code, base["csv_key"], prep)
        if result:
            progress(fork.id, "concluding")
            result["conclusion"] = write_conclusion(llm, base["question"], result)
            save(CACHE / "charts" / f"{base['run_id']}-{fork.id}.png", client.read(f"{out}/chart.png"))
            names = ["prep.py", "input.csv"] if prep else []
            return {"status": "ok", "result": result, "code": code,
                    "files": [f"{out}/{n}" for n in (*names, "script.py", "result.json", "chart.png")]}
    return {"status": "failed", "error": error}


def ride(planned: dict, csv_path, ids=None, *, client=None, llm=None, progress=lambda *_: None) -> dict:
    """ids: which options to run; None means the suggested ones."""
    base, run_id = planned["baseline"], planned["baseline"]["run_id"]
    chosen = [o for o in planned["options"] if (o["picked"] if ids is None else o["fork"]["id"] in ids)]
    checkpoint = f"cp-{run_id}" if chosen else None

    def done_file(o):
        return CACHE / "paths" / f"{run_id}-{o['fork']['id']}.json"

    def arrived(entry):
        face = "same" if fk.compare(base["result"], entry["result"]) == "same" else "coal"
        progress(entry["fork"]["id"], "done", face)

    todo = [o for o in chosen if not done_file(o).exists()]
    progress("main", "done", "main")
    for o in chosen:
        if o not in todo:
            arrived(json.loads(done_file(o).read_text("utf-8")))
    fresh = {}
    if todo:
        for o in todo:
            progress(o["fork"]["id"], "branch")
        client = client or ArchilClient()
        llm = llm or GeminiLLM()
        if not recorded(checkpoint):  # later rides from this baseline reuse it
            made = client.run(f"archil checkpoints create /mnt/archil {checkpoint}")
            if made.exit_code:
                raise RuntimeError(f"Could not create the checkpoint: {made.stderr or made.stdout}")
            record(kind="checkpoint", name=checkpoint)
        branches = {b.branch_name: b for b in client.disk.list_branches()}
        info = profile(load_csv_text(csv_path))

        def go(o):
            fork = fk.Fork(**o["fork"])
            entry = {"fork": o["fork"], "reason": o["reason"], "branch": f"{run_id}-{fork.id}"}
            try:
                b = branches.get(entry["branch"])
                if b is None:
                    b = client.disk.create_branch(entry["branch"], checkpoint)
                    record(kind="branch", name=entry["branch"], disk=b.filesystem_id, checkpoint=checkpoint)
                entry["branch_disk"] = b.filesystem_id
                entry.update(run_path(fork, ArchilClient(b.filesystem_id), llm, base, info, progress))
            except Exception as e:  # one blocked chimney must not stop the sleigh
                entry.update(status="failed", error=f"{type(e).__name__}: {e}")
            if entry["status"] == "ok":  # a failed path deserves another try next time
                save(done_file(o), entry)
                arrived(entry)
            else:
                progress(fork.id, "failed")
            return entry

        with ThreadPoolExecutor(min(len(todo), 4)) as pool:
            fresh = {e["fork"]["id"]: e for e in pool.map(go, todo)}

    paths = [fresh.get(o["fork"]["id"]) or json.loads(done_file(o).read_text("utf-8")) for o in chosen]
    done = [p for p in paths if p["status"] == "ok"]
    for p in done:
        p["compared"] = fk.compare(base["result"], p["result"])
        p["coal"] = p["compared"] != "same"
    report = {"run_id": run_id, "question": base["question"], "checkpoint": checkpoint, "baseline": base,
              "paths": paths, "score": fk.score(base["result"], [p["result"] for p in done])}
    save(CACHE / "reports" / f"{run_id}.json", report)
    return report


def safe_name(name: str) -> str:
    return re.sub(r"[^\w.-]", "_", name)
