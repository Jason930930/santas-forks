"""Read the English narration in docs/video_script.md aloud with Gemini TTS.

    .venv/Scripts/python scripts/make_voiceover.py --samples        # section 1 in three voices
    .venv/Scripts/python scripts/make_voiceover.py --voice Achird   # all sections, then all.wav
    .venv/Scripts/python scripts/make_voiceover.py --only 3 7       # redo some; keep the same --voice

Needs GEMINI_API_KEY in .env. One call per section. The WAVs go to voiceover/, which git ignores.
Voices: https://ai.google.dev/gemini-api/docs/speech-generation
"""

import argparse
import io
import os
import re
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "voiceover"
MODEL = "gemini-3.8-flash-tts"
STYLE = "warm, clear, friendly narrator, steady pace"  # sent beside the text: the text itself is read verbatim
SAMPLES = ("Sulafat", "Achird", "Charon")  # warm, friendly, informative
NAMES = ("problem", "first_chimney", "down_the_chimneys", "dig_deeper", "why_archil", "answer_holds", "does_it_work", "close")
GAP = 0.5  # seconds between sections in all.wav


def sections() -> list[tuple[str, int, str]]:
    """(file name, slot in seconds, narration) for each "## N. Title (0:00–0:21)" of the script."""
    text = (ROOT / "docs" / "video_script.md").read_text("utf-8")
    heads = list(re.finditer(r"^## (\d+)\. .*\((\d+):(\d\d)–(\d+):(\d\d)\)$", text, re.M))
    if len(heads) != len(NAMES):
        sys.exit(f"Expected {len(NAMES)} timed sections in the script, found {len(heads)}")
    found = []
    for h, name in zip(heads, NAMES):
        body = text[h.end():].split("\n## ")[0]
        m1, s1, m2, s2 = map(int, h.groups()[1:])
        said = " ".join(line[2:].strip() for line in body.splitlines() if line.startswith("> "))
        found.append((f"{int(h[1]):02d}_{name}", m2 * 60 + s2 - m1 * 60 - s1, said))
    return found


def speak(client, text: str, voice: str, path: Path) -> float:
    reply = client.models.generate_content(
        model=MODEL,
        contents=[{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": STYLE}}]}],
        config={"response_modalities": ["AUDIO"], "speech_config": {"voice_config": {"voice": voice}}},
    )
    data = reply.candidates[0].content.parts[0].inline_data.data
    with wave.open(io.BytesIO(data)):  # fail here, not in the video editor, if it is not a WAV
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return seconds(path)


def seconds(path: Path) -> float:
    """From the bytes really there: a header can claim another length."""
    with wave.open(str(path)) as w:
        return len(w.readframes(w.getnframes())) / (w.getframerate() * w.getsampwidth() * w.getnchannels())


def join(paths: list[Path], out: Path) -> None:
    with wave.open(str(out), "wb") as all_:
        for i, path in enumerate(paths):
            with wave.open(str(path)) as w:
                if i == 0:
                    all_.setparams(w.getparams())
                    kind = w.getparams()[:3]
                elif w.getparams()[:3] != kind:
                    sys.exit(f"{path.name} has another audio format; make all sections again")
                else:
                    all_.writeframes(bytes(int(GAP * kind[2]) * kind[0] * kind[1]))
                all_.writeframes(w.readframes(w.getnframes()))


def limits(e) -> str:
    """Which quota ran out and how long Google says to wait, when a 429 says so."""
    body = e.details if isinstance(e.details, dict) else {}
    details = body.get("error", body).get("details") or []
    said = [v["quotaId"] for d in details for v in d.get("violations", []) if "quotaId" in v]
    said += [f"retry in {d['retryDelay']}" for d in details if "retryDelay" in d]
    return f" ({', '.join(said)})" if said else ""


def main() -> None:
    p = argparse.ArgumentParser(description="Make the demo video's voiceover.")
    p.add_argument("--voice", default="Achird")
    p.add_argument("--samples", action="store_true", help=f"only section 1, in {', '.join(SAMPLES)}")
    p.add_argument("--only", type=int, nargs="+", metavar="N", help="only these section numbers")
    args = p.parse_args()

    from dotenv import load_dotenv  # here, so make_video.py can import the rest without them
    from google import genai
    from google.genai import errors

    load_dotenv(ROOT / ".env")
    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY is missing from .env")
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta", "timeout": 180_000})
    parts = sections()
    try:
        if args.samples:
            for voice in SAMPLES:
                path = OUT / "samples" / f"01_problem_{voice}.wav"
                print(f"{path.name}: {speak(client, parts[0][2], voice, path):.1f} s", flush=True)
            return
        for i, (name, slot, text) in enumerate(parts, 1):
            if args.only and i not in args.only:
                continue
            took = speak(client, text, args.voice, OUT / f"{name}.wav")
            print(f"{name}: {took:.1f} s of {slot} s, {slot - took:+.1f} s left", flush=True)
    except errors.APIError as e:
        sys.exit(f"Gemini refused: {type(e).__name__} {e.code} {e.status}{limits(e)}. Stopped; files already made are kept.")
    paths = [OUT / f"{name}.wav" for name, _, _ in parts]
    if all(path.exists() for path in paths):
        join(paths, OUT / "all.wav")
        print(f"all.wav: {seconds(OUT / 'all.wav'):.1f} s")


if __name__ == "__main__":
    main()
