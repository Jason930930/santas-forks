"""Send a question down every chimney: each path gets its own Archil branch, then the conclusions are compared.

plan() runs the baseline and finds the choices; ride() runs the chosen ones; dig() tries more choices on top of one of
them. All remember what they have done."""
import io
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import forks as fk
from .archil_client import ROOT, ArchilClient
from .engine import CACHE, MAX_RETRIES, analyze, load_csv_text, profile, run_script
from .llm import GeminiLLM, vary, write_conclusion

MANIFEST = ROOT / "archil_manifest.jsonl"  # what we made on Archil: its CLI cannot delete these
OUT = "chimney"  # folder on each branch
MAX_DIG = 3  # sub-chimneys per dig
STORES = (ROOT / "demo",) if os.getenv("DEMO_ONLY") else (CACHE, ROOT / "demo")  # each holds reports/*.json and charts/*.png; demo/ is in git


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
    """The demos in their own order, then the rest, newest first. A run in both stores shows once: your copy, plus
    what only the demo has (its note, and for older rides the data and options)."""
    found = {}
    for store in reversed(STORES):
        for f in store.glob("reports/*.json"):
            found[f.stem] = {"note": None, **found.get(f.stem, {}), **json.loads(f.read_text("utf-8"))}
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
    text = load_csv_text(csv_path)
    df = pd.read_csv(io.StringIO(text))
    forks = fk.detect(df, base["code"], tested=base["result"]["p_value"] is not None)
    picked = {f.id: reason for f, reason in fk.choose(llm, question, forks)}
    if chart_path(run_id, "main") is None:
        save(CACHE / "charts" / f"{run_id}-main.png", client.read(base["chart_key"]))
    result = {"baseline": base, "options": [
        {"fork": f.to_dict(), "reason": picked.get(f.id, f.why), "picked": f.id in picked} for f in forks]}
    ideas = fk.propose(llm, question, profile(text), base["code"], df.columns, forks)
    result["options"] += [{"fork": f.to_dict(), "reason": f.why, "picked": False} for f in ideas]  # the user decides
    save(cache_file, result)
    return result


def run_path(fork, client, llm, base, info, progress) -> dict:
    """Where it can, the baseline's own script runs on changed data, so the choice is the only difference.
    The other choices change the script."""
    prep = fk.prep_script(fork) if fork.prep else None
    change = fork.change or fk.control(fork.column)  # plans saved before `change` existed only had confounders
    want = fk.expected_kinds(fork, fk.kind_of(base["result"]))
    code, error, left, asked_kind, i = base["code"], None, 0, False, 0
    if prep is None:
        progress(fork.id, "writing")
        code = vary(llm, info, base["question"], base["code"], change, kinds=want)
        left = MAX_RETRIES
    while True:
        i += 1
        out = f"{OUT}/{datetime.now():%Y%m%d-%H%M%S}-{i}"  # a reused branch keeps its earlier tries
        progress(fork.id, "running")
        result, error = run_script(client, out, code, base["csv_key"], prep)
        got = result and fk.kind_of(result)
        if got and want and got not in want and prep is None and not asked_kind:
            # Gemini sometimes reports another kind of number, such as a slope for a partial correlation: one more try,
            # told why. If it is still another kind, it is kept, and the page says the sizes cannot be compared.
            asked_kind, result, error, left = True, None, fk.wrong_kind(got, want), left + 1
        if result:
            progress(fork.id, "concluding")
            result["conclusion"] = write_conclusion(llm, base["question"], result)
            save(CACHE / "charts" / f"{base['run_id']}-{fork.id}.png", client.read(f"{out}/chart.png"))
            names = ["prep.py", "input.csv"] if prep else []
            return {"status": "ok", "result": result, "code": code,
                    "files": [f"{out}/{n}" for n in (*names, "script.py", "result.json", "chart.png")]}
        if left == 0:
            return {"status": "failed", "error": error}
        left -= 1
        progress(fork.id, "fixing")
        code = vary(llm, info, base["question"], base["code"], change, (code, error), kinds=want)


def done_file(run_id: str, fork_id: str):
    return CACHE / "paths" / f"{run_id}-{fork_id}.json"


def arrived(entry, base, progress) -> None:
    face = "same" if fk.compare(base["result"], entry["result"]) == "same" else "coal"
    progress(entry["fork"]["id"], "done", face)


def send(chosen: list[dict], start: dict, main: dict, checkpoint: str, client, llm, csv_text: str, progress) -> list[dict]:
    """Run each chosen fork on its own branch of client's disk, beginning from start's script and data. Returns the paths
    in order. start and main are the same, except when digging."""
    run_id = main["run_id"]
    todo = [o for o in chosen if not done_file(run_id, o["fork"]["id"]).exists()]
    for o in chosen:
        if o not in todo:
            arrived(json.loads(done_file(run_id, o["fork"]["id"]).read_text("utf-8")), main, progress)
    fresh = {}
    if todo:
        for o in todo:
            progress(o["fork"]["id"], "branch")
        if not recorded(checkpoint):  # later rides from here reuse it
            made = client.run(f"archil checkpoints create /mnt/archil {checkpoint}")
            if made.exit_code:
                raise RuntimeError(f"Could not create the checkpoint: {made.stderr or made.stdout}")
            record(kind="checkpoint", name=checkpoint)
        branches = {b.branch_name: b for b in client.disk.list_branches()}
        info = profile(csv_text)

        def go(o):
            fork = fk.Fork(**o["fork"])
            entry = {"fork": o["fork"], "reason": o["reason"], "branch": f"{run_id}-{fork.id}"}
            try:
                b = branches.get(entry["branch"])
                if b is None:
                    b = client.disk.create_branch(entry["branch"], checkpoint)
                    record(kind="branch", name=entry["branch"], disk=b.filesystem_id, checkpoint=checkpoint)
                entry["branch_disk"] = b.filesystem_id
                entry.update(run_path(fork, ArchilClient(b.filesystem_id), llm, start, info, progress))
            except Exception as e:  # one blocked chimney must not stop the sleigh
                entry.update(status="failed", error=f"{type(e).__name__}: {e}")
            if entry["status"] == "ok":  # a failed path deserves another try next time
                save(done_file(run_id, fork.id), entry)
                arrived(entry, main, progress)
            else:
                progress(fork.id, "failed")
            return entry

        with ThreadPoolExecutor(min(len(todo), 4)) as pool:
            fresh = {e["fork"]["id"]: e for e in pool.map(go, todo)}

    paths = [fresh.get(o["fork"]["id"]) or json.loads(done_file(run_id, o["fork"]["id"]).read_text("utf-8")) for o in chosen]
    for p in paths:
        if p["status"] == "ok":
            p["compared"] = fk.compare(main["result"], p["result"])
            p["coal"] = p["compared"] != "same"
    return paths


def describe(csv_path, text: str) -> dict:
    df = pd.read_csv(io.StringIO(text))
    return {"file": Path(csv_path).name, "rows": len(df), "columns": len(df.columns)}


def ride(planned: dict, csv_path, ids=None, *, client=None, llm=None, progress=lambda *_: None) -> dict:
    """ids: which options to run; None means the suggested ones."""
    base, run_id = planned["baseline"], planned["baseline"]["run_id"]
    chosen = [o for o in planned["options"] if (o["picked"] if ids is None else o["fork"]["id"] in ids)]
    checkpoint = f"cp-{run_id}" if chosen else None
    progress("main", "done", "main")
    text = load_csv_text(csv_path)
    paths = send(chosen, base, base, checkpoint, client or ArchilClient(), llm or GeminiLLM(), text, progress) if chosen else []
    report = {"run_id": run_id, "question": base["question"], "checkpoint": checkpoint, "baseline": base, "paths": paths,
              "score": fk.score(base["result"], [p["result"] for p in paths if p["status"] == "ok"]),
              "data": describe(csv_path, text), "options": planned["options"]}
    save(CACHE / "reports" / f"{run_id}.json", report)
    return report


class NothingToDig(RuntimeError):
    pass


def dig(report: dict, path_id: str, *, llm=None, progress=lambda *_: None) -> dict:
    """Try more choices on top of one chimney's. The new branches start from a checkpoint of its own branch, so they
    inherit its data and script. One level only: a sub-chimney cannot be dug."""
    main, run_id = report["baseline"], report["run_id"]
    parent = next(p for p in report["paths"] if p["fork"]["id"] == path_id and p["status"] == "ok")
    progress(path_id, "scouting")
    llm = llm or GeminiLLM()
    client = ArchilClient(parent["branch_disk"])
    key = next((f for f in parent["files"] if f.endswith("/input.csv")), main["csv_key"])
    text = client.read(key).decode("utf-8")
    plan_file = CACHE / f"plan-{run_id}-{path_id}.json"
    if plan_file.exists():
        chosen = json.loads(plan_file.read_text("utf-8"))
    else:
        own = fk.Fork(**parent["fork"])
        forks = [f for f in fk.detect(pd.read_csv(io.StringIO(text)), parent["code"], parent["result"]["p_value"] is not None)
                 if (f.category, f.column) != (own.category, own.column)]
        chosen = [{"fork": replace(f, id=f"{path_id}-{f.id}").to_dict(), "reason": reason}
                  for f, reason in fk.choose(llm, main["question"], forks, MAX_DIG, every=False)]
        if not chosen:
            raise NothingToDig(f"Santa found nothing more to try under {parent['fork']['label']}.")
        save(plan_file, chosen)
    for o in chosen:
        progress(o["fork"]["id"], "queued", "stuck", o["fork"]["label"])
    progress(path_id, "done", "coal" if parent["coal"] else "same")
    start = {**parent, "run_id": run_id, "question": main["question"], "csv_key": key}
    checkpoint = f"cp-{parent['branch']}"
    paths = send(chosen, start, main, checkpoint, client, llm, text, progress)
    for p in paths:
        if p["status"] == "ok":
            p["compared_parent"] = fk.compare(parent["result"], p["result"])
    parent["dig"] = {"checkpoint": checkpoint, "paths": paths}
    save(done_file(run_id, path_id), parent)  # so that a later ride keeps it
    save(CACHE / "reports" / f"{run_id}.json", report)
    return report


def safe_name(name: str) -> str:
    return re.sub(r"[^\w.-]", "_", name)
