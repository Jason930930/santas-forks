"""Talks to one Archil disk. A branch has its own disk id, so this works on branches too."""
import os
import time
from dataclasses import dataclass
from pathlib import Path

import archil
import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
REGION = "aws-us-east-1"
DISK_ID = "dsk-000000000027ca6b"
MOUNT = "/mnt/archil"  # where exec mounts the disk; also exec's working directory
PACKAGES = "pandas==2.3.3 matplotlib scipy statsmodels"  # 2.3.3 is the last pandas for exec's Python 3.10
PYLIB = f"{MOUNT}/.pylib"
READY_KEY = ".pylib/.ready"


WAITS = (2, 5, 10)  # seconds between tries when the connection drops: four tries in all
TRANSIENT = {0, 408, 429, 500, 502, 503, 504}


class ConfigError(RuntimeError):
    pass


class ArchilUnavailable(RuntimeError):
    """The connection to Archil kept dropping. Finished work is saved, so trying again later resumes it."""

    def __init__(self, what: str, cause: Exception):
        super().__init__(f"Archil's connection dropped while {what}, four times in a row ({type(cause).__name__}). "
                         "Finished chimneys are saved: send the sleigh again in a minute to carry on.")


def transient(e: Exception) -> bool:
    """A dropped or busy connection, as opposed to a real error such as a missing file or a bad request."""
    return isinstance(e, httpx.TransportError) or (isinstance(e, archil.ArchilError) and e.status in TRANSIENT)


@dataclass(frozen=True)
class RunResult:
    stdout: str
    stderr: str
    exit_code: int


class ArchilClient:
    def __init__(self, disk_id: str = DISK_ID, *, disk=None, sleep=time.sleep):
        """disk: an object with the SDK disk's methods, for tests."""
        self.sleep = sleep
        if disk is not None:
            self.disk = disk
            return
        load_dotenv(ROOT / ".env")
        key = os.getenv("ARCHIL_API_KEY")
        if not key:
            raise ConfigError("ARCHIL_API_KEY is missing from .env")
        archil.configure(api_key=key, region=REGION, timeout=300)
        self.disk = self.retry("opening the disk", lambda: archil.get_disk(disk_id))

    def retry(self, what: str, call, recover=None):
        """call() again when the connection drops, waiting a little longer each time. recover(), if given, is asked
        first whether a dropped call had in fact gone through, so nothing that cannot be deleted is made twice."""
        for wait in (*WAITS, None):
            try:
                return call()
            except Exception as e:
                if not transient(e):
                    raise
                if wait is None:
                    raise ArchilUnavailable(what, e) from e
                self.sleep(wait)
                found = recover and self.retry(f"checking on {what}", recover)
                if found:
                    return found

    def upload(self, local, key: str) -> None:
        self.put(key, Path(local).read_bytes())

    def put(self, key: str, body) -> None:
        body = body.encode("utf-8") if isinstance(body, str) else body
        self.retry(f"saving {key}", lambda: self.disk.put_object(key, body))  # the same bytes again: safe to repeat

    def read(self, key: str) -> bytes:
        return self.retry(f"reading {key}", lambda: self.disk.get_object(key))

    def exists(self, key: str) -> bool:
        return self.retry(f"looking for {key}", lambda: self.disk.object_exists(key))

    def run(self, cmd: str) -> RunResult:
        """Each script writes into a folder of its own, so running one again after a dropped connection is safe."""
        r = self.retry("running a script", lambda: self.disk.exec(cmd))
        return RunResult(r.stdout, r.stderr, r.exit_code)

    def branches(self) -> dict:
        return {b.branch_name: b for b in self.retry("listing branches", self.disk.list_branches)}

    def branch(self, name: str, checkpoint: str, known: dict | None = None):
        """The branch called name, made from checkpoint if there is none yet. Returns (branch, made)."""
        b = (known if known is not None else self.branches()).get(name)
        if b is not None:
            return b, False
        b = self.retry(f"making branch {name}", lambda: self.disk.create_branch(name, checkpoint),
                       recover=lambda: self.branches().get(name))
        return b, True

    def checkpoint(self, name: str) -> None:
        """Make a checkpoint of the disk as it is now. If a dropped connection hid that it was made, say so instead
        of making it again."""
        made = self.run(f"archil checkpoints create {MOUNT} {name}")
        if made.exit_code and name not in self.run(f"archil checkpoints list {MOUNT}").stdout:
            raise RuntimeError(f"Could not create the checkpoint: {made.stderr or made.stdout}")

    def ensure_runtime(self) -> None:
        """Install the Python packages onto the disk once; every later exec and branch reuses them."""
        if self.exists(READY_KEY) and self.read(READY_KEY).decode() == PACKAGES:
            return
        r = self.run(f"UV_CACHE_DIR=/tmp/uv uv pip install -q --upgrade --python python3 --target {PYLIB} {PACKAGES}")
        if r.exit_code:
            raise RuntimeError(f"Could not install packages on the disk: {r.stderr[-800:]}")
        self.put(READY_KEY, PACKAGES)
