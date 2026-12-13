"""Record the demo video: the real app in recording mode, the Gemini voiceover and English captions.

    python scripts/make_video.py        # writes video/santas_forks_demo.mp4 and video/santas_forks_demo.srt
    python scripts/make_video.py --intro a.mp4 --outro b.mp4 --shorten 5:2 7:2 --name santas_forks_demo_v2

--intro plays before section 1 and crossfades into it; --outro fades in over the quiet end of section 8, so it adds
no time. --shorten takes seconds off the quiet end of a section, to make room for the intro. The clips' own sound
is left out unless you add --sound: then the intro's sound fades out before the narration starts, the outro's
comes in after it ends, and the mix is brought to about -16 LUFS with the voice on top.

Needs the eight WAVs from scripts/make_voiceover.py, Playwright (pip install playwright) with Microsoft Edge,
ffmpeg with libx264 (on PATH, or FFMPEG=path), and gh, which renders the README section with GitHub's Markdown API.
It starts its own copy of the app with DEMO_ONLY=1, so nothing calls Gemini or Archil. Every frame is a screenshot
of the real page; a pointer and gold outlines are drawn on top to show where to look while the narration speaks.
Each section takes exactly its slot in docs/video_script.md; the narration starts at the start of its slot.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
import urllib.request
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from make_voiceover import OUT as VOICE, seconds, sections  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "video"
FPS, W, H = 30, 1440, 810  # drawn at 4/3, so every frame is 1920x1080
PORT = 8505
TOP = 112  # just below the sticky chapter bar

OVERLAY = """() => {
  if (document.getElementById('sf-cur')) return;
  const css = document.createElement('style');
  css.textContent = `#sf-cur {position:fixed; left:0; top:0; width:30px; height:30px; z-index:2147483647; pointer-events:none;}
    #sf-ring {position:fixed; z-index:2147483646; pointer-events:none; border:3px solid #ffd166; border-radius:50%; opacity:0;}
    .sf-box {position:fixed; z-index:2147483645; pointer-events:none; border:3px solid #ffd166; border-radius:10px;
      box-shadow:0 0 0 4px rgba(255,209,102,.22), 0 0 20px rgba(255,209,102,.45);}`;
  document.head.appendChild(css);
  const cur = document.createElement('div');
  cur.id = 'sf-cur';
  cur.innerHTML = '<svg viewBox="0 0 24 24" width="30" height="30"><path d="M3 2 L3 20 L8 15.5 L11.5 22.5 L14.6 21 L11.2 14.2 L18 14 Z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  const ring = document.createElement('div');
  ring.id = 'sf-ring';
  document.body.append(cur, ring);
}"""

FIND = """([css, text]) => {
  const el = [...document.querySelectorAll(css)].find(e => e.getBoundingClientRect().width > 0 && (!text || e.textContent.includes(text)));
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return [r.x, r.y, r.width, r.height];
}"""

COLUMN = """title => {
  const h = [...document.querySelectorAll('.card h4')].find(e => e.textContent.trim() === title);
  if (!h) return null;
  const col = h.closest('[data-testid="stColumn"]');
  const rs = [...col.querySelectorAll('.card, .ans, .num, .name, .tag')].map(e => e.getBoundingClientRect()).filter(r => r.width);
  const x = Math.min(...rs.map(r => r.x)), y = Math.min(...rs.map(r => r.y));
  return [x, y, Math.max(...rs.map(r => r.right)) - x, Math.max(...rs.map(r => r.bottom)) - y];
}"""


def ease(t):
    return t * t * (3 - 2 * t)


class Film:
    """Frames go straight to ffmpeg. A still holds by sending the same frame again."""

    def __init__(self, page, pipe):
        self.pg, self.pipe, self.n, self.last = page, pipe, 0, None
        self.x, self.y, self.late = 60.0, 400.0, []
        self.anim = None  # (frame, first video frame, last video frame): a fireplace playing while the rest goes on

    def use(self, page):
        self.pg = page
        page.evaluate(OVERLAY)
        self.place(self.x, self.y)

    def snap(self):
        if self.anim:
            inner, first, last = self.anim
            k = min(self.n - first, last - first)  # step it by the clock of the video, not of this computer
            inner.evaluate("t => document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; })", k * 1000 / FPS)
            if self.n >= last:
                inner.evaluate("() => document.getAnimations().forEach(a => a.play())")
                self.anim = None
        self.last = self.pg.screenshot(type="jpeg", quality=93)
        self.put(1)

    def put(self, k):
        for _ in range(k):
            self.pipe.write(self.last)
        self.n += k

    def now(self):
        return self.n / FPS

    def until(self, t, why=""):
        k = round(t * FPS) - self.n
        if k < 0:
            self.late.append(f"{why or 'a step'} ended {-k / FPS:.1f} s after {t:.1f} s")
            return
        if self.last is None:
            self.snap()
            k -= 1
        while self.anim and k > 0:
            self.snap()
            k -= 1
        if k > 0:
            self.put(k)

    # --- the pointer and the outlines
    def place(self, x, y):
        self.x, self.y = x, y
        self.pg.evaluate("([x, y]) => { const c = document.getElementById('sf-cur'); c.style.left = (x - 3) + 'px'; c.style.top = (y - 2) + 'px'; }", [x, y])

    def move(self, x, y, dur=0.6, hover=True):
        x0, y0 = self.x, self.y
        steps = max(1, round(dur * FPS))
        for k in range(1, steps + 1):
            e = ease(k / steps)
            self.place(x0 + (x - x0) * e, y0 + (y - y0) * e)
            self.snap()
        if hover:
            self.pg.mouse.move(x, y)  # a real hover, so the page shows its own hover colours

    def along(self, points, dur=0.8):
        """Follow a curve: the sleigh route's dashed lines."""
        steps = max(1, round(dur * FPS))
        for k in range(1, steps + 1):
            self.place(*points[min(len(points) - 1, round(ease(k / steps) * (len(points) - 1)))])
            self.snap()

    def ring(self):
        for k in range(10):
            size, alpha = 12 + 4.5 * k, 1 - k / 10
            self.pg.evaluate("([x, y, s, a]) => { const r = document.getElementById('sf-ring'); Object.assign(r.style, "
                             "{left: (x - s / 2) + 'px', top: (y - s / 2) + 'px', width: s + 'px', height: s + 'px', opacity: a}); }",
                             [self.x, self.y, size, alpha])
            self.snap()
        self.pg.evaluate("() => document.getElementById('sf-ring').style.opacity = 0")

    def box(self, *rects, pad=8):
        self.clear(snap=False)
        self.pg.evaluate("""([rs, p]) => rs.forEach(([x, y, w, h]) => { const b = document.createElement('div'); b.className = 'sf-box';
            Object.assign(b.style, {left: (x - p) + 'px', top: (y - p) + 'px', width: (w + 2 * p) + 'px', height: (h + 2 * p) + 'px'});
            document.body.appendChild(b); })""", [[r for r in rects if r], pad])
        self.snap()

    def clear(self, snap=True):
        self.pg.evaluate("() => document.querySelectorAll('.sf-box').forEach(b => b.remove())")
        if snap:
            self.snap()

    # --- the page
    def find(self, css, text=""):
        return self.pg.evaluate(FIND, [css, text])

    def column(self, title):
        return self.pg.evaluate(COLUMN, title)

    def to(self, rect, dx=0.5, dy=0.5, dur=0.6, hover=True):
        self.move(rect[0] + rect[2] * dx, rect[1] + rect[3] * dy, dur, hover)

    def scroll_by(self, delta, dur=0.7):
        top = self.pg.evaluate("() => document.querySelector('.stMain').scrollTop")
        steps = max(1, round(dur * FPS))
        for k in range(1, steps + 1):
            self.pg.evaluate("y => document.querySelector('.stMain').scrollTop = y", top + delta * ease(k / steps))
            self.snap()
        self.pg.wait_for_timeout(150)

    def fireplace(self, index):
        b = self.pg.locator("iframe").nth(index).bounding_box()
        return [b["x"], b["y"], b["width"], b["height"]]

    def chapter(self, name, fireplace=None):
        """Click the chapter bar, as the script says, and glide to where the link goes, or on to that fireplace."""
        self.clear(snap=False)
        self.to(self.find(f'.steps a[href="#ch-{name}"]'), dur=0.5)
        self.ring()
        if fireplace is None:
            self.scroll_by(self.find(f"#ch-{name}")[1] - 128)
        else:
            self.scroll_by(self.fireplace(fireplace)[1] - TOP)

    def open_story(self, title, wait_for):
        self.clear(snap=False)
        self.to(self.find('[data-testid="stSidebar"] button', title), dx=0.3, dur=0.6, hover=False)
        self.ring()
        # The button's own click, without the real mouse: a hover there leaves the question's tooltip over the page
        self.pg.evaluate("t => [...document.querySelectorAll('[data-testid=stSidebar] button')].find(b => b.textContent.includes(t)).click()", title)
        self.pg.get_by_text(wait_for).first.wait_for(timeout=60000)
        self.pg.mouse.move(W * 0.62, H * 0.42)  # off the list and out of focus, so its tooltip is gone
        self.pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        self.pg.wait_for_timeout(2500)
        self.pg.evaluate("() => document.querySelector('.stMain').scrollTop = 0")
        self.pg.wait_for_timeout(300)
        self.use(self.pg)
        self.snap()
        self.move(W * 0.62, H * 0.42, 0.4, hover=False)

    def replay(self, index, seconds_long):
        frame = self.pg.locator("iframe").nth(index)
        box = frame.bounding_box()
        inner = frame.element_handle().content_frame()
        b = inner.evaluate("() => { const r = [...document.querySelectorAll('button')].find(b => /Replay/.test(b.textContent)).getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
        self.move(box["x"] + b[0] + b[2] / 2, box["y"] + b[1] + b[3] / 2, 0.5)
        self.ring()
        inner.evaluate("() => [...document.querySelectorAll('button')].find(b => /Replay/.test(b.textContent)).click()")
        self.anim = (inner, self.n, self.n + round(seconds_long * FPS))  # plays on while the pointer moves
        return box


def server():
    exe = ROOT / ".venv" / "Scripts" / "streamlit.exe"
    exe = str(exe) if exe.exists() else shutil.which("streamlit")
    log = open(VIDEO / "app.log", "w")
    proc = subprocess.Popen([exe, "run", "app.py", "--server.port", str(PORT), "--server.headless", "true",
                             "--browser.gatherUsageStats", "false", "--client.toolbarMode", "minimal"],
                            cwd=ROOT, env={**os.environ, "DEMO_ONLY": "1"}, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{PORT}", timeout=2)
            return proc
        except OSError:
            time.sleep(1)
    proc.kill()
    sys.exit("The app did not start; see video/app.log")


def readme_page() -> Path:
    """The README's "Does it work?" section up to its bold summary, rendered by GitHub's own Markdown API."""
    text = (ROOT / "README.md").read_text("utf-8")
    part = re.search(r"^## Does it work\?\n.*?\*\*A self-checking AI[^\n]*", text, re.M | re.S)[0]
    html = subprocess.run(["gh", "api", "markdown", "-f", f"text={part}", "-f", "mode=gfm"], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout
    page = VIDEO / "readme_section.html"
    page.write_text(f"""<!DOCTYPE html><meta charset="utf-8"><style>
body {{margin:0; background:#fff; color:#1f2328; font:19px/1.5 -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;}}
.top {{border-bottom:1px solid #d1d9e0; background:#f6f8fa; padding:12px 32px; font-weight:600; font-size:14px;}}
main {{max-width:1360px; margin:0 auto; padding:8px 32px;}}
h2 {{font-size:1.5em; border-bottom:1px solid #d1d9e0; padding-bottom:.3em; margin:24px 0 16px;}}
a {{color:#0969da; text-decoration:none;}} p {{margin:0 0 16px;}}
table {{border-collapse:collapse; margin:0 0 16px;}} th, td {{border:1px solid #d1d9e0; padding:6px 13px;}}
th {{font-weight:600;}} tr:nth-child(2n) {{background:#f6f8fa;}}
</style><div class="top">README.md</div><main>{html}</main>""", "utf-8")
    return page


def narration(parts, starts, end):
    """One WAV with each section at the start of its slot."""
    with wave.open(str(VOICE / f"{parts[0][0]}.wav")) as w:
        kind = w.getparams()
    rate, width = kind.framerate, kind.sampwidth
    audio = bytearray(round(end * rate) * width)
    for (name, _, _), start in zip(parts, starts):
        with wave.open(str(VOICE / f"{name}.wav")) as w:
            if w.getparams()[:3] != kind[:3]:
                sys.exit(f"{name}.wav has another audio format")
            data = w.readframes(w.getnframes())
        at = round(start * rate) * width
        audio[at:at + len(data)] = data
    out = VIDEO / "narration.wav"
    with wave.open(str(out), "wb") as w:
        w.setparams(kind)
        w.writeframes(bytes(audio))
    return out


def captions(parts, starts, lengths, shift=0.0) -> str:
    """Sentence by sentence, timed by where each falls in its section's narration."""
    stamp = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{round(t % 1 * 1000) % 1000:03d}"
    out, n = [], 0
    for (_, _, text), start, length in zip(parts, starts, lengths):
        chunks = []
        for s in re.split(r"(?<=[.?!])\s+", text):
            while len(s) > 84:
                cut = s.rfind(", ", 0, 84)
                cut = cut + 1 if cut > 20 else s.rfind(" ", 0, 84)
                chunks.append(s[:cut].strip())
                s = s[cut:].strip()
            chunks.append(s)
        pos = 0
        for c in chunks:
            begin = text.index(c, pos)
            pos = begin + len(c)
            n += 1
            a, b = shift + start + length * begin / len(text), shift + start + length * pos / len(text)
            out.append(f"{n}\n{stamp(a)} --> {stamp(b)}\n" + "\n".join(textwrap.wrap(c, 42)) + "\n")
    return "\n".join(out)


XFADE = 0.5  # seconds the intro and the app crossfade


def finish(ffmpeg, body, out, end, intro=None, outro=None):
    """Put the intro before the recording and the outro over its quiet end, both scaled to 1920x1080 and silent."""
    fit = "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"
    inputs, chains, video = ["-i", str(body)], ["[0:v]format=yuv420p,setsar=1[b0]"], "b0"
    shift = 0.0
    if outro:
        length = min(4.0, seconds_of(ffmpeg, outro))
        at = end - length
        inputs += ["-i", str(outro)]
        chains.append(f"[{len(inputs) // 2 - 1}:v]trim=0:{length},setpts=PTS-STARTPTS+{at}/TB,{fit},format=yuva420p,"
                      f"fade=in:st={at}:d=0.6:alpha=1[o]")
        chains.append(f"[{video}][o]overlay=eof_action=pass[b1]")
        video = "b1"
    if intro:
        length = min(4.0 + XFADE, seconds_of(ffmpeg, intro))
        shift = length - XFADE
        inputs += ["-i", str(intro)]
        chains.append(f"[{len(inputs) // 2 - 1}:v]trim=0:{length},setpts=PTS-STARTPTS,{fit},format=yuv420p,settb=1/{FPS}[i]")
        chains.append(f"[{video}]fps={FPS},settb=1/{FPS}[bb]")  # xfade wants both on the same clock
        chains.append(f"[i][bb]xfade=transition=fade:duration={XFADE}:offset={shift}[b2]")
        video = "b2"
    delay = round(shift * 1000)
    chains.append(f"[0:a]adelay={delay}:all=1[a]")
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chains), "-map", f"[{video}]",
                    "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-b:a", "160k", "-movflags", "+faststart", str(out)], check=True)
    return shift


def add_sound(ffmpeg, video, out, intro, outro, narration_at, outro_at):
    """Keep the picture; mix the clips' own sound around the narration, never under it."""
    stereo = "aformat=sample_rates=48000:channel_layouts=stereo"
    start = max(0.0, narration_at - 0.8)
    chains = [f"[0:a]{stereo}[n]",
              f"[1:a]{stereo},atrim=0:{narration_at},asetpts=PTS-STARTPTS,afade=t=out:st={start}:d=0.8[i]",
              f"[2:a]{stereo},volume=4dB,afade=t=in:st=0:d=0.6,adelay={round(outro_at * 1000)}:all=1[o]",
              "[n][i][o]amix=inputs=3:normalize=0:duration=first,volume=3.5dB,alimiter=limit=0.84:level=false[a]"]
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(video), "-i", str(intro), "-i", str(outro),
                    "-filter_complex", ";".join(chains), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)


def seconds_of(ffmpeg, path) -> float:
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    h, m, sec = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
    return int(h) * 3600 + int(m) * 60 + float(sec)


def main():
    ap = argparse.ArgumentParser(description="Record the demo video.")
    ap.add_argument("--intro", type=Path)
    ap.add_argument("--outro", type=Path)
    ap.add_argument("--shorten", nargs="+", default=[], metavar="SECTION:SECONDS")
    ap.add_argument("--sound", action="store_true", help="keep the intro's and outro's own sound")
    ap.add_argument("--name", default="santas_forks_demo")
    args = ap.parse_args()
    cut = {int(a.split(":")[0]): float(a.split(":")[1]) for a in args.shorten}
    parts = [(name, slot - cut.get(i, 0), text) for i, (name, slot, text) in enumerate(sections(), 1)]
    lengths = [seconds(VOICE / f"{name}.wav") for name, _, _ in parts]
    starts = [sum(slot for _, slot, _ in parts[:i]) for i in range(len(parts))]
    end = starts[-1] + parts[-1][1]
    for (name, slot, _), length in zip(parts, lengths):
        if length > slot - 1:
            sys.exit(f"{name}.wav leaves under a second of its slot: cut a line marked 可刪, or shorten less")
    VIDEO.mkdir(exist_ok=True)

    def turn(i):
        """When section i's screen change may start: once the narration before it is over."""
        return starts[i - 1] + lengths[i - 1] + 0.4

    def cue(i, phrase, early=0.7):
        text = parts[i][2]
        return starts[i] + lengths[i] * text.index(phrase) / len(text) - early

    ffmpeg = os.getenv("FFMPEG") or shutil.which("ffmpeg") or sys.exit("ffmpeg not found: put it on PATH or set FFMPEG")
    audio = narration(parts, starts, end)
    readme = readme_page()
    final = VIDEO / f"{args.name}.mp4"
    out = VIDEO / f"{args.name}_app.mp4" if args.intro or args.outro else final
    enc = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                            "-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)],
                           stdin=subprocess.PIPE)
    app = server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "msedge"))
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1920 / W)
            pg = ctx.new_page()
            pg.goto(f"http://localhost:{PORT}")
            pg.get_by_text("Files each branch added").wait_for(timeout=120000)
            pg.wait_for_timeout(6000)  # let the fireplaces finish their first play
            f = Film(pg, enc.stdin)
            f.use(pg)
            red = f.find('[data-testid="stSidebar"] button', "Red cards: yes or no")
            f.place(red[0] + 120, red[1] + 30)

            # 1. The problem
            f.snap()
            f.until(cue(0, "Are referees"))
            f.to(f.find(".wish b"), dx=0.62, dy=0.9)
            f.box(f.find(".wish b"))
            f.until(cue(0, "Twenty teams"))
            line = f.find(".wish span", "research teams")
            f.to(line, dx=0.8, dy=0.9)
            f.box(line)
            f.until(turn(1), "section 1")

            # 2. The first chimney and the rooftops
            f.chapter("first")
            f.until(cue(1, "The first one says yes"))
            num = f.find(".first .num")
            f.to(num, dx=0.75, dy=0.85)
            f.box(num, f.find(".first .ans"))
            f.until(cue(1, "But from the roof"))
            f.chapter("scout")
            f.until(cue(1, "Two of them"))
            rows = [f.pg.evaluate("i => { const r = [...document.querySelectorAll('.opts div')].filter(d => d.querySelector('.chip.ai'))[i].getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }", i) for i in (0, 1)]
            if rows[1][1] + rows[1][3] > H - 30:
                f.scroll_by(rows[1][1] + rows[1][3] - (H - 60), 0.5)
                rows = [f.pg.evaluate("i => { const r = [...document.querySelectorAll('.opts div')].filter(d => d.querySelector('.chip.ai'))[i].getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }", i) for i in (0, 1)]
            f.to(f.find(".chip.ai"), dur=0.5)
            f.box(*rows)
            f.until(turn(2), "section 2")

            # 3. Down the chimneys
            f.chapter("down", fireplace=0)
            f.replay(0, 7.2)
            for title, phrase in (("Control for position", "Compare players"), ("Control for physical traits", "Body size"),
                                  ("Control for league", "But compare within")):
                f.until(cue(2, phrase))
                col = f.column(title)
                f.to(col, dx=0.7, dy=0.55, dur=0.5)
                f.box(col)
            f.until(turn(3), "section 3")

            # 4. Dig deeper
            f.chapter("dig", fireplace=1)
            frame = f.replay(1, 5.5)
            for title, phrase in (("Control for league + Control for position", "Position?"),
                                  ("Control for league + Count red_cards", "Counting every card"),
                                  ("Control for league + Account for games", "Count the games")):
                f.until(cue(3, phrase))
                col = f.column(title)
                if title.endswith("games"):  # the script: point at the gift on the right
                    f.move(frame["x"] + frame["width"] * 5 / 6, frame["y"] + frame["height"] * 0.62, 0.5)
                else:
                    f.to(col, dx=0.7, dy=0.55, dur=0.5)
                f.box(col)
            f.until(turn(4), "section 4")

            # 5. Why Archil
            f.chapter("route")
            img = pg.evaluate(
                "() => { const i = [...document.querySelectorAll('[data-testid=stImage] img')].find(i => i.src.startsWith('data:image/svg')); const r = i.getBoundingClientRect(); return [r.x, r.y, r.width, r.height, i.naturalWidth, i.naturalHeight]; }")
            if img[1] + img[3] > H - 10:
                f.scroll_by(img[1] + img[3] - (H - 30), 0.5)
                img = pg.evaluate("() => { const i = [...document.querySelectorAll('[data-testid=stImage] img')].find(i => i.src.startsWith('data:image/svg')); const r = i.getBoundingClientRect(); return [r.x, r.y, r.width, r.height, i.naturalWidth, i.naturalHeight]; }")
            sx, sy = img[2] / img[4], img[3] / img[5]
            at = lambda x, y: (img[0] + x * sx, img[1] + y * sy)
            mid = img[5] / 2
            row_y = lambda i: 42 + i * 64
            label = lambda i, level: (img[0] + (430 + 110 * level + 44) * sx, img[1] + (row_y(i) - 20) * sy, 330 * sx, 42 * sy)

            def curve(p0, p1, p2, p3, n=24):
                return [at(*[(1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d
                             for a, b, c, d in zip(p0, p1, p2, p3)]) for t in (k / n for k in range(n + 1))]

            f.until(cue(4, "We take one checkpoint"))
            f.move(*at(200, mid), 0.6)
            f.box((img[0] + 120 * sx, img[1] + (mid - 16) * sy, 160 * sx, 72 * sy))
            f.until(cue(4, "every extra chimney"))
            firsts = [1, 5, 6]  # rows of the chimneys that ran from the first checkpoint: league, position, physical traits
            for i in firsts:
                f.place(*at(200, mid))
                f.along(curve((211, mid), (320, mid), (320, row_y(i)), (430, row_y(i))), 0.7)
                f.box(label(i, 0))
            f.until(cue(4, "The paths run side by side"))
            f.box(*[label(i, 0) for i in firsts])
            f.until(cue(4, "And when you dig"))
            f.move(*at(452, row_y(1) + 34), 0.5)
            for i in (2, 3, 4):
                f.place(*at(452, row_y(1) + 34))
                f.along(curve((452, row_y(1) + 34), (452, row_y(i)), (480, row_y(i)), (540, row_y(i))), 0.5)
            f.box(*[label(i, 1) for i in (2, 3, 4)])
            f.until(turn(5), "section 5")

            # 6. When an answer holds
            f.open_story("Mortgages: income and denials", "18.6%")
            f.until(cue(5, "Do mortgage"))
            line = f.find(".wish span", "18.6%")
            f.to(line, dx=0.6, dy=0.9)
            f.box(line)
            f.until(cue(5, "Five other choices", 1.5))  # all five gifts at once: the story's own count in the list
            entry = f.find('[data-testid="stSidebar"] button', "Mortgages: income and denials")
            f.to(entry, dx=0.6, dy=0.75, dur=0.5, hover=False)  # a hover would put the question's tooltip over the page
            f.box(entry, pad=4)
            f.until(cue(5, "Controlling for", 0.2))  # keep "all 5" outlined until "five gifts" has been said
            f.chapter("down", fireplace=0)
            f.until(cue(5, "Controlling for", 0.3))
            dti, first = f.column("Control for debt_to_income"), f.column("First chimney")
            f.to(dti, dx=0.7, dy=0.6, dur=0.5)
            f.box(first, dti)
            f.until(turn(6), "section 6")

            # 7. Does it work? The README, as GitHub renders it
            doc = ctx.new_page()
            doc.goto(readme.as_uri())
            f.use(doc)
            f.clear()
            f.until(cue(6, "four of them in real", 0.3))
            cell = lambda r, c: doc.evaluate("([r, c]) => { const e = document.querySelectorAll('tbody tr')[r].children[c].getBoundingClientRect(); return [e.x, e.y, e.width, e.height]; }", [r, c])
            table = doc.evaluate("() => { const e = document.querySelector('table').getBoundingClientRect(); return [e.x, e.y, e.width, e.height]; }")
            if table[1] + table[3] > H - 20:
                doc.evaluate("y => window.scrollBy(0, y)", table[1] + table[3] - (H - 40))
                f.snap()
            row = lambda r: doc.evaluate("r => { const e = document.querySelectorAll('tbody tr')[r].getBoundingClientRect(); return [e.x, e.y, e.width, e.height]; }", r)
            f.to(row(0), dx=0.2, dur=0.5)
            f.box(row(0), row(1))
            for phrase, cells in (("Santa's Forks warned", [(0, 1), (2, 1), (4, 1)]), ("with no false alarms", [(0, 3), (2, 3), (4, 3)]),
                                  ("The same AI", [(1, 1), (3, 1), (5, 1)]), ("it got four more right", [(1, 2), (3, 2), (5, 2)])):
                f.until(cue(6, phrase))
                rects = [cell(r, c) for r, c in cells]
                f.to(rects[0], dx=0.8, dy=0.7, dur=0.5)
                f.box(*rects, pad=4)
            f.until(turn(7), "section 7")

            # 8. Close
            f.use(pg)
            f.open_story("Red cards: yes or no", "29 research teams")
            f.chapter("report")
            f.until(cue(7, "Santa's Forks won't"))
            bottom = f.find(".report .bottom")
            f.to(bottom, dx=0.85, dy=0.8)
            f.box(bottom)
            f.until(cue(7, "and hands you", 0.5))
            button = f.find("button", "Download report")
            f.to(button, dur=0.5)
            f.box(button, bottom, pad=6)
            f.ring()
            with pg.expect_download():
                pg.mouse.click(f.x, f.y)
            f.snap()
            f.until(end - 1 / FPS, "section 8")
            f.snap()
            browser.close()
    finally:
        enc.stdin.close()
        enc.wait()
        app.terminate()
        app.wait(timeout=30)
    shift = 0.0
    if out != final:
        shift = finish(ffmpeg, out, final, end, args.intro, args.outro)
        out.unlink()
        if args.sound and args.intro and args.outro:
            silent = final.with_name(final.stem + "_silent.mp4")
            final.replace(silent)
            add_sound(ffmpeg, silent, final, args.intro, args.outro, shift, shift + end - min(4.0, seconds_of(ffmpeg, args.outro)))
            silent.unlink()
    (VIDEO / f"{args.name}.srt").write_text(captions(parts, starts, lengths, shift), "utf-8")
    for line in f.late:
        print("late:", line)
    print(f"{final.relative_to(ROOT)}: {seconds_of(ffmpeg, final):.1f} s, {final.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
