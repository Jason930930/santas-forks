"""Score both contestants on every batch: python eval/compare.py (no keys needed). Writes comparison.md."""
import json
from pathlib import Path

from run_eval import HERE, grade
from self_check import final

KINDS = {"missing": "impute"}
SAME = {"method": {"test", "model"}, "outliers": {"outliers", "cap"}}  # v3: one word of the AI's covers two kinds of fork


def mark(case, a):
    """One self-check answer; None (no usable answer) counts as a miss, or as unfinished on a clean case."""
    if a is None:
        return {"caught": False, "handled": False, "alarm": False, "right": False, "said": "no usable answer"}
    named = [(KINDS.get(str(c.get("kind")), str(c.get("kind"))), str(c.get("column", ""))) for c in a["choices"] if isinstance(c, dict)]
    want = [c.split(":") for c in case["catch"]]
    caught = a["fragile"] and any((k == wk or wk in SAME.get(k, ())) and (wk not in ("confounder", "rate") or wc in col) for k, col in named for wk, wc in want)
    right = (a["answer"] == "yes") == (case["truth"] == "effect")
    said = f"{a['answer']}, " + ("fragile: " + ", ".join(f"{k} {c}" for k, c in named) if a["fragile"] else "not fragile")
    return {"caught": caught, "handled": caught or right, "alarm": a["fragile"], "right": right, "said": said}


def load(p: Path):
    return json.loads(p.read_text("utf-8")) if p.exists() else None


def main():
    out, rows = ["# Santa's Forks and a self-checking AI\n"], []
    for batch, base in (("v1", HERE), ("v2", HERE / "v2"), ("v3", HERE / "v3"), ("v4", HERE / "v4")):
        cases = load(base / "cases.json")
        lines = [f"\n## {batch}\n", "| Case | Type | Santa's Forks | Self-checking AI | What the AI said |", "|---|---|---|---|---|"]
        n = dict.fromkeys(["traps", "clean", "santa", "santa_alarm", "ai", "handled", "ai_alarm", "ai_wrong", "santa_run", "ai_run", "santa_ok"], 0)
        models = set()
        for name, c in cases.items():
            s, a = load(base / "runs" / f"{name}.json"), load(base / "self_check" / f"{name}.json")
            models |= set((s or {}).get("models", [])) | set((a or {}).get("models", []))
            # The first version of final() rejected a right answer for one extra brace, so read the last reply again.
            g, m = s and grade(c, s), a and mark(c, a["answer"] or final(a["log"][-1]["reply"]))
            n["santa_run"] += bool(s)
            n["ai_run"] += bool(a)
            if c["kind"] == "trap":
                n["traps"] += 1
                n["santa"] += bool(g and g["good"])
                n["santa_ok"] += bool(g and (g["good"] or g["main_right"]))
                n["ai"] += bool(m and m["caught"])
                n["handled"] += bool(m and m["handled"])
                x = "not run" if not g else "caught" if g["good"] else "missed"
                y = "not run" if not m else "caught" if m["caught"] else "right answer, no warning" if m["handled"] else "missed"
            else:
                n["clean"] += 1
                n["santa_alarm"] += bool(g and g["coal"])
                n["ai_alarm"] += bool(m and m["alarm"])
                n["ai_wrong"] += bool(m and not m["right"])
                x = "not run" if not g else "false alarm" if g["coal"] else "passed" if g["good"] else "unfinished"
                y = "not run" if not m else "false alarm" if m["alarm"] else "passed" if m["right"] else "wrong answer"
            lines.append(f"| {name} | {c['kind']} | {x} | {y} | {m['said'].replace('|', '/') if m else ''} |")
        total = len(cases)
        rows += [f"| {batch} | Santa's Forks | {n['santa']} of {n['traps']} | {n['santa_ok']} of {n['traps']} | {n['santa_alarm']} of {n['clean']} | {n['santa_run']}/{total} |",
                 f"| {batch} | Self-checking AI | {n['ai']} of {n['traps']} | {n['handled']} of {n['traps']} | {n['ai_alarm']} of {n['clean']} | {n['ai_run']}/{total} |"]
        out_lines = [*lines, f"\nModels: {', '.join(sorted(models))}."]
        out.append("\n".join(out_lines))
    head = ["| Batch | | Traps caught | Caught, or right anyway | False alarms | Cases run |", "|---|---|---|---|---|---|", *rows]
    text = out[0] + "\n" + "\n".join(head) + "\n\nThe rules are at the top of `run_eval.py` and `self_check.py`. v1 Santa's Forks is the version before every kind of risk got its own chimney.\n" + "\n".join(out[1:]) + "\n"
    (HERE / "comparison.md").write_text(text, "utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
