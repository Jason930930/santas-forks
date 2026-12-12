"""Santa's report: a plain summary at the end of a ride, built from the saved numbers only (no AI, so demos need no keys)."""
import re

from . import forks as fk

WORDS = {
    "en": {
        "title": "🎄 Santa's report", "question": "Question", "main": "First chimney",
        "unclear": "no clear effect", "positive": "a clear positive effect", "negative": "a clear negative effect", "zero": "exactly zero",
        "tally": "{gifts} 🎁 · {coal} 🪨", "top": "Other chimneys", "deep": "Dug deeper under {label}",
        "hinges": "The answer hinges on", "none_hinges": "No choice tried here changed the answer.",
        "found": "What digging revealed",
        "back": "{parent} plus {child} brings back the first answer ({value}).",
        "still": "{parent} plus {child} changes the first answer ({value}).",
        "line_coal": "The first answer, {verdict}, holds unless you choose {names}.",
        "line_back": " Add {child} to that, and it comes back. Check how you make those choices before you trust any one answer.",
        "line_stay": " Check that choice before you trust the first answer.",
        "line_gift": "The first answer, {verdict}, held down every chimney tried.",
        "caveat": "Agreement is not proof of correctness, and coal is not proof of error: it shows where the answer depends on a choice.",
        "and": " and ", "stuck": "{n} chimneys got stuck and are left out.",
    },
    "zh": {
        "title": "🎄 聖誕老公公的報告", "question": "問題", "main": "第一根煙囪",
        "unclear": "看不出明顯效果", "positive": "明顯正向", "negative": "明顯負向", "zero": "剛好是零",
        "tally": "{gifts} 個 🎁、{coal} 塊 🪨", "top": "其他煙囪", "deep": "從「{label}」往下挖",
        "hinges": "答案取決於", "none_hinges": "這次試過的選擇都沒有改變答案。",
        "found": "往下挖的發現",
        "back": "{parent}再加上{child}，又回到第一根煙囪的答案（{value}）。",
        "still": "{parent}再加上{child}，答案就和第一根煙囪不同（{value}）。",
        "line_coal": "第一根煙囪的答案是{verdict}，但只要選了{names}，答案就會改變。",
        "line_back": "再加上{child}，答案又回來了。相信任何一個答案之前，先檢查這些選擇怎麼做。",
        "line_stay": "相信第一根煙囪的答案之前，先檢查這個選擇。",
        "line_gift": "第一根煙囪的答案是{verdict}，試過的每根煙囪都一樣。",
        "caveat": "答案一致不代表正確，煤炭也不代表錯誤：它只是指出答案取決於哪個選擇。",
        "and": "和", "stuck": "{n} 根煙囪卡住了，沒有算進來。",
    },
}


def language(text: str) -> str:
    return "zh" if re.search(r"[一-鿿]", text) else "en"


KIND_NAMES = {
    "en": {"correlation": "correlation", "partial_correlation": "partial correlation", "rank_correlation": "rank correlation",
           "slope": "slope", "difference": "difference", "log_ratio": "log ratio", "other": "another measure"},
    "zh": {"correlation": "相關係數", "partial_correlation": "偏相關係數", "rank_correlation": "等級相關係數",
           "slope": "斜率", "difference": "差值", "log_ratio": "對數比值", "other": "其他指標"},
}


def different_kind(main: dict, result: dict) -> str | None:
    """The result's kind, if it is known and its size cannot be set beside the main answer's."""
    a, b = fk.kind_of(main), fk.kind_of(result)
    return b if a and b and fk.scale(a) != fk.scale(b) else None


def number(result: dict, main: dict | None = None, lang: str = "en") -> str:
    """With main: names the kind of number when it differs, since then the sizes cannot be compared."""
    p = result["p_value"]
    p = "" if p is None else ", p < 0.001" if p < 0.001 else f", p = {p:.3f}"
    v = result["metric_value"]
    kind = main and different_kind(main, result)
    p += f", {KIND_NAMES[lang][kind]}" if kind else ""
    return f"{v:+,.0f}{p}" if abs(v) >= 1000 else f"{v:+.3g}{p}"


def quote(label: str, lang: str) -> str:
    return f"「{label}」" if lang == "zh" else f"“{label}”"


def build(report: dict) -> dict:
    """{title, lines: [(heading, text)], bottom, caveat}"""
    lang = language(report["question"])
    w = WORDS[lang]
    main = report["baseline"]["result"]
    verdict = w[fk.verdict(main)]
    ok = [p for p in report["paths"] if p["status"] == "ok"]
    coal = [p for p in ok if p["coal"]]
    lines = [(w["question"], report["question"]),
             (w["main"], f"{verdict} ({main['metric_name']} {number(main)})")]
    if ok:
        lines.append((w["top"], w["tally"].format(gifts=len(ok) - len(coal), coal=len(coal), n=len(ok))))
    digs = [(p, [c for c in p.get("dig", {}).get("paths", []) if c["status"] == "ok"]) for p in ok]
    digs = [(p, kids) for p, kids in digs if kids]
    for p, kids in digs:
        bad = sum(c["coal"] for c in kids)
        lines.append((w["deep"].format(label=p["fork"]["label"]), w["tally"].format(gifts=len(kids) - bad, coal=bad, n=len(kids))))
    if coal:
        lines.append((w["hinges"], (w["and"]).join(f"{quote(p['fork']['label'], lang)} ({number(p['result'], main, lang)})" for p in coal)))
    elif ok:
        lines.append((w["hinges"], w["none_hinges"]))
    found = []
    for p, kids in digs:
        for c in kids:
            key = "still" if c["coal"] else "back"
            if c.get("compared_parent", "same") != "same":  # only what the extra choice changed
                found.append(w[key].format(parent=quote(p["fork"]["label"], lang), child=quote(c["fork"]["label"], lang), value=number(c["result"], main, lang)))
    if found:
        lines.append((w["found"], " ".join(found)))
    stuck = len(report["paths"]) - len(ok)
    if stuck:
        lines.append(("⚠️", w["stuck"].format(n=stuck)))

    if coal:
        bottom = w["line_coal"].format(verdict=verdict, names=w["and"].join(quote(p["fork"]["label"], lang) for p in coal))
        back = [c for p, kids in digs if p["coal"] for c in kids if not c["coal"]]
        bottom += w["line_back"].format(child=w["and"].join(quote(c["fork"]["label"], lang) for c in back)) if back else w["line_stay"]
    else:
        bottom = w["line_gift"].format(verdict=verdict)
    return {"title": w["title"], "lines": lines, "bottom": bottom, "caveat": w["caveat"]}
