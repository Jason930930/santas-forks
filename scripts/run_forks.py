"""python scripts/run_forks.py [csv] [question]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from santa.sleigh import deliver  # noqa: E402

csv = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/sample.csv"
question = sys.argv[2] if len(sys.argv) > 2 else "讀書時數越多，成績越高嗎？"


def numbers(r):
    p = "無" if r["p_value"] is None else f"{r['p_value']:.3g}"
    return f"{r['metric_value']:+.4g}, p={p}, n={r['n']}"


rep = deliver(csv, question)
print(f"問題：{question}\n主路線：{numbers(rep['baseline']['result'])}\n  {rep['baseline']['result']['conclusion']}")
for p in rep["paths"]:
    print(f"煙囪：{p['fork']['label']}（{p['reason']}） branch={p['branch']}")
    if p["status"] == "ok":
        print(f"  {'🪨' if p['coal'] else '🎁'} {p['compared']}: {numbers(p['result'])}")
    else:
        print("  失敗：", p["error"].strip().splitlines()[-1])
s = rep["score"]
print("結論一致度：" + (f"{s['agree']}/{s['total']} = {s['percent']}%" if s["percent"] is not None else "沒有可比較的路線"))
