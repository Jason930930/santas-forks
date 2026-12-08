"""streamlit run app.py"""
import hashlib
from html import escape
from pathlib import Path

import streamlit as st

from santa import forks as fk
from santa import scene, sleigh
from santa.engine import CACHE

ROOT = Path(__file__).resolve().parent
UPLOAD = "Upload my own CSV"
SAMPLES = {  # name: (file, question)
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


def chimney(report, title, why, result, coal, compared, path_id, code, prep=None):
    cls = " coal" if coal else ""
    st.html(f'<div class="card"><h4>{escape(title)}</h4><p>{escape(why)}</p></div>')
    st.html(f'<p class="ans">{VERDICTS[fk.verdict(result)]}</p><p class="tag{cls}">{escape(compared)}</p>')
    value, name = result["metric_value"], escape(result["metric_name"])
    number = f"{value:+,.0f}" if abs(value) >= 1000 else f"{value:+.3g}"
    st.html(f'<p class="name" title="{name}">{name}</p><p class="num">{number}</p>')
    st.caption(f"{p_text(result['p_value'])} · {result['n']} rows")
    chart = sleigh.chart_path(report["run_id"], path_id)
    if chart:
        st.image(str(chart))
    st.html(f'<p class="say">{escape(result.get("conclusion", ""))}</p>')
    with st.expander("How it was done"):
        if prep:
            st.caption("The one change to the data")
            st.code(prep, language="python")
        st.caption("Analysis script")
        st.code(code, language="python", height=240)


def route_map(report):
    paths = report["paths"]
    rows = [("main", "main disk", False, "ok")] + [
        (p["fork"]["label"], p["branch"], p.get("coal", False), p["status"]) for p in paths]
    step, height = 64, 64 * len(rows) + 20
    mid = height / 2
    out = [f'<svg width="900" height="{height}" viewBox="0 0 900 {height}" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">',
           f'<text x="30" y="{mid + 12}" font-size="36">🛷</text>',
           f'<line x1="78" y1="{mid}" x2="190" y2="{mid}" stroke="#8fb3d9" stroke-width="3"/>',
           f'<circle cx="200" cy="{mid}" r="11" fill="#f4f8ff"/>',
           f'<text x="200" y="{mid + 34}" fill="#b9c7da" font-size="13" text-anchor="middle">checkpoint</text>',
           f'<text x="200" y="{mid + 50}" fill="#8296b0" font-size="11" text-anchor="middle">{escape(report["checkpoint"] or "")}</text>']
    for i, (label, sub, coal, status) in enumerate(rows):
        y = 42 + i * step
        color = "#8296b0" if status != "ok" else "#e0a93b" if coal else "#7fb685"
        icon = (f'<text x="438" y="{y + 9}" font-size="26">⚠️</text>' if status != "ok" else
                f'<g transform="translate(452 {y + 1}) scale(.6)">{scene.COAL if coal else scene.GIFT}</g>')
        label = "Main chimney" if i == 0 else label
        out.append(f'<path d="M211 {mid} C 320 {mid}, 320 {y}, 430 {y}" fill="none" stroke="{color}" stroke-width="3" '
                   f'stroke-dasharray="{"none" if i == 0 else "8 5"}"/>{icon}'
                   f'<text x="480" y="{y - 2}" fill="#fff" font-size="16">{escape(label)}</text>'
                   f'<text x="480" y="{y + 17}" fill="#8296b0" font-size="12">{escape(sub)}</text>')
    st.image("".join(out) + "</svg>", width="stretch")  # st.html would strip the SVG


def show(report):
    cls, head, text = summary(report)
    st.subheader(report["question"])
    st.html(f'<div class="sum {cls}"><b>{escape(head).replace("🪨", '<i class="lump">🪨</i>')}</b><span>{escape(text)}</span></div>')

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
                            f["id"], p["code"], f["prep"])
    for p in report["paths"]:
        if p["status"] != "ok":
            st.warning(f"Santa got stuck: {p['fork']['label']}. It is left out of the count. Send the sleigh again to retry.")
            with st.expander("What went wrong"):
                st.code(p["error"] or "")

    if report["checkpoint"]:
        st.subheader("Sleigh route")
        st.caption("Each extra chimney is a real Archil branch from one checkpoint, so no path can touch another's files.")
        route_map(report)
        with st.expander("Files each branch added"):
            for p in ok:
                st.markdown(f"**{escape(p['fork']['label'])}** · `{p['branch']}` · `{p['branch_disk']}`")
                st.code("\n".join(f"+ {f}" for f in p["files"]), language=None)


def friendly(e):
    st.error("The sleigh could not finish. If the free AI model is busy, wait a minute and try again.")
    with st.expander("Details"):
        st.code(f"{type(e).__name__}: {e}"[:1500])


def new_ride():
    st.html('<p class="lede">An AI analyst quietly makes choices for you, like what to do with outliers. One small choice can '
            "flip the answer. Santa tries each choice down its own chimney, so you can see which ones matter.</p>")
    source = st.radio("Data", [*SAMPLES, UPLOAD], horizontal=True)
    up = None
    if source == UPLOAD:
        up = st.file_uploader("CSV file", type="csv")
        st.caption("Use public or anonymous data: the column names and first rows go to Google's free Gemini tier, "
                   "which may use them to improve its products.")
    sample, example = SAMPLES.get(source, (None, ""))
    question = st.text_input("Your question, in any language", placeholder=example).strip() or example
    if up:
        data = up.getvalue()
        csv = CACHE / "uploads" / f"{hashlib.sha256(data).hexdigest()[:12]}-{sleigh.safe_name(up.name)}"
        if not csv.exists():
            sleigh.save(csv, data)
    else:
        csv = ROOT / "data" / sample if sample else None

    if st.button("Scout the chimneys", type="primary", disabled=not (question and csv)):
        st.session_state.pop("plan", None)
        try:
            with st.spinner("Reading the data and finding choices that could change the answer. This can take a few minutes."):
                st.session_state.plan = {"csv": str(csv), "question": question, **sleigh.plan(csv, question)}
        except Exception as e:
            friendly(e)

    planned = st.session_state.get("plan")
    if not planned or (planned["csv"], planned["question"]) != (str(csv), question):
        return
    st.subheader("Which chimneys should Santa try?")
    run_id, ids = planned["baseline"]["run_id"], []
    if not planned["options"]:
        st.info("Santa found no risky choices in this data, so there is only the main chimney.")
    for o in planned["options"]:
        if st.checkbox(f"**{o['fork']['label']}**: {o['reason']}", value=o["picked"], key=f"{run_id}-{o['fork']['id']}"):
            ids.append(o["fork"]["id"])
    if st.button("Send the sleigh 🛷", type="primary"):
        try:
            with st.spinner("Going down the chimneys. This can take a few minutes."):
                report = sleigh.ride(planned, csv, ids)
        except Exception as e:
            friendly(e)
            return
        st.session_state.go_to = report["run_id"]
        st.rerun()


st.title("🎅 Santa's Forks")
reports = {r["run_id"]: r for r in sleigh.load_reports()}
NEW = "new"
if "go_to" in st.session_state:
    st.session_state.ride = st.session_state.pop("go_to")
elif "ride" not in st.session_state:
    st.session_state.ride = next(iter(reports), NEW)
with st.sidebar:
    st.header("Sleigh rides")
    current = st.radio("Sleigh rides", [NEW, *reports], key="ride", label_visibility="collapsed",
                       format_func=lambda k: "➕ New ride" if k == NEW else reports[k]["question"])
if current == NEW:
    new_ride()
else:
    show(reports[current])
