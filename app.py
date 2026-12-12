"""streamlit run app.py"""
import hashlib
import json
import os
import re
import time
from html import escape
from pathlib import Path

import streamlit as st

from santa import forks as fk
from santa import report as santa_summary
from santa import scene, sleigh, story
from santa.archil_client import ArchilUnavailable
from santa.engine import CACHE
from santa.job import Job, rehearse

ROOT = Path(__file__).resolve().parent
UPLOAD = "Upload my own CSV"
NEW = "new"
LOCKED = bool(os.getenv("DEMO_ONLY"))  # for recording: only the saved demos, and nothing that calls an API
SAMPLES = {  # name: (file, question)
    "Soccer red cards (29-team study)": ("redcards.csv", "Are soccer referees more likely to give red cards to dark-skin-toned players? Use logistic regression: red card or not."),
    "US colleges (College Scorecard)": ("college_scorecard_demo.csv", "Do graduates of more expensive colleges earn more?"),
    "12 made-up students (quick tour)": ("sample.csv", "Do students who study longer get higher scores?"),
}
st.set_page_config(page_title="Santa's Forks", page_icon="🎅", layout="wide")
st.html("""<style>
.stApp {background: radial-gradient(1200px 500px at 70% -10%, #1d3a5f 0%, #0c1a2e 60%) fixed;}
.lede {color:#b9c7da; font-size:1.05rem; max-width:62ch; margin:0 0 .5rem;}
.sum {border-radius:14px; padding:18px 22px; margin:.2rem 0 1rem; background:#13263f; border-left:6px solid #7fb685;}
.sum.coal {border-left-color:#e0a93b;}
.sum b {font-size:1.35rem; display:block; margin-bottom:4px; color:#fff;}
.sum span {color:#c9d5e5;}
.card {min-height:72px;} @media (max-width:1700px) {.card {min-height:112px;}} @media (max-width:640px) {.card {min-height:0;}}
.stColumn :is(.card, .ans, .tag), .stColumn [data-testid="stCaptionContainer"] {text-align:center;}
.name {margin:0; color:#c9d5e5; font-size:.9rem; text-align:center; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.num {margin:0; color:#fff; font-size:2.3rem; line-height:1.25; text-align:center;}
.lump {font-style:normal; display:inline-block; filter:grayscale(1) brightness(.4) contrast(1.3) drop-shadow(0 0 3px #f0c264);}
.card h4 {margin:0 0 2px; padding:0; font-size:1.15rem; color:#fff;}
.card p {margin:0; font-size:.9rem; color:#b9c7da;}
.stMainBlockContainer {padding-top:3.2rem;}
.ans {font-weight:700; color:#fff; font-size:1.05rem; margin:.2rem 0 0;}
.tag {font-size:.88rem; color:#b9c7da; margin:0 0 .4rem;}
.tag.coal {color:#f0c264;}
.ai {font-style:normal; color:#d9c2ff;}
.report {background:#13243d; border:1px solid #2e4a6e; border-left:4px solid #c0392b; border-radius:10px; padding:18px 22px;}
.report table {border-collapse:collapse; width:100%;}
.report th {text-align:left; color:#9fb4cf; font-weight:600; padding:6px 18px 6px 0; vertical-align:top; white-space:nowrap; width:1%;}
.report td {color:#eef3fa; padding:6px 0;}
.report .bottom {font-size:1.15rem; font-weight:600; color:#fff; margin:14px 0 6px;}
.report .caveat {color:#9fb4cf; font-size:.9rem; margin:0;}
.stElementContainer:has(.steps), .element-container:has(.steps) {position:sticky; top:3.75rem; z-index:90;}
.steps {display:flex; gap:6px; padding:8px 0; background:#0f2038; border-bottom:1px solid #24405f; overflow-x:auto; scrollbar-width:none;}
.steps a {flex:1 0 auto; text-align:center; color:#c9d5e5; text-decoration:none; font-size:.86rem; padding:5px 10px; border-radius:99px; background:#17304d; white-space:nowrap;}
@media (max-width:1700px) {.steps {gap:4px;} .steps a {font-size:.76rem; padding:5px 6px;}}
.steps a:hover, .steps a:focus-visible {background:#c8473d; color:#fff;}
.ch {scroll-margin-top:8rem; margin:2.6rem 0 .4rem; display:flex; gap:16px; align-items:flex-start;}
.ch.one {margin-top:.4rem;}
.ch i {flex:none; font-style:normal; width:44px; height:44px; line-height:44px; text-align:center; border-radius:50%; background:#c8473d; color:#fff; font-weight:700; font-size:1.2rem;}
.ch h2 {margin:0; padding:0; font-size:1.75rem; line-height:1.3; color:#fff;}
.ch p {margin:2px 0 0; color:#c9d5e5; font-size:1.08rem; font-style:italic; max-width:140ch;}
.wish {background:#13243d; border:1px solid #2e4a6e; border-radius:14px; padding:18px 22px;}
.wish b {display:block; font-size:1.5rem; line-height:1.35; color:#fff;}
.wish span {display:block; margin-top:8px; color:#b9c7da;} .wish em {font-style:normal; color:#f0c264; font-weight:600;}
.stColumn .first .ans {font-size:1.5rem; margin:0; text-align:left;} .first .num {text-align:left; font-size:3.4rem;} .first .name {text-align:left;}
.first p.say {font-size:1.08rem; margin:.8rem 0 0; max-width:60ch;}
.opts h4 {margin:0 0 6px; padding:0; font-size:1.05rem; color:#fff;}
.opts div {background:#13243d; border-left:4px solid #7fb685; border-radius:8px; padding:9px 14px; margin-bottom:8px;}
.opts.left div {border-left-color:#4a6282; opacity:.85;}
.opts b {color:#fff;} .opts p {margin:1px 0 0; font-size:.9rem; color:#b9c7da;}
.chip {font-style:normal; font-size:.76rem; color:#b9c7da; border:1px solid #3b587c; border-radius:99px; padding:1px 8px; margin-left:8px; white-space:nowrap;}
.chip.ai {color:#d9c2ff; border-color:#8a6cc0;}
.group {margin:.9rem 0 -.4rem; color:#9fb4cf; font-size:.84rem; font-weight:700; letter-spacing:.02em;}
[data-testid="stSidebar"] .stButton button {justify-content:flex-start; text-align:left; padding:.35rem .75rem;}
[data-testid="stSidebar"] .stButton button :is(div, p) {text-align:left; justify-content:flex-start; line-height:1.4;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.5rem;}
.tag.measure {color:#c9b6f0; font-style:italic;}
.say {color:#e6edf6; font-size:.95rem; margin:.3rem 0;}
</style>""")


def p_text(p):
    return "no test" if p is None else "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def number_text(value):
    return f"{value:+,.0f}" if abs(value) >= 1000 else f"{value:+.3g}"


def steps(report):
    w = story.words(report["question"])
    st.html('<div class="steps">' + "".join(f'<a href="#ch-{c}">{i}. {w[c]}</a>' for i, c in enumerate(story.chapters(report), 1)) + "</div>")


def chapter(number, name, title, says):
    st.html(f'<div class="ch{" one" if number == 1 else ""}" id="ch-{name}"><i>{number}</i><div><h2>{escape(title)}</h2><p>{escape(says)}</p></div></div>')


def first_chimney(base, w):
    """The main answer, in full."""
    result = base["result"]
    left, right = st.columns([1, 1], gap="large", vertical_alignment="center")
    with left:
        st.html(f'<div class="first"><p class="ans">{w[fk.verdict(result)]}</p><p class="num">{number_text(result["metric_value"])}</p>'
                f'<p class="name">{escape(result["metric_name"])} · {p_text(result["p_value"])} · {result["n"]:,} {w["rows"]}</p>'
                f'<p class="say">{escape(result.get("conclusion", ""))}</p></div>')
        with st.expander(w["how"]):
            st.code(base["code"], language="python", height=240)
    with right:
        chart = sleigh.chart_path(base["run_id"], "main")
        if chart:
            st.image(str(chart))


def chimney(report, title, why, result, coal, compared, path_id, code, w, fork=None, parent=None):
    """compared, parent: lines on how this answer compares with the first chimney's, and with the one above."""
    fork = fork or {}
    note = story.measure_note(w, report["baseline"]["result"], result)
    badge = f'<em class="ai">{w["ai"]}</em> ' if fork.get("kind") == "ai" else ""
    st.html(f'<div class="card"><h4>{escape(title)}</h4><p>{badge}{escape(why)}</p></div>')
    name = escape(result["metric_name"])
    below = "".join(f'<p class="tag{" coal" if coal and i == 0 else ""}">{escape(line)}</p>' for i, line in enumerate([compared, parent]) if line)
    below += f'<p class="tag measure">{escape(note)}</p>' if note else ""
    st.html(f'<p class="ans">{w[fk.verdict(result)]}</p><p class="num">{number_text(result["metric_value"])}</p>'
            f'<p class="name" title="{name}">{name}</p><p class="name">{p_text(result["p_value"])} · {result["n"]:,} {w["rows"]}</p>{below}')
    with st.expander(w["more"]):
        chart = sleigh.chart_path(report["run_id"], path_id)
        if chart:
            st.image(str(chart))
        st.html(f'<p class="say">{escape(result.get("conclusion", ""))}</p>')
        if fork.get("prep"):
            st.caption("The one change to the data")
            st.code(fork["prep"], language="python")
        elif fork.get("change"):
            st.caption(f"The one change to the script: {fork['change']}")
        st.caption("Analysis script")
        st.code(code, language="python", height=240)


def route_map(report):
    rows = [(0, "First chimney", "main disk", False, "ok")]
    for p in report["paths"]:
        rows.append((1, p["fork"]["label"], p["branch"], p.get("coal", False), p["status"]))
        for c in p.get("dig", {}).get("paths", []):
            rows.append((2, c["fork"]["label"], c["branch"], c.get("coal", False), c["status"]))
    step, height = 64, 64 * len(rows) + 20
    mid, wide = height / 2, 900 + 110 * any(r[0] == 2 for r in rows)
    out = [f'<svg width="{wide}" height="{height}" viewBox="0 0 {wide} {height}" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">',
           f'<text x="30" y="{mid + 12}" font-size="36">🛷</text>',
           f'<line x1="78" y1="{mid}" x2="190" y2="{mid}" stroke="#8fb3d9" stroke-width="3"/>',
           f'<circle cx="200" cy="{mid}" r="11" fill="#f4f8ff"/>',
           f'<text x="200" y="{mid + 34}" fill="#b9c7da" font-size="13" text-anchor="middle">checkpoint</text>',
           f'<text x="200" y="{mid + 50}" fill="#8296b0" font-size="11" text-anchor="middle">{escape(report["checkpoint"] or "")}</text>']
    above = 0
    for i, (level, label, sub, coal, status) in enumerate(rows):
        y, x = 42 + i * step, 430 + 110 * (level == 2)
        color = "#8296b0" if status != "ok" else "#e0a93b" if coal else "#7fb685"
        icon = (f'<text x="{x + 8}" y="{y + 9}" font-size="26">⚠️</text>' if status != "ok" else
                f'<g transform="translate({x + 22} {y + 1}) scale(.6)">{scene.COAL if coal else scene.GIFT}</g>')
        if level == 2:  # from a checkpoint under its parent's icon
            line = f'M452 {above + 34} C 452 {y}, 480 {y}, {x} {y}'
            out.append(f'<circle cx="452" cy="{above + 34}" r="6" fill="#f4f8ff"/>')
        else:
            line, above = f"M211 {mid} C 320 {mid}, 320 {y}, {x} {y}", y
        out.append(f'<path d="{line}" fill="none" stroke="{color}" stroke-width="3" '
                   f'stroke-dasharray="{"none" if i == 0 else "8 5"}"/>{icon}'
                   f'<text x="{x + 50}" y="{y - 2}" fill="#fff" font-size="16">{escape(label)}</text>'
                   f'<text x="{x + 50}" y="{y + 17}" fill="#8296b0" font-size="12">{escape(sub)}</text>')
    st.image("".join(out) + "</svg>", width=wide)  # st.html would strip the SVG


def show(report):
    """One ride, told as a story. Chapters with nothing in them are left out."""
    w = story.words(report["question"])
    tell = {"wish": wish, "first": lambda r, w: first_chimney(r["baseline"], w), "scout": scouted, "down": down,
            "dig": show_digs, "route": route, "report": santa_report}
    steps(report)
    for i, name in enumerate(story.chapters(report), 1):
        chapter(i, name, w[name], story.narrate(report, name, story.digs(report)[0] if name == "dig" else None))
        tell[name](report, w)


def wish(report, w):
    d = story.dataset(report)
    about = ""
    if d:
        about = f'<span>{w["file"]}: <em>{escape(d["name"])}</em> · {d["rows"]:,} {w["rows"]} · {d["columns"]} {w["columns"]}</span>'
        if d["source"]:
            about += f'<span style="margin-top:2px">{escape(d["source"])}</span>'
    note = f'<span>{escape(report["note"])}</span>' if report.get("note") else ""
    st.html(f'<div class="wish"><b>{escape(report["question"])}</b>{about}{note}</div>')


def scouted(report, w):
    found, _ = story.options(report)
    if not found:
        return
    ran = {p["fork"]["id"] for p in report["paths"]}
    groups = [(w["tried"], "", [o for o in found if o["fork"]["id"] in ran]), (w["left"], " left", [o for o in found if o["fork"]["id"] not in ran])]
    groups = [g for g in groups if g[2]]
    for col, (head, cls, rows) in zip(st.columns(2, gap="large"), groups):
        with col:
            st.html(f'<div class="opts{cls}"><h4>{head}</h4>' + "".join(option_row(o, w) for o in rows) + "</div>")
    st.caption(w["how_picked"])


def option_row(o, w):
    fork = fk.Fork(**o["fork"])
    chips = f'<i class="chip">{escape(fk.RISKS.get(fork.category, fork.category))}</i>'
    if fork.kind == "ai":
        chips += f'<i class="chip ai">{w["ai"]}</i>'
    elif o["picked"]:
        chips += f'<i class="chip">{w["pick"]}</i>'
    return f'<div><b>{escape(fork.label)}</b>{chips}<p>{escape(o["reason"])}</p></div>'


def down(report, w):
    ok, base = story.paths_ok(report), report["baseline"]
    cards = [None, *ok]
    for start in range(0, len(cards), 4):
        row = cards[start:start + 4]
        columns = max(len(row), 2)
        kinds = ["main" if p is None else "coal" if p["coal"] else "same" for p in row]
        # Only fixed drawings go in here: unlike st.html, an iframe runs scripts. The run id makes a newly opened ride play.
        st.iframe(scene.house(kinds, columns, nonce=f"{report['run_id']}-{start}"), height=scene.HEIGHT)
        for col, p in zip(st.columns(columns), row):
            with col:
                if p is None:
                    chimney(report, w["first_card"], w["first_why"], base["result"], False, w["usual"], "main", base["code"], w)
                else:
                    f = p["fork"]
                    chimney(report, f["label"], p["reason"], p["result"], p["coal"],
                            story.difference(w, base["result"], p["result"]), f["id"], p["code"], w, f)
                    dig_button(report, p)
    for p in report["paths"]:
        if p["status"] != "ok":
            st.warning(f"Santa got stuck: {p['fork']['label']}. It is left out of the count. Send the sleigh again to retry.")
            with st.expander("What went wrong"):
                st.code(p["error"] or "")
    if not ok:
        st.caption(w["untested"])
    elif any(p["coal"] for p in ok) and not story.digs(report):
        st.caption(w["no_dig"])


def route(report, w):
    route_map(report)
    with st.expander("Files each branch added"):
        for p in [q for x in story.paths_ok(report) for q in (x, *x.get("dig", {}).get("paths", [])) if q["status"] == "ok"]:
            st.markdown(f"**{escape(p['fork']['label'])}** · `{p['branch']}` · `{p['branch_disk']}`")
            st.code("\n".join(f"+ {f}" for f in p["files"]), language=None)


def santa_report(report, w):
    """Built from the saved numbers only, so it needs no keys."""
    r = santa_summary.build(report)
    rows = "".join(f"<tr><th>{escape(h)}</th><td>{escape(t)}</td></tr>" for h, t in r["lines"])
    st.html(f'<div class="report"><table>{rows}</table><p class="bottom">{escape(r["bottom"])}</p>'
            f'<p class="caveat">{escape(r["caveat"])}</p></div>')
    st.download_button("⬇ Download report (.md)", santa_summary.markdown(report), file_name=f"santas-report-{report['run_id']}.md",
                       mime="text/markdown", key=f"md-{report['run_id']}", on_click="ignore",
                       help="The whole ride as one Markdown file, from the saved results. No AI or API is used.")


def dig_button(report, p):
    subs = p.get("dig", {}).get("paths")
    stuck = subs and any(c["status"] != "ok" for c in subs)
    if subs and not stuck:
        return
    if st.button("Retry the stuck ones" if stuck else "⛏ Dig deeper", key=f"dig-{report['run_id']}-{p['fork']['id']}", width="stretch",
                 disabled=LOCKED or "job" in st.session_state,
                 help=f"Try up to {sleigh.MAX_DIG} more choices on top of this one, on branches of its branch. Needs both API keys."):
        st.session_state.go_to = NEW
        start(Job("dig", [(p["fork"]["id"], p["fork"]["label"])], note=f"Digging deeper under: {p['fork']['label']}",
                  work=lambda progress: sleigh.dig(report, p["fork"]["id"], progress=progress)))


def show_digs(report, w):
    main = report["baseline"]["result"]
    for i, p in enumerate(story.digs(report)):
        if i:
            st.html(f'<div class="ch"><div><p>{escape(story.narrate(report, "dig", p))}</p></div></div>')
        subs = [c for c in p["dig"]["paths"] if c["status"] == "ok"]
        if subs:
            columns = max(len(subs), 2)
            st.iframe(scene.house(["coal" if c["coal"] else "same" for c in subs], columns, nonce=f"{report['run_id']}-{p['fork']['id']}"), height=scene.HEIGHT)
            for col, c in zip(st.columns(columns), subs):
                with col:
                    f = c["fork"]
                    chimney(report, f"{p['fork']['label']} + {f['label']}", c["reason"], c["result"], c["coal"],
                            w["vs_main"].format(x=w[c["compared"]]), f["id"], c["code"], w, f, w["vs_parent"].format(parent=p["fork"]["label"], x=w[c["compared_parent"]]))
        for c in p["dig"]["paths"]:
            if c["status"] != "ok":
                st.warning(f"Santa got stuck: {c['fork']['label']}.")


def friendly(e):
    if isinstance(e, sleigh.NothingToDig):
        st.info(str(e))
        return
    if isinstance(e, ArchilUnavailable):
        st.warning(f"📡 {e}")
        return
    st.error("The sleigh could not finish. If the free AI model is busy, wait a minute and try again.")
    with st.expander("Details"):
        st.code(f"{type(e).__name__}: {e}"[:1500])


santa_live = st.components.v2.component("santa_live", html='<div class="live"></div>', css=scene.LIVE_CSS, js=scene.LIVE_JS)


@st.fragment(run_every=0.6)
def watch():
    """Redraws only itself while a job runs, then hands over to the page."""
    job = st.session_state.get("job")
    if not job:
        return
    seconds = int((job.ended or time.time()) - job.started)
    santa_live(key="santa_live", data=scene.live_data(job, max(len(job.chimneys()), 2), f"{seconds // 60}:{seconds % 60:02d}"))
    if job.over():
        del st.session_state["job"]
        if job.error:
            st.session_state.job_error = job.error
        elif job.kind == "scout":
            st.session_state.plan = job.result
        else:
            st.session_state.go_to = job.result["run_id"]
        st.rerun()


def start(job):
    st.session_state.pop("job_error", None)
    st.session_state.job = job.start()
    st.rerun()


def new_ride():
    job = st.session_state.get("job")
    busy = job is not None
    if busy:
        watch()
        if job.kind in ("preview", "dig"):
            return
    else:
        st.html('<p class="lede">An AI analyst quietly makes choices for you, like what to do with outliers. One small choice can '
                "flip the answer. Santa tries each choice down its own chimney, so you can see which ones matter.</p>")
        chapter(1, "wish", story.WORDS["en"]["wish"], story.WORDS["en"]["say_wish"])
    if "job_error" in st.session_state:
        friendly(st.session_state.job_error)
    source = st.radio("Data", [*SAMPLES, UPLOAD], horizontal=True, key="source", disabled=busy)
    up = None
    if source == UPLOAD:
        up = st.file_uploader("CSV file", type="csv", key="upload", disabled=busy)
        st.caption("Use public or anonymous data: the column names and first rows go to Google's free Gemini tier, "
                   "which may use them to improve its products.")
    sample, example = SAMPLES.get(source, (None, ""))
    question = st.text_input("Your question, in any language", placeholder=example, key="question", disabled=busy).strip() or example
    if up:
        data = up.getvalue()
        csv = CACHE / "uploads" / f"{hashlib.sha256(data).hexdigest()[:12]}-{sleigh.safe_name(up.name)}"
        if not csv.exists():
            sleigh.save(csv, data)
    else:
        csv = ROOT / "data" / sample if sample else None

    if st.button("Scout the chimneys", type="primary", disabled=LOCKED or busy or not (question and csv)):
        st.session_state.pop("plan", None)
        start(Job("scout", [("main", "First chimney")], note="Santa is scouting. A busy AI model can take a few minutes.",
                  work=lambda progress: {"csv": str(csv), "question": question, **sleigh.plan(csv, question, progress=progress)}))

    planned = st.session_state.get("plan")
    if not planned or (planned["csv"], planned["question"]) != (str(csv), question):
        return
    w = story.words(question)
    chapter(2, "first", w["first"], w["say_first"])
    first_chimney(planned["baseline"], w)
    chapter(3, "scout", w["scout"], story.narrate({"question": question, "options": planned["options"]}, "scout"))
    run_id, chosen = planned["baseline"]["run_id"], []
    if planned["options"]:
        st.caption(w["how_picked"])
    for o in planned["options"]:
        if o["fork"]["kind"] == "ai":
            tag = " :violet-badge[✨ AI-proposed]"
        else:
            tag = ""
        if st.checkbox(f"**{o['fork']['label']}**: {o['reason']}{tag}", value=o["picked"], key=f"{run_id}-{o['fork']['id']}", disabled=busy):
            chosen.append((o["fork"]["id"], o["fork"]["label"]))
    if st.button("Send the sleigh 🛷", type="primary", disabled=busy):
        ids = [i for i, _ in chosen]
        start(Job("send", [("main", "First chimney"), *chosen], note="The deeper Santa gets, the closer that chimney is to an answer.",
                  work=lambda progress: sleigh.ride(planned, csv, ids, progress=progress)))


st.title("🎅 Santa's Forks")
reports = {r["run_id"]: r for r in sleigh.load_reports()}
if "go_to" in st.session_state:
    st.session_state.ride = st.session_state.pop("go_to")
elif "ride" not in st.session_state:
    st.session_state.ride = next(iter(reports), NEW)
titles = json.loads((ROOT / "demo" / "order.json").read_text("utf-8"))  # the curated stories, in viewing order
stories, rides = [k for k in titles if k in reports], [k for k in reports if k not in titles]


def open_ride(k):
    st.session_state.ride = k


def entry(k, title, about):
    """One line of the list. The question can hold anything, so it only goes in the tooltip and through clean()."""
    st.button(f"**{clean(title)}**  \n:small[{about}]", key=f"open-{k}", on_click=open_ride, args=(k,), width="stretch",
              type="primary" if k == st.session_state.ride else "secondary", help=clean(reports[k]["question"]))


def clean(text):
    return re.sub(r"([\\\[\]*_`$:~<>#|])", r"\\\1", text)


def badge(k):
    ok = story.paths_ok(reports[k])
    coal = sum(p["coal"] for p in ok)
    dug = " · ⛏" if story.digs(reports[k]) else ""
    return (f"{len(ok) - coal} 🎁 · {coal} 🪨" if coal else f"all {len(ok)} 🎁" if ok else "first chimney only") + dug


def about(k):
    d = story.dataset(reports[k])
    return f"{clean(d['name'])} · {badge(k)}" if d else badge(k)


with st.sidebar:
    st.button("🛷 New ride", key="open-new", on_click=open_ride, args=(NEW,), width="stretch", type="primary" if st.session_state.ride == NEW else "secondary",
              help="Ask your own question. It calls Gemini and Archil.")
    for head, keys in (("⭐ Start here", stories[:1]), ("📚 More stories", stories[1:])):
        if keys:
            st.html(f'<p class="group">{head}</p>')
            for k in keys:
                entry(k, titles[k], about(k))
    if rides:
        st.html('<p class="group">🕘 Your rides</p>')
        for k in rides:
            q = reports[k]["question"]
            entry(k, q if len(q) <= 46 else q[:45].rstrip() + "…", f"{k[4:6]}/{k[6:8]} {k[9:11]}\\:{k[11:13]} · {badge(k)}")
    current = st.session_state.ride
    st.caption("🎁 same answer · 🪨 answer changed · ⛏ dug deeper")
    st.html('<p class="group">🔧 Tools</p>')
    can_act = current != NEW and not st.session_state.get("job") and bool(reports[current]["paths"])
    if st.button("Preview the wait", disabled=not can_act, width="stretch",
                 help="Acts out the open ride in about 20 seconds. Nothing is sent to Gemini or Archil."):
        r = reports[current]
        chimneys = [(p["fork"]["id"], p["fork"]["label"]) for p in r["paths"] if p["status"] == "ok"]
        st.session_state.go_to = NEW
        start(Job("preview", [("main", "First chimney"), *chimneys], rehearse(r), note="Preview of a saved ride, sped up."))
    st.caption("🎬 Recording mode: saved stories only." if LOCKED else "Opening a story is free. A new ride calls Gemini and Archil.")
if current == NEW:
    new_ride()
else:
    show(reports[current])
