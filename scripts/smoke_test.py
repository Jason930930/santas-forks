"""End-to-end check. Uses Gemini if there is a key, else a scripted LLM whose first try crashes on purpose."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")
from santa.archil_client import ArchilClient  # noqa: E402
from santa.engine import analyze  # noqa: E402
from santa.llm import GeminiLLM  # noqa: E402

GOOD = '''```python
import json, os
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
out = os.environ["OUT_DIR"]
df = pd.read_csv(os.environ["CSV_PATH"])
r = stats.linregress(df["study_hours"], df["score"])
plt.scatter(df["study_hours"], df["score"]); plt.xlabel("Hours"); plt.ylabel("Score")
plt.savefig(f"{out}/chart.png")
res = {"metric_name": "slope",
       "metric_value": float(r.slope), "p_value": float(r.pvalue), "n": len(df), "assumptions": ["保留所有資料列"]}
json.dump(res, open(f"{out}/result.json", "w", encoding="utf-8"), ensure_ascii=False)
print(res["metric_value"])
```'''


class ScriptedLLM:
    name = "scripted"

    def __init__(self):
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        if "Rows used:" in prompt:
            return "（測試用結論）"
        return "```python\nimport pandas as pd\npd.DataFrame()['nope']\n```" if len(self.prompts) == 1 else GOOD


client = ArchilClient()
real = bool(os.getenv("GEMINI_API_KEY")) and "--offline" not in sys.argv
llm = GeminiLLM() if real else ScriptedLLM()
print("LLM:", llm.name)
res = analyze(ROOT / "data/sample.csv", "讀書時數越多，成績越高嗎？", client=client, llm=llm, use_cache=False)
print("run:", res["run_id"])
if real:
    print("answered by:", llm.last_used)
for a in res["attempts"]:
    print(f"  attempt {a['attempt']}:", "ok" if not a["error"] else a["error"].strip().splitlines()[-1])
print("result:", res["result"])
chart = client.read(res["chart_key"])
assert chart.startswith(b"\x89PNG"), "chart is not a PNG"
print("chart:", len(chart), "bytes")
if not real:
    import pandas as pd

    df = pd.read_csv(ROOT / "data/sample.csv")
    expected = df["study_hours"].cov(df["score"]) / df["study_hours"].var()
    assert abs(res["result"]["metric_value"] - expected) < 1e-9, "slope differs from local pandas"
    assert len(res["attempts"]) == 2 and "KeyError" in llm.prompts[1], "the error was not fed back"
    print("slope matches local pandas:", round(expected, 4))
assert analyze(ROOT / "data/sample.csv", "讀書時數越多，成績越高嗎？", client=client, llm=llm)["cached"]
print("cache: ok\nSMOKE TEST PASSED")
