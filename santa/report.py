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


# ---- the report as a Markdown file ----

MD = {
    "en": {"title": "Santa's Forks report", "data": "Data", "rows": "rows", "columns": "columns", "first": "The first chimney",
           "first_note": "The data as it came. Every other chimney is compared with it.",
           "all": "Every chimney", "head": "| Chimney | Risk | Why | Number | p | Rows | Answer |",
           "deeper": "Dug deeper under {label}", "deeper_note": "Each keeps {label} and adds one more choice.",
           "route": "Sleigh route", "route_note": "Every chimney ran on its own Archil branch, made from a checkpoint.",
           "main_disk": "the main disk", "checkpoint": "checkpoint", "stuck": "⚠️ Stuck", "no_test": "no test",
           "footer": "Generated by Santa's Forks from saved results. Making this file called no AI; the conclusions were written by Gemini during the ride.", "first_row": "First chimney",
           "conclusion": "Conclusion", "same": "🎁 same answer", "coal": "🪨 answer changed"},
    "zh": {"title": "Santa's Forks 報告", "data": "資料", "rows": "列", "columns": "欄", "first": "第一根煙囪",
           "first_note": "照資料原本的樣子分析，其他煙囪都和它比較。",
           "all": "每根煙囪", "head": "| 煙囪 | 風險 | 理由 | 數字 | p | 列數 | 答案 |",
           "deeper": "從「{label}」往下挖", "deeper_note": "每根都保留「{label}」，再多加一個選擇。",
           "route": "雪橇路線", "route_note": "每根煙囪都在自己的 Archil branch 上執行，branch 從 checkpoint 分出來。",
           "main_disk": "主 disk", "checkpoint": "checkpoint", "stuck": "⚠️ 卡住了", "no_test": "沒有檢定",
           "footer": "Generated by Santa's Forks：由存好的結果產生，產生這個檔案時沒有呼叫 AI；結論是執行時由 Gemini 寫的。", "first_row": "第一根煙囪",
           "conclusion": "結論", "same": "🎁 答案相同", "coal": "🪨 答案改變"},
}


def cell(text) -> str:
    """Safe inside a table cell."""
    return re.sub(r"\s+", " ", str(text)).replace("|", "\\|").strip()


def markdown(report: dict) -> str:
    """The whole ride as one Markdown file, from saved data only. Names branches, never their disk ids."""
    from . import story  # story imports this module

    lang = language(report["question"])
    m, w = MD[lang], WORDS[lang]
    kinds = KIND_NAMES[lang]
    main = report["baseline"]["result"]

    def value(r):
        kind = fk.kind_of(r)
        return f"{r['metric_value']:+.4g}" + (f" ({kinds[kind]})" if kind else "")

    def p_of(r):
        return m["no_test"] if r["p_value"] is None else "< 0.001" if r["p_value"] < 0.001 else f"{r['p_value']:.3f}"

    def rows(r):
        return f"{r['n']:,}" if isinstance(r.get("n"), int) else ""

    def row(p, label=None):
        f = p.get("fork", {})
        risk = fk.RISKS.get(fk.CATEGORIES.get(f.get("kind"), f.get("risk", "")), "") if f.get("kind") != "ai" else fk.RISKS.get(f.get("risk"), "") + " ✨"
        if p["status"] != "ok":
            return f"| {cell(label or f['label'])} | {cell(risk)} | {cell(p.get('reason', ''))} | | | | {m['stuck']} |"
        r = p["result"]
        return (f"| {cell(label or f['label'])} | {cell(risk)} | {cell(p.get('reason', ''))} | {cell(value(r))} | {p_of(r)} | "
                f"{rows(r)} | {m['coal'] if p['coal'] else m['same']} |")

    out = [f"# {m['title']}", "", f"**{w['question']}:** {report['question']}", ""]
    d = story.dataset(report)
    if d:
        out += [f"**{m['data']}:** {d['name']} · {d['rows']:,} {m['rows']} · {d['columns']} {m['columns']}" + (f"  \n{d['source']}" if d["source"] else ""), ""]
    if report.get("note"):
        out += [f"> {report['note']}", ""]
    out += [f"## {m['first']}", "", m["first_note"], "",
            f"**{w[fk.verdict(main)][:1].upper() + w[fk.verdict(main)][1:]}**: {cell(main.get('metric_name', ''))} = {value(main)}, p {p_of(main)}, n = {rows(main)}", ""]
    if main.get("conclusion"):
        out += [f"{m['conclusion']}: {main['conclusion']}", ""]
    if report["paths"]:
        out += [f"## {m['all']}", "", m["head"], "|---|---|---|---|---|---|---|",
                f"| {m['first_row']} | | | {cell(value(main))} | {p_of(main)} | {rows(main)} | |"]
        out += [row(p) for p in report["paths"]] + [""]
    for p in report["paths"]:
        subs = p.get("dig", {}).get("paths")
        if subs:
            label = p["fork"]["label"]
            out += [f"## {m['deeper'].format(label=label)}", "", m["deeper_note"].format(label=label), "", m["head"], "|---|---|---|---|---|---|---|"]
            out += [row(c, f"{label} + {c['fork']['label']}") for c in subs] + [""]
    summary = build(report)
    out += [f"## {w['title']}", ""] + [f"- **{h}:** {t}" for h, t in summary["lines"]] + ["", f"**{summary['bottom']}**", "", f"*{summary['caveat']}*", ""]
    if report.get("checkpoint"):
        def mark(p):
            return m["stuck"] if p["status"] != "ok" else "🪨" if p["coal"] else "🎁"
        out += [f"## {m['route']}", "", m["route_note"], "", f"- {m['main_disk']}: {m['first_row']}",
                f"  - {m['checkpoint']} `{report['checkpoint']}`"]
        for p in report["paths"]:
            out.append(f"    - `{p['branch']}`: {p['fork']['label']} {mark(p)}")
            dig = p.get("dig", {})
            if dig.get("paths"):
                out.append(f"      - {m['checkpoint']} `{dig['checkpoint']}`")
                out += [f"        - `{c['branch']}`: {c['fork']['label']} {mark(c)}" for c in dig["paths"]]
        out.append("")
    out += ["---", "", f"*{m['footer']}*", ""]
    return "\n".join(out)
