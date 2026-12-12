"""Run the whole app on the known-answer cases and score it.

python eval/run_eval.py v1            run the cases that have no saved run, then score
python eval/run_eval.py v2 --score    score the saved runs only (no keys needed)

v1 is in eval/, v2 in eval/v2/, v3 in eval/v3/, v4 in eval/v4/. self_check.py runs the other contestant, and compare.py puts both in one table.

Scoring, fixed before the first run:
- trap caught: a chimney for one of the case's "catch" forks ran and is coal. Coal elsewhere does not count.
- clean passed: every chimney finished and none is coal. Any coal is a false alarm.
- a case that does not finish counts as a miss or is listed as unfinished; it stays in the denominator.
v3 tests what the app ticks by itself: no AI-proposed forks, no Dig deeper.
v4 is real, public data with documented answers, run like v3. Its cases may give a "sign": then a main answer in the
wrong direction counts as wrong, not as an effect found. Set before the first v4 run; v1-v3 have no sign.
A finished case is never run again, so there is no picking the best of several runs.
"""
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from santa import engine, forks as fk, sleigh  # noqa: E402
from santa.llm import GeminiLLM  # noqa: E402

BASE = next((HERE / v for v in ("v2", "v3", "v4") if v in sys.argv), HERE)  # where this batch is
RUNS, STORE = BASE / "runs", BASE / ".cache"
TRIES = 3
MODEL = "gemini-3.5-flash-lite"  # the one that answered all of v1


class CountingLLM(GeminiLLM):
    """Remembers which models answered, and waits out a busy one."""
    used: set

    def complete(self, prompt):
        for wait in (20, 40, 60, 60, 90, 120, None):
            try:
                return super().complete(prompt)
            except Exception as e:
                if wait is None or not (getattr(e, "code", 0) in (429, 500, 503, 504) or "ransport" in repr(type(e).__mro__)):
                    raise
                time.sleep(wait)

    @property
    def last_used(self):
        return None

    @last_used.setter
    def last_used(self, model):
        if model:
            self.used.add(model)


def run(name, case):
    path = BASE / "cases" / f"{name}.csv"
    llm = CountingLLM()
    llm.used = set()
    for attempt in range(TRIES):  # a retry resumes: only unfinished steps run again
        try:
            planned = sleigh.plan(path, case["question"], llm=llm)
            report = sleigh.ride(planned, path, llm=llm)
            error = next((p["error"] for p in report["paths"] if p["status"] != "ok"), None)
        except Exception as e:
            planned, report, error = None, None, f"{type(e).__name__}: {e}"
        if not error:
            break
        print(f"  try {attempt + 1}: {error[:200]}", flush=True)
    if report is None:
        return print("  not saved: run again later", flush=True)
    sleigh.save(RUNS / f"{name}.json", {"date": f"{date.today()}", "models": sorted(llm.used), "options": planned["options"], **report})


def grade(case, r):
    paths = [p for p in r["paths"] if p["status"] == "ok"]
    coal = [f"{p['fork']['kind']}:{p['fork']['column']}" for p in paths if fk.compare(r["baseline"]["result"], p["result"]) != "same"]
    main = "none" if fk.verdict(r["baseline"]["result"]) == "unclear" else "effect"
    wrong_way = main == "effect" and case.get("sign") and (r["baseline"]["result"]["metric_value"] > 0) != (case["sign"] == "+")
    finished = len(paths) == len(r["paths"])
    good = any(c in case["catch"] for c in coal) if case["kind"] == "trap" else finished and not coal
    return {"good": good, "coal": coal, "main_right": main == case["truth"] and not wrong_way, "main": main, "finished": finished,
            "chimneys": len(r["paths"]), "found": any(f"{o['fork']['kind']}:{o['fork']['column']}" in case["catch"] for o in r["options"]),
            "picked": any(f"{p['fork']['kind']}:{p['fork']['column']}" in case["catch"] for p in r["paths"])}


def score(cases):
    got = {n: (c, json.loads((RUNS / f"{n}.json").read_text("utf-8"))) for n, c in cases.items() if (RUNS / f"{n}.json").exists()}
    marks = {n: grade(c, r) for n, (c, r) in got.items()}

    def names(kind):
        return [n for n in cases if cases[n]["kind"] == kind]

    traps, clean = names("trap"), names("clean")
    caught = sum(marks[n]["good"] for n in traps if n in marks)
    alarms = sum(bool(marks[n]["coal"]) for n in clean if n in marks)
    unfinished = [n for n in cases if n not in marks or not marks[n]["finished"]]
    fooled = sum(not marks[n]["main_right"] for n in traps if n in marks)
    chimneys = sum(marks[n]["chimneys"] for n in clean if n in marks)
    coals = sum(len(marks[n]["coal"]) for n in clean if n in marks)
    models = sorted({m for _, r in got.values() for m in r["models"]})
    dates = sorted({r["date"] for _, r in got.values()})
    out = [f"**Caught {caught} of {len(traps)} traps. {alarms} false alarms in {len(clean)} clean cases** "
           f"({coals} of {chimneys} clean chimneys gave coal)."]
    if unfinished:
        out.append(f"\nUnfinished: {', '.join(unfinished)}.")
    out.append(f"\nOn its own, the main chimney had the wrong answer in {fooled} of {len(traps)} traps.")
    out += ["\n| Case | Type | Truth | Main answer | Coal | Result |", "|---|---|---|---|---|---|"]
    for n, c in cases.items():
        if n not in marks:
            out.append(f"| {n} | {c['kind']} | {c['truth']} | | | not run |")
            continue
        m = marks[n]
        if c["kind"] == "trap":
            why = "" if m["good"] else " (fork never found)" if not m["found"] else " (fork not picked)" if not m["picked"] else " (no coal on that fork)"
            result = "caught" if m["good"] else "**missed**" + why
        else:
            result = "passed" if m["good"] else "**false alarm**" if m["coal"] else "**unfinished**"
        out.append(f"| {n} | {c['kind']} | {c['truth']} | {m['main']} | {', '.join(m['coal']) or 'none'} | {result} |")
    body = "\n".join(out)
    details = ["\n\n## Every chimney\n"]
    for n, (c, r) in got.items():
        details.append(f"\n### {n}\n\n{c['why']}\n\n*{c['question']}* Fork that should give coal: {', '.join(c['catch']) or 'none'}.\n")
        details += ["| Chimney | Number | p | Rows | Answer |", "|---|---|---|---|---|"]
        for label, x in [("Main", r["baseline"]["result"])] + [(p["fork"]["label"], p.get("result")) for p in r["paths"]]:
            if x is None:
                details.append(f"| {label} | | | | failed |")
                continue
            p = "no test" if x["p_value"] is None else "< 0.001" if x["p_value"] < 0.001 else f"{x['p_value']:.3f}"
            details.append(f"| {label} | {x['metric_value']:.4g} | {p} | {x['n']} | {'' if label == 'Main' else fk.compare(r['baseline']['result'], x)} |")
        skipped = [o["fork"]["label"] for o in r["options"] if not o["picked"]]
        if skipped:
            details.append(f"\nFound but not picked: {', '.join(skipped)}.")
    head = f"# Naughty or Nice list: results\n\nRun {' and '.join(dates)}. Models that answered: {', '.join(models)}. `truth` and `main answer`: effect or none, at p < 0.05.\n\n"
    (BASE / "results.md").write_text(head + body + "\n".join(details) + "\n", "utf-8", newline="\n")
    print(body)


if __name__ == "__main__":
    engine.CACHE = sleigh.CACHE = STORE  # keep test rides out of the app's list
    sleigh.STORES = (STORE,)
    cases = json.loads((BASE / "cases.json").read_text("utf-8"))
    if "--score" not in sys.argv:
        if BASE != HERE:
            os.environ["GEMINI_MODEL"] = MODEL  # both contestants use one model from v2 on
        for name, case in cases.items():
            if not (RUNS / f"{name}.json").exists():
                print(name, flush=True)
                run(name, case)
    score(cases)
