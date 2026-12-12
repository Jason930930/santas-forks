"""One analysis path: question -> script -> run on Archil -> fix on error -> result."""
import hashlib
import io
import json
import math
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd

from .archil_client import MOUNT, PYLIB, ROOT, ArchilClient
from .forks import KINDS
from .llm import PROMPT_VERSION, GeminiLLM, write_conclusion, write_script

MAX_RETRIES = 2
CACHE = ROOT / ".cache"


class AnalysisError(RuntimeError):
    pass


def load_csv_text(path) -> str:
    """Taiwanese open data is often Big5, so try that after UTF-8."""
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp950"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    raise AnalysisError("The CSV is neither UTF-8 nor Big5")


def profile(csv_text: str) -> str:
    df = pd.read_csv(io.StringIO(csv_text))
    cols = "\n".join(f"- {c}: {df[c].dtype}, {df[c].isna().sum()} missing, {df[c].nunique()} distinct" for c in df)
    return f"{len(df)} rows\n{cols}\nFirst rows:\n{df.head(5).to_csv(index=False)}"


def check_result(raw: bytes) -> dict:
    """Raises ValueError with a message the LLM can act on."""
    r = json.loads(raw.decode("utf-8"))
    if not isinstance(r, dict):
        raise ValueError("result.json must be an object")
    missing = {"metric_name", "metric_value", "p_value", "n", "assumptions"} - r.keys()
    if missing:
        raise ValueError(f"result.json is missing {sorted(missing)}")

    def finite(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    if "metric_kind" in r and r["metric_kind"] not in KINDS:  # older scripts did not write it
        raise ValueError(f"metric_kind must be one of {sorted(KINDS)}")
    if not finite(r["metric_value"]):
        raise ValueError("metric_value must be a finite number")
    if r["p_value"] is not None and not (finite(r["p_value"]) and 0 <= r["p_value"] <= 1):
        raise ValueError("p_value must be null or between 0 and 1")
    return r


def run_script(client, out: str, code: str, csv_key: str, prep: str | None = None):
    """Run one script into folder `out`; returns (result, None) or (None, error). `prep` first rewrites the CSV."""
    folder, csv = f"{MOUNT}/{out}", f"{MOUNT}/{csv_key}"
    client.put(f"{out}/script.py", code)
    steps = [f"python3 {folder}/script.py"]
    env = (f"SRC_CSV={csv} OUT_DIR={folder} PYTHONPATH={PYLIB} MPLBACKEND=Agg MPLCONFIGDIR=/tmp "
           f"PYTHONDONTWRITEBYTECODE=1 CSV_PATH={folder + '/input.csv' if prep else csv}")
    if prep:
        client.put(f"{out}/prep.py", prep)
        steps.insert(0, f"python3 {folder}/prep.py")
    run = client.run(f"export {env}; " + " && ".join(f"timeout 120 {s}" for s in steps))
    error, result = None, None
    if run.exit_code:
        error = f"exit code {run.exit_code}\n{run.stderr[-3000:]}"
    else:
        try:
            for name in ("result.json", "chart.png"):
                if not client.exists(f"{out}/{name}"):
                    raise ValueError(f"the script did not write {name}")
            result = check_result(client.read(f"{out}/result.json"))
        except ValueError as e:  # includes bad JSON and bad UTF-8
            error = str(e)
    client.put(f"{out}/log.json", json.dumps(
        {"exit_code": run.exit_code, "stdout": run.stdout, "stderr": run.stderr, "error": error}, ensure_ascii=False))
    return result, error


def analyze(csv_path, question: str, *, client=None, llm=None, use_cache=True, progress=lambda *_: None) -> dict:
    client = client or ArchilClient()
    llm = llm or GeminiLLM()
    csv_text = load_csv_text(csv_path)
    csv_bytes = csv_text.encode("utf-8")

    identity = json.dumps([csv_text, question, llm.name, PROMPT_VERSION, client.disk.id])
    cache_file = CACHE / f"{hashlib.sha256(identity.encode()).hexdigest()}.json"
    if use_cache and cache_file.exists():
        return {**json.loads(cache_file.read_text("utf-8")), "cached": True}

    client.ensure_runtime()
    csv_key = f"data/{hashlib.sha256(csv_bytes).hexdigest()[:16]}.csv"
    if not client.exists(csv_key):
        client.put(csv_key, csv_bytes)

    run_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
    info, failed, attempts = profile(csv_text), None, []
    for attempt in range(1, MAX_RETRIES + 2):
        # Each attempt has its own folder, so a failed try never leaves files in the final result.
        out = f"runs/{run_id}/attempt-{attempt}"
        progress("main", "fixing" if failed else "writing")
        code = write_script(llm, info, question, failed)
        progress("main", "running")
        result, error = run_script(client, out, code, csv_key)
        attempts.append({"attempt": attempt, "dir": out, "error": error})
        if result:
            progress("main", "concluding")
            result["conclusion"] = write_conclusion(llm, question, result)
            final = {"run_id": run_id, "question": question, "csv_key": csv_key, "result": result, "code": code,
                     "chart_key": f"{out}/chart.png", "attempts": attempts}
            body = json.dumps(final, ensure_ascii=False, indent=2)
            client.put(f"runs/{run_id}/run.json", body)
            CACHE.mkdir(exist_ok=True)
            cache_file.write_text(body, "utf-8")
            return {**final, "cached": False}
        failed = (code, error)
    raise AnalysisError(f"All {len(attempts)} attempts failed (run {run_id}). Last error:\n{failed[1]}")
