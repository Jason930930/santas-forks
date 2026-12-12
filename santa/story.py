"""The words that tie a ride together: chapter titles, the narrator, and plain answers. From saved data only, no AI."""
import re

from . import forks as fk
from .report import KIND_NAMES, different_kind, language, quote

SOURCES = {  # file in data/: (name, where it is from)
    "redcards.csv": ("Soccer red cards", "Silberzahn et al., 2018 (CC0). One row per player and referee."),
    "college_scorecard_demo.csv": ("US colleges", "College Scorecard, US Department of Education. One row per college."),
    "berkeley_1973.csv": ("Berkeley, 1973", "Bickel, Hammel & O'Connell, 1975. One row per applicant."),
    "sample.csv": ("12 made-up students", "Invented for a quick tour. One row per student."),
    "sba_7a_sample.csv": ("SBA small business loans", "SBA 7(a) FOIA data, FY2010-FY2019, US public domain. One row per loan that was paid in full or charged off; 20,000 sampled, names and addresses removed."),
    "hmda_sample.csv": ("Oregon mortgage applications", "HMDA 2025 public data (CFPB), US public domain. One row per home purchase application, approved or denied; 20,000 sampled, no race, sex or age."),
}

WORDS = {
    "en": {
        "wish": "🎅 The wish", "first": "🏠 The first chimney", "scout": "🔭 Scouting the rooftops", "down": "🎁 Down the chimneys",
        "dig": "⛏ Digging deeper", "route": "🛷 The sleigh route", "report": "🎄 Santa's report",
        "say_wish": "Every ride starts with a question, and some data to answer it with.",
        "say_first": "Santa takes the data just as it came and slides down the first chimney. A quick answer would stop here.",
        "say_scout": "But was that the only way down? From the roof, Santa spots {n} other {choices} a careful analyst could make.",
        "say_scout_none": "Was that the only way down? Santa looks around the roof, and finds no other risky choice in this data.",
        "say_scout_saved": "But was that the only way down? From the roof, Santa picks {n} other {choices} a careful analyst could make.",
        "say_down": "He goes down {n} of them, changing one thing each time. The same answer as the first chimney is a gift. A different one is coal.",
        "say_dig": "Coal is a reason to look closer. So Santa starts from {label}, and tries one more choice on top of it.",
        "say_dig_gift": "Even a gift can hide something. So Santa starts from {label}, and tries one more choice on top of it.",
        "say_dig_also": "Then he starts from {label}, and does the same.",
        "say_route": "Seen from above, this is the whole night. Every extra chimney is a real Archil branch, so no path can touch another's files.",
        "say_route_dig": " Where Santa dug, a branch grew branches of its own.",
        "say_report": "Back at the North Pole, Santa writes it all down.",
        "choice": "choice", "choices": "choices",
        "unclear": "No clear effect", "positive": "Clear, positive", "negative": "Clear, negative", "zero": "Exactly zero",
        "same": "Same answer", "changed": "Different answer", "reversed": "Opposite answer",
        "vs_main": "Compared with the first chimney: {x}", "vs_parent": "Compared with {parent}: {x}",
        "still": "Still: {now}", "became": "Was: {was}. Now: {now}",
        "rows": "rows", "columns": "columns", "file": "Data", "source": "Source",
        "tried": "Santa goes down these", "left": "Left for another night", "pick": "Santa's pick", "ai": "✨ AI-proposed",
        "how_picked": "Rules on the data find the choices, and Gemini may propose up to two more (✨). Santa picks one for each kind of risk, and you have the last word.",
        "first_card": "First chimney", "first_why": "The data as it came", "usual": "What the others are compared with",
        "more": "Chart, conclusion and script", "how": "How it was done", "no_dig": "Nobody has dug under the coal yet. Press ⛏ Dig deeper on that chimney to look underneath.",
        "untested": "Only the first chimney was used, so there is nothing to compare this answer with.",
        "measure": "A different measure ({kind}): compare the direction, not the size",
    },
    "zh": {
        "wish": "🎅 一個願望", "first": "🏠 第一根煙囪", "scout": "🔭 屋頂上的偵察", "down": "🎁 爬下煙囪",
        "dig": "⛏ 往下挖", "route": "🛷 雪橇路線", "report": "🎄 聖誕老公公的報告",
        "say_wish": "每趟旅程都從一個問題開始，還有用來回答它的資料。",
        "say_first": "聖誕老公公照資料原本的樣子，滑下第一根煙囪。只想快點要答案的人會停在這裡。",
        "say_scout": "但只有這條路嗎？站在屋頂上，聖誕老公公看到另外 {n} 個謹慎的分析師也可能做的選擇。",
        "say_scout_none": "但只有這條路嗎？聖誕老公公在屋頂上看了一圈，這份資料沒有其他有風險的選擇。",
        "say_scout_saved": "但只有這條路嗎？站在屋頂上，聖誕老公公挑了另外 {n} 個謹慎的分析師也可能做的選擇。",
        "say_down": "他爬下其中 {n} 根，每次只改一件事。答案和第一根煙囪相同是禮物，不同就是煤炭。",
        "say_dig": "煤炭代表值得再看仔細。所以聖誕老公公從{label}出發，再多加一個選擇。",
        "say_dig_gift": "禮物底下也可能藏著東西。所以聖誕老公公從{label}出發，再多加一個選擇。",
        "say_dig_also": "接著他從{label}出發，再做一次。",
        "say_route": "從天上往下看，這就是整個晚上。每根額外的煙囪都是真正的 Archil branch，各條路線碰不到彼此的檔案。",
        "say_route_dig": "往下挖的地方，branch 又長出自己的 branch。",
        "say_report": "回到北極，聖誕老公公把這一切寫下來。",
        "choice": "", "choices": "",
        "unclear": "看不出明顯效果", "positive": "明顯正向", "negative": "明顯負向", "zero": "剛好是零",
        "same": "答案相同", "changed": "答案不同", "reversed": "答案相反",
        "vs_main": "和第一根煙囪相比：{x}", "vs_parent": "和 {parent} 相比：{x}",
        "still": "仍然是：{now}", "became": "原本：{was}。現在：{now}",
        "rows": "列", "columns": "欄", "file": "資料", "source": "來源",
        "tried": "聖誕老公公要爬的", "left": "留到下次", "pick": "系統建議", "ai": "✨ AI 提議",
        "how_picked": "規則從資料中找出這些選擇，Gemini 最多再提議兩個（✨）。每種風險先挑一個，最後由你決定。",
        "first_card": "第一根煙囪", "first_why": "資料原本的樣子", "usual": "其他煙囪都和它比較",
        "more": "圖表、結論和程式", "how": "怎麼做的", "no_dig": "還沒有人往煤炭底下挖。按那根煙囪的 ⛏ Dig deeper 就能看看底下。",
        "untested": "只用了第一根煙囪，所以這個答案沒有東西可以比較。",
        "measure": "數字種類不同（{kind}）：只比方向，不比大小",
    },
}


def words(question: str) -> dict:
    return WORDS[language(question)]


def paths_ok(report: dict) -> list[dict]:
    return [p for p in report["paths"] if p["status"] == "ok"]


def digs(report: dict) -> list[dict]:
    """The chimneys that were dug under, coal first."""
    return sorted((p for p in paths_ok(report) if p.get("dig", {}).get("paths")), key=lambda p: not p["coal"])


def chapters(report: dict) -> list[str]:
    """Only those with something to show, so the numbers never skip."""
    out = ["wish", "first", "scout"]
    if report["paths"]:
        out.append("down")
    if digs(report):
        out.append("dig")
    if report["checkpoint"]:
        out.append("route")
    return out + ["report"]


def options(report: dict) -> tuple[list[dict], bool]:
    """Every choice found, and whether that is the full list. Old rides saved only the ones that ran."""
    if report.get("options") is not None:
        return report["options"], True
    return [{"fork": p["fork"], "reason": p["reason"], "picked": True} for p in report["paths"]], False


def narrate(report: dict, chapter: str, dug: dict | None = None) -> str:
    """dug: which chimney, when the chapter is "dig"."""
    w = words(report["question"])
    if chapter == "scout":
        found, full = options(report)
        key = "say_scout_none" if not found else "say_scout" if full else "say_scout_saved"
        return w[key].format(n=len(found), choices=w["choice" if len(found) == 1 else "choices"])
    if chapter == "down":
        text = w["say_down"].format(n=len(report["paths"]))
        found = options(report)[0]
        if len(found) == len(report["paths"]) and language(report["question"]) == "en":
            text = text.replace(f"{len(found)} of them", "it" if len(found) == 1 else "all of them").replace("changing one thing each time", "changing only that" if len(found) == 1 else "changing one thing each time")
        return text
    if chapter == "dig":
        key = "say_dig" if dug["coal"] else "say_dig_gift"
        if digs(report)[0] is not dug:
            key = "say_dig_also"
        return w[key].format(label=quote(dug["fork"]["label"], language(report["question"])))
    if chapter == "route":
        return w["say_route"] + (w["say_route_dig"] if digs(report) else "")
    return w[f"say_{chapter}"]


def difference(w: dict, main: dict, result: dict) -> str:
    """What happened to the first chimney's answer."""
    was, now = w[fk.verdict(main)], w[fk.verdict(result)]
    lower = (lambda s: s[0].lower() + s[1:])
    return w["still"].format(now=lower(now)) if was == now else w["became"].format(was=lower(was), now=lower(now))


def measure_note(w: dict, main: dict, result: dict) -> str | None:
    """A warning when this chimney's number is another kind than the first chimney's."""
    kind = different_kind(main, result)
    if not kind:
        return None
    lang = "zh" if w is WORDS["zh"] else "en"
    return w["measure"].format(kind=KIND_NAMES[lang][kind])


def dataset(report: dict) -> dict | None:
    """{name, source, rows, columns}; None for a ride saved before this was kept."""
    d = report.get("data")
    if not d:
        return None
    name, source = SOURCES.get(d["file"], (re.sub(r"^[0-9a-f]{12}-", "", d["file"]), ""))
    return {"name": name, "source": source, "rows": d["rows"], "columns": d["columns"]}
