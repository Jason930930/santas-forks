"""Talks to one Archil disk. A branch has its own disk id, so this works on branches too."""
import os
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


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class RunResult:
    stdout: str
    stderr: str
    exit_code: int


class ArchilClient:
    def __init__(self, disk_id: str = DISK_ID):
        load_dotenv(ROOT / ".env")
        key = os.getenv("ARCHIL_API_KEY")
        if not key:
            raise ConfigError("ARCHIL_API_KEY is missing from .env")
        archil.configure(api_key=key, region=REGION, timeout=300)
        self.disk = archil.get_disk(disk_id)

    def upload(self, local, key: str) -> None:
        self.put(key, Path(local).read_bytes())

    def put(self, key: str, body) -> None:
        self.disk.put_object(key, body.encode("utf-8") if isinstance(body, str) else body)

    def read(self, key: str) -> bytes:
        return self.disk.get_object(key)

    def exists(self, key: str) -> bool:
        return self.disk.object_exists(key)

    def run(self, cmd: str) -> RunResult:
        try:
            r = self.disk.exec(cmd)
        except httpx.WriteError:
            # The SDK's pooled connection is often dead after an upload. The request was never fully
            # sent, so the command did not run and sending it again is safe.
            r = self.disk.exec(cmd)
        return RunResult(r.stdout, r.stderr, r.exit_code)

    def ensure_runtime(self) -> None:
        """Install the Python packages onto the disk once; every later exec and branch reuses them."""
        if self.exists(READY_KEY) and self.read(READY_KEY).decode() == PACKAGES:
            return
        r = self.run(f"UV_CACHE_DIR=/tmp/uv uv pip install -q --upgrade --python python3 --target {PYLIB} {PACKAGES}")
        if r.exit_code:
            raise RuntimeError(f"Could not install packages on the disk: {r.stderr[-800:]}")
        self.put(READY_KEY, PACKAGES)
