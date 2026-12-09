"""Runs slow work in a thread and tracks how far each chimney has got, so the page can keep showing it."""
import threading
import time

# stage: (how far down the chimney, what the page says)
STAGES = {
    "queued": (0.0, "Waiting on the roof"),
    "branch": (0.2, "Making an Archil branch"),
    "writing": (0.4, "Gemini is writing code"),
    "running": (0.65, "Running on Archil"),
    "fixing": (0.65, "Gemini is fixing an error"),
    "concluding": (0.85, "Writing the conclusion"),
    "scouting": (1.0, "Looking for risky choices"),
    "done": (1.0, ""),
    "failed": (0.0, "Stuck. Try again later"),
}
LINGER = 3.5  # seconds to let the last gift or lump of coal come out


class Job:
    def __init__(self, kind: str, chimneys: list[tuple[str, str]], work, note: str = ""):
        """chimneys: (id, title) pairs. work(progress) runs in a thread; progress is (id, stage, face)."""
        self.id = f"{time.time_ns()}"
        self.kind, self.note = kind, note
        self.started = time.time()
        self.ended = None
        self.result = self.error = None
        self._lock = threading.Lock()
        self._chimneys = {i: {"id": i, "title": t, "stage": "queued", "depth": 0.0, "face": "stuck"} for i, t in chimneys}

        def run():
            try:
                self.result = work(self.progress)
            except Exception as e:
                self.error = e
            self.ended = time.time()

        self._thread = threading.Thread(target=run, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def progress(self, chimney: str, stage: str, face: str = "stuck", title: str = "") -> None:
        """face is main, same or coal once the stage is done. A new id adds a chimney, with that title."""
        with self._lock:
            c = self._chimneys.setdefault(chimney, {"id": chimney, "title": title, "depth": 0.0})
            c["stage"], c["face"] = stage, face
            c["depth"] = max(c["depth"], STAGES[stage][0])  # Santa never climbs back up

    def chimneys(self) -> list[dict]:
        with self._lock:
            return [{**c, "says": STAGES[c["stage"]][1]} for c in self._chimneys.values()]

    def over(self) -> bool:
        if not self.ended:
            return False
        shown = any(c["stage"] == "done" for c in self.chimneys())
        return time.time() >= self.ended + (LINGER if shown and not self.error else 0)


def rehearse(report: dict, speed: float = 1.0):
    """Work that calls nothing: acts out a saved ride, for a preview."""
    paths = [p for p in report["paths"] if p["status"] == "ok"]
    script = []  # (seconds, chimney, stage, face)
    script.append((0.8, "main", "done", "main"))
    for i, p in enumerate(paths):
        pid, t = p["fork"]["id"], 1.5 + 0.5 * i
        steps = ["branch", "running", "concluding"] if p["fork"]["prep"] else ["branch", "writing", "running", "concluding"]
        for k, stage in enumerate(steps):
            script.append((t + k * (2.4 + 0.5 * i), pid, stage, "stuck"))
        script.append((t + len(steps) * (2.4 + 0.5 * i), pid, "done", "coal" if p["coal"] else "same"))

    def work(progress):
        start = time.time()
        for at, *step in sorted(script):
            time.sleep(max(0, start + at / speed - time.time()))
            progress(*step)
        return report

    return work
