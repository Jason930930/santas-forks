"""streamlit run app.py"""
import hashlib
import time
from html import escape
from pathlib import Path

import streamlit as st

from santa import forks as fk
from santa import report as santa_summary
from santa import scene, sleigh
from santa.engine import CACHE
from santa.job import Job, rehearse

ROOT = Path(__file__).resolve().parent
UPLOAD = "Upload my own CSV"
NEW = "new"
SAMPLES = {  # name: (file, question)
    "Soccer red cards (29-team study)": ("redcards.csv", "Are soccer referees more likely to give red cards to dark-skin-toned players? Use logistic regression: red card or not."),
    "US colleges (College Scorecard)": ("college_scorecard_demo.csv", "Do graduates of more expensive colleges earn more?"),
    "12 made-up students (quick tour)": ("sample.csv", "Do students who study longer get higher scores?"),
}
VERDICTS = {
    "unclear": "No clear effect",
    "positive": "Clear, positive",
    "negative": "Clear, negative",
    "zero": "Exactly zero",
}
COMPARED = {
    "same": "Same answer",
    "changed": "Different answer",
    "reversed": "Opposite answer",
}

st.set_page_config(page_title="Santa's Forks", page_icon="🎅", layout="wide")
st.html("""<style>
.stApp {background: radial-gradient(1200px 500px at 70% -10%, #1d3a5f 0%, #0c1a2e 60%) fixed;}
.lede {color:#b9c7da; font-size:1.05rem; max-width:62ch; margin:0 0 .5rem;}
.sum {border-radius:14px; padding:18px 22px; margin:.2rem 0 1rem; background:#13263f; border-left:6px solid #7fb685;}
.sum.coal {border-left-color:#e0a93b;}
.sum b {font-size:1.35rem; display:block; margin-bottom:4px; color:#fff;}
.sum span {color:#c9d5e5;}
.card {min-height:76px;} @media (max-width:1700px) {.card {min-height:134px;}} @media (max-width:640px) {.card {min-height:0;}}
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
.say {color:#e6edf6; font-size:.95rem; margin:.3rem 0;}
</style>""")


def p_text(p):
    return "no test" if p is None else "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def summary(report):
    ok = [p for p in report["paths"] if p["status"] == "ok"]
    coal = [p for p in ok if p["coal"]]
    s = report["score"]
    if not ok:
        return "", "Only the main chimney was used", "There was nothing to compare it with, so this answer is untested."
    tally = f"{s['agree']} of {s['total']} chimneys gave the same answer."
    if coal:
        names = ", ".join(p["fork"]["label"] for p in coal)
        head = f"🪨 {len(coal)} {'lump' if len(coal) == 1 else 'lumps'} of coal worth checking"
        return "coal", head, f"{tally} The answer changes with: {names}. Look there before you trust any of them."
    return "", "🎁 The same gift down every chimney", f"{tally} None of these choices changed it. That is not proof that it is right."


def chimney(report, title, why, result, coal, compared, path_id, code, fork=None, parent=None):
    """parent: for a sub-chimney, how its answer compares with the chimney above."""
    cls = " coal" if coal else ""
    fork = fork or {}
    badge = '<em class="ai">✨ AI-proposed</em> ' if fork.get("kind") == "ai" else ""
    st.html(f'<div class="card"><h4>{escape(title)}</h4><p>{badge}{escape(why)}</p></div>')
    below = f'<p class="tag">{escape(parent)}</p>' if parent else ""
    st.html(f'<p class="ans">{VERDICTS[fk.verdict(result)]}</p><p class="tag{cls}">{escape(compared)}</p>{below}')
    value, name = result["metric_value"], escape(result["metric_name"])
    number = f"{value:+,.0f}" if abs(value) >= 1000 else f"{value:+.3g}"
    st.html(f'<p class="name" title="{name}">{name}</p><p class="num">{number}</p>')
    st.caption(f"{p_text(result['p_value'])} · {result['n']} rows")
    chart = sleigh.chart_path(report["run_id"], path_id)
    if chart:
        st.image(str(chart))
    st.html(f'<p class="say">{escape(result.get("conclusion", ""))}</p>')
    with st.expander("How it was done"):
        if fork.get("prep"):
            st.caption("The one change to the data")
            st.code(fork["prep"], language="python")
        elif fork.get("change"):
            st.caption(f"The one change to the script: {fork['change']}")
        st.caption("Analysis script")
        st.code(code, language="python", height=240)


def route_map(report):
    rows = [(0, "Main chimney", "main disk", False, "ok")]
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
    st.image("".join(out) + "</svg>", width="stretch")  # st.html would strip the SVG


def show(report):
    cls, head, text = summary(report)
    st.subheader(report["question"])
    st.html(f'<div class="sum {cls}"><b>{escape(head).replace("🪨", '<i class="lump">🪨</i>')}</b><span>{escape(text)}</span></div>')

    if report.get("note"):
        st.caption(report["note"])

    ok = [p for p in report["paths"] if p["status"] == "ok"]
    base = report["baseline"]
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
                    chimney(report, "Main chimney", "The data as it came", base["result"], False,
                            "The usual answer", "main", base["code"])
                else:
                    f = p["fork"]
                    chimney(report, f["label"], p["reason"], p["result"], p["coal"], COMPARED[p["compared"]],
                            f["id"], p["code"], f)
                    dig_button(report, p)
    for p in ok:
        if "dig" in p:
            show_dig(report, p)
    for p in report["paths"]:
        if p["status"] != "ok":
            st.warning(f"Santa got stuck: {p['fork']['label']}. It is left out of the count. Send the sleigh again to retry.")
            with st.expander("What went wrong"):
                st.code(p["error"] or "")

    if report["checkpoint"]:
        st.subheader("Sleigh route")
        st.caption("Each extra chimney is a real Archil branch from a checkpoint, so no path can touch another's files. "
                   "Dig deeper, and a branch grows branches of its own.")
        route_map(report)
        with st.expander("Files each branch added"):
            for p in [q for x in ok for q in (x, *x.get("dig", {}).get("paths", [])) if q["status"] == "ok"]:
                st.markdown(f"**{escape(p['fork']['label'])}** · `{p['branch']}` · `{p['branch_disk']}`")
                st.code("\n".join(f"+ {f}" for f in p["files"]), language=None)
    santa_report(report)


def santa_report(report):
    """Built from the saved numbers only, so it needs no keys."""
    r = santa_summary.build(report)
    st.subheader(r["title"])
    rows = "".join(f"<tr><th>{escape(h)}</th><td>{escape(t)}</td></tr>" for h, t in r["lines"])
    st.html(f'<div class="report"><table>{rows}</table><p class="bottom">{escape(r["bottom"])}</p>'
            f'<p class="caveat">{escape(r["caveat"])}</p></div>')


def dig_button(report, p):
    subs = p.get("dig", {}).get("paths")
    stuck = subs and any(c["status"] != "ok" for c in subs)
    if subs and not stuck:
        return
    if st.button("Retry the stuck ones" if stuck else "⛏ Dig deeper", key=f"dig-{report['run_id']}-{p['fork']['id']}", width="stretch",
                 disabled="job" in st.session_state,
                 help=f"Try up to {sleigh.MAX_DIG} more choices on top of this one, on branches of its branch. Needs both API keys."):
        st.session_state.go_to = NEW
        start(Job("dig", [(p["fork"]["id"], p["fork"]["label"])], note=f"Digging deeper under: {p['fork']['label']}",
                  work=lambda progress: sleigh.dig(report, p["fork"]["id"], progress=progress)))


def show_dig(report, p):
    subs = [c for c in p["dig"]["paths"] if c["status"] == "ok"]
    st.subheader(f"⛏ Deeper: {p['fork']['label']}")
    st.caption("Each one adds one more choice to this chimney's. Gift or coal still means: the same as the main answer, or not.")
    if subs:
        columns = max(len(subs), 2)
        st.iframe(scene.house(["coal" if c["coal"] else "same" for c in subs], columns, nonce=f"{report['run_id']}-{p['fork']['id']}"), height=scene.HEIGHT)
        for col, c in zip(st.columns(columns), subs):
            with col:
                f = c["fork"]
                chimney(report, f"+ {f['label']}", c["reason"], c["result"], c["coal"], f"{COMPARED[c['compared']]} from the main chimney".replace("Same answer from", "Same answer as"),
                        f["id"], c["code"], f, f"{COMPARED[c['compared_parent']]} from the one above".replace("Same answer from", "Same answer as"))
    for c in p["dig"]["paths"]:
        if c["status"] != "ok":
            st.warning(f"Santa got stuck: {c['fork']['label']}.")


def friendly(e):
    if isinstance(e, sleigh.NothingToDig):
        st.info(str(e))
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

    if st.button("Scout the chimneys", type="primary", disabled=busy or not (question and csv)):
        st.session_state.pop("plan", None)
        start(Job("scout", [("main", "Main chimney")], note="Santa is scouting. A busy AI model can take a few minutes.",
                  work=lambda progress: {"csv": str(csv), "question": question, **sleigh.plan(csv, question, progress=progress)}))

    planned = st.session_state.get("plan")
    if not planned or (planned["csv"], planned["question"]) != (str(csv), question):
        return
    st.subheader("Which chimneys should Santa try?")
    run_id, chosen = planned["baseline"]["run_id"], []
    if not planned["options"]:
        st.info("Santa found no risky choices in this data, so there is only the main chimney.")
    for o in planned["options"]:
        if o["fork"]["kind"] == "ai":
            tag = " :violet-badge[✨ AI-proposed]"
        else:
            tag = ""
        if st.checkbox(f"**{o['fork']['label']}**: {o['reason']}{tag}", value=o["picked"], key=f"{run_id}-{o['fork']['id']}", disabled=busy):
            chosen.append((o["fork"]["id"], o["fork"]["label"]))
    if st.button("Send the sleigh 🛷", type="primary", disabled=busy):
        ids = [i for i, _ in chosen]
        start(Job("send", [("main", "Main chimney"), *chosen], note="The deeper Santa gets, the closer that chimney is to an answer.",
                  work=lambda progress: sleigh.ride(planned, csv, ids, progress=progress)))


st.title("🎅 Santa's Forks")
reports = {r["run_id"]: r for r in sleigh.load_reports()}
if "go_to" in st.session_state:
    st.session_state.ride = st.session_state.pop("go_to")
elif "ride" not in st.session_state:
    st.session_state.ride = next(iter(reports), NEW)
asked = [r["question"] for r in reports.values()]
names = {k: r["question"] + (f" ({k[4:6]}/{k[6:8]} {k[9:11]}:{k[11:13]})" if asked.count(r["question"]) > 1 else "")
         for k, r in reports.items()}  # the radio mixes up options that read the same
with st.sidebar:
    st.header("Sleigh rides")
    current = st.radio("Sleigh rides", [NEW, *reports], key="ride", label_visibility="collapsed",
                       format_func=lambda k: "➕ New ride" if k == NEW else names[k])
    if current != NEW and not st.session_state.get("job") and reports[current]["paths"]:
        st.divider()
        if st.button("Preview the wait", help="Acts out this saved ride in about 20 seconds. Nothing is sent to Gemini or Archil."):
            r = reports[current]
            titles = [(p["fork"]["id"], p["fork"]["label"]) for p in r["paths"] if p["status"] == "ok"]
            st.session_state.go_to = NEW
            start(Job("preview", [("main", "Main chimney"), *titles], rehearse(r), note="Preview of a saved ride, sped up."))
if current == NEW:
    new_ride()
else:
    show(reports[current])
