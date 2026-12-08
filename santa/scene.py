"""The animated house: Santa flies over, and each gift or lump of coal drops down its chimney and out of the fireplace."""

HEIGHT = 432
GIFT = (
    '<rect x="-21" y="-9" width="42" height="31" rx="2" fill="#d63a34"/><rect x="-24" y="-16" width="48" height="11" rx="2" fill="#ef5148"/>'
    '<rect x="-5" y="-16" width="10" height="38" fill="#ffd35c"/>'
    '<path d="M0 -16C-6 -32 -22 -29 -16 -20C-13 -16 -6 -16 0 -16C6 -32 22 -29 16 -20C13 -16 6 -16 0 -16Z" fill="#ffd35c" stroke="#d99b1c" stroke-width="1.5"/>'
)
COAL = (
    '<path d="M-24 10L-19 -10L-6 -21L12 -18L24 -3L21 16L4 23L-15 20Z" fill="#14161b" stroke="#8b93a1" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M-19 -10L-6 -21L12 -18L1 -6Z" fill="#4a505c"/><path d="M12 -18L24 -3L8 4L1 -6Z" fill="#31363f"/>'
    '<path d="M-19 -10L1 -6L-6 12L-24 10Z" fill="#23272f"/><path d="M8 4L24 -3L21 16L4 23Z" fill="#1b1e24"/>'
)
FLIGHT = 4.5  # seconds for the sleigh to cross
LABELS = {"main": "Main answer", "same": "Same answer", "coal": "Answer changed"}

CSS = """
*{box-sizing:border-box} body{margin:0;overflow:auto hidden;background:transparent;font-family:"Source Sans Pro","Segoe UI",sans-serif}
.house{position:relative;height:HEIGHTpx;overflow:hidden;border-radius:14px;background:
 linear-gradient(#0b1730 0,#1b3861 92px,#f4f8ff 92px,#dfe9f8 106px,#5b2a26 106px,#43201e 118px,#3b2630 118px,#2d1d28 344px,#6b4329 344px,#4a2d1b 100%)}
.snow{position:absolute;inset:0 0 auto 0;height:92px;background-image:radial-gradient(circle,#fff 1.4px,transparent 2px),radial-gradient(circle,#ffffffb0 1px,transparent 1.6px);
 background-size:74px 92px,46px 46px;animation:snow 7s linear infinite}
@keyframes snow{to{background-position:30px 92px,-20px 92px}}
.row{position:absolute;inset:0;display:grid;column-gap:16px}
.row svg{width:100%;height:HEIGHTpx;overflow:visible;display:block}
.sleigh{position:absolute;top:0;left:-18%;font-size:30px;white-space:nowrap;line-height:38px;animation:fly FLIGHTs .3s linear both}
.sleigh i{display:inline-block;font-style:normal;transform:translateX(-50%) scaleX(-1)}
.sleigh b{position:relative;font-weight:400}.sleigh b:after{content:"🎅";position:absolute;left:9px;top:-13px;font-size:20px}
@keyframes fly{to{left:118%}}
.a{animation:fall .9s var(--t) cubic-bezier(.5,0,.9,.6) both}
@keyframes fall{0%{transform:translate(110px,20px) scale(.5) rotate(-12deg);opacity:0}8%{opacity:1}
 96%{opacity:1}100%{transform:translate(110px,316px) scale(.8) rotate(8deg);opacity:0}}
.b{animation:out .9s calc(var(--t) + .85s) both}
@keyframes out{0%{transform:translate(110px,314px) scale(.8);opacity:0}6%{transform:translate(110px,316px) scale(.8);opacity:1}
 25%{transform:translate(110px,316px) scale(.8)}65%{transform:translate(110px,352px) scale(1.5)}82%{transform:translate(110px,376px) scale(1.3)}
 100%{transform:translate(110px,370px) scale(1.4)}}
.late{animation:show .5s calc(var(--t) + 1.7s) both}@keyframes show{from{opacity:0}}
.flame{transform-origin:110px 340px;animation:flick .7s ease-in-out infinite alternate}.flame.f2{animation-duration:.5s}
@keyframes flick{from{transform:scale(1,.9) skewX(-3deg)}to{transform:scale(.94,1.1) skewX(3deg)}}
.dies{animation:die .5s calc(var(--t) + .85s) both}@keyframes die{to{opacity:0}}
.puff{opacity:0;animation:puff 2.6s calc(var(--t) + var(--d)) ease-out infinite}
@keyframes puff{0%{transform:translate(0,0);opacity:0}15%{opacity:.75}100%{transform:translate(var(--x),-92px);opacity:0}}
.glow{animation:glow 1.6s ease-in-out infinite alternate}@keyframes glow{from{opacity:.55}}
.star{transform-box:fill-box;transform-origin:center;animation:star 1.3s var(--d) ease-in-out infinite alternate}
@keyframes star{from{transform:scale(.3);opacity:.2}}
button{position:absolute;right:10px;top:8px;border:1px solid #ffffff55;border-radius:8px;background:#0b1730cc;color:#fff;font:600 13px inherit;padding:5px 10px;cursor:pointer}
button:hover,button:focus-visible{background:#c8473d}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-delay:0s!important;animation-iteration-count:1!important}.sleigh{display:none}}
""".replace("HEIGHT", str(HEIGHT)).replace("FLIGHT", str(FLIGHT))

# Shared by every chimney. `hole` is where a falling item can be seen: the sky, the open shaft and the fireplace.
DEFS = """<svg width="0" height="0" style="position:absolute"><defs>
<pattern id="brick" width="28" height="16" patternUnits="userSpaceOnUse"><rect width="28" height="16" fill="#8d352e"/>
 <path d="M0 .75H28M0 8.75H28M7 0V8M21 8V16" stroke="#5f211d" stroke-width="1.5"/></pattern>
<clipPath id="hole"><rect x="40" y="-20" width="140" height="78"/><rect x="86" y="50" width="48" height="156"/><path d="M62 344V270Q62 240 110 240Q158 240 158 270V344Z"/></clipPath>
<radialGradient id="warm"><stop offset="0" stop-color="#ffb84d" stop-opacity=".75"/><stop offset="1" stop-color="#ffb84d" stop-opacity="0"/></radialGradient>
<radialGradient id="cold"><stop offset="0" stop-color="#05070c" stop-opacity=".75"/><stop offset="1" stop-color="#05070c" stop-opacity="0"/></radialGradient>
</defs></svg>"""

FIRE = ('<g class="flame"><path d="M80 340C70 312 92 306 92 280C108 296 106 306 112 296C118 284 116 274 122 266C124 290 150 306 140 340Z" fill="#f0682c"/></g>'
        '<g class="flame f2"><path d="M91 340C84 320 102 314 104 296C112 308 112 314 118 304C120 318 136 322 129 340Z" fill="#ffc94d"/></g>')
LOGS = ('<rect x="74" y="331" width="72" height="11" rx="5.5" fill="#5a351e"/><rect x="84" y="324" width="52" height="10" rx="5" fill="#70452a"/>')
STAR = "M0 -8L2 -2L8 0L2 2L0 8L-2 2L-8 0L-2 -2Z"


def chimney(kind: str, start: float) -> str:
    coal = kind == "coal"
    item = COAL if coal else GIFT
    if coal:
        fire = f'<g class="dies">{FIRE}</g>{LOGS}<g class="late"><circle cx="92" cy="334" r="2.5" fill="#d2492a"/><circle cx="124" cy="331" r="2" fill="#d2492a"/></g>'
        back = '<ellipse class="late" cx="110" cy="366" rx="104" ry="52" fill="url(#cold)"/>'
        front = "".join(f'<circle class="puff" style="--d:{1 + i * .5:.1f}s;--x:{x}px" cx="{110 + x / 2}" cy="334" r="{r}" fill="#7d8491"/>'
                        for i, (x, r) in enumerate([(-22, 12), (18, 15), (-6, 17), (28, 11), (-30, 13)]))
        pill, ink = "#f0c264", "#241a05"
    else:
        fire = FIRE + LOGS
        back = '<g class="late"><ellipse class="glow" cx="110" cy="360" rx="108" ry="74" fill="url(#warm)"/></g>'
        front = '<g class="late">' + "".join(
            f'<g transform="translate({x} {y}) scale({s})"><path class="star" style="--d:{d}s" d="{STAR}" fill="#ffe9a8"/></g>'
            for x, y, s, d in [(60, 350, 1.1, 0), (164, 338, 1.3, .4), (152, 380, .9, .8), (70, 384, .8, .6)]) + "</g>"
        pill, ink = ("#f4f8ff", "#14233a") if kind == "main" else ("#8fd19a", "#0d2a14")
    return f"""<svg viewBox="0 0 220 {HEIGHT}" role="img" aria-label="{LABELS[kind]}: {'a lump of coal' if coal else 'a gift'} in the fireplace" style="--t:{start:.2f}s">
<rect x="68" y="50" width="84" height="158" fill="url(#brick)"/><rect x="86" y="50" width="48" height="158" fill="#120c10"/>
<rect x="60" y="46" width="26" height="14" fill="#6d2722"/><rect x="134" y="46" width="26" height="14" fill="#6d2722"/>
<path d="M57 48Q58 37 72 39Q84 37 87 48ZM133 48Q136 37 148 39Q162 37 163 48Z" fill="#f4f8ff"/>
<rect x="24" y="214" width="172" height="130" fill="url(#brick)"/>
<path d="M54 344V268Q54 231 110 231Q166 231 166 268V344Z" fill="#5f211d"/><path d="M62 344V270Q62 240 110 240Q158 240 158 270V344Z" fill="#120c10"/>
{fire}<g clip-path="url(#hole)"><g class="a">{item}</g></g>
<rect x="10" y="202" width="200" height="16" rx="3" fill="#7a4a2b"/><rect x="10" y="202" width="200" height="5" rx="2.5" fill="#a36a41"/>
<path d="M16 216Q40 240 64 217Q87 238 110 217Q133 238 156 217Q180 240 204 216" fill="none" stroke="#2f7a45" stroke-width="7" stroke-linecap="round"/>
<g fill="#ffd35c"><circle cx="40" cy="229" r="3.5"/><circle cx="133" cy="228" r="3.5"/></g><g fill="#ef5148"><circle cx="87" cy="228" r="3.5"/><circle cx="180" cy="229" r="3.5"/></g>
<rect x="14" y="342" width="192" height="8" fill="#4b4550"/><ellipse cx="110" cy="386" rx="92" ry="20" fill="#7d2a25"/><ellipse cx="110" cy="386" rx="80" ry="15" fill="none" stroke="#e8c9a0" stroke-width="2"/>
{back}<g class="b">{item}</g>{front}
<g class="late"><rect x="46" y="405" width="128" height="23" rx="11.5" fill="{pill}"/><text x="110" y="421.5" text-anchor="middle" font-size="14.5" font-weight="700" fill="{ink}">{LABELS[kind]}</text></g>
</svg>"""


def house(kinds: list[str], columns: int, sleigh: bool = True, nonce: str = "") -> str:
    """kinds: main | same | coal, left to right. `columns` matches the page's columns below. `nonce` makes it replay."""
    slots = []
    for i, kind in enumerate(kinds):
        over = 100 * (i + 0.5) / columns  # percent across, when the sleigh is above this chimney
        slots.append(chimney(kind, 0.3 + FLIGHT * (over + 18) / 136))
    santa = '<div class="sleigh"><i>🦌🦌<b>🛷</b></i></div>' if sleigh else ""
    return (f"<!-- {nonce} --><style>{CSS}</style>{DEFS}<div class='house' style='min-width:{columns * 220 + 16}px'><div class='snow'></div>"
            f"<div id='stage'>{santa}<div class='row' style='grid-template-columns:repeat({columns},minmax(0,1fr))'>{''.join(slots)}</div></div>"
            "<button type='button' onclick=\"const s=document.getElementById('stage');s.replaceWith(s.cloneNode(true))\">↻ Replay</button></div>")
