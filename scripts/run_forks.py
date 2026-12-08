"""python scripts/run_forks.py [csv] [question]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from santa.sleigh import plan, ride  # noqa: E402

csv = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/sample.csv"
question = sys.argv[2] if len(sys.argv) > 2 else "Do students who study longer get higher scores?"


def numbers(r):
    p = "none" if r["p_value"] is None else f"{r['p_value']:.3g}"
    return f"{r['metric_value']:+.4g}, p={p}, n={r['n']}\n     {r['conclusion']}"


rep = ride(plan(csv, question), csv)
print(f"{question}\nMain chimney: {numbers(rep['baseline']['result'])}")
for p in rep["paths"]:
    print(f"{p['fork']['label']} ({p['reason']}) branch={p['branch']}")
    if p["status"] == "ok":
        print(f"  {'🪨' if p['coal'] else '🎁'} {p['compared']}: {numbers(p['result'])}")
    else:
        print("  failed:", p["error"].strip().splitlines()[-1])
s = rep["score"]
print("Same answer: " + (f"{s['agree']} of {s['total']}" if s["percent"] is not None else "nothing to compare"))
