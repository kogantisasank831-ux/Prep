"""Three ways to run code the agent wrote.

bare    a plain subprocess with your environment. No protection.
tidy    a clean environment, a temporary home, and limits on time, output
        and (on Linux) memory. Still your user, your files and your network.
docker  a container with no network, a read-only copy of the code, no
        privileges and limits on memory and processes.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Literal

Backend = Literal["bare", "tidy", "docker"]
BACKENDS: tuple[Backend, ...] = ("bare", "tidy", "docker")
# Pinned by digest so that the code always runs on the image that was reviewed.
IMAGE = (
    "python:3.13-slim@sha256:"
    "608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534"
)
OUTPUT_LIMIT = 8_000
FLOOD_LIMIT = 1_000_000
MEMORY_MB = 256
PROCESSES = 32
BARE_TIMEOUT = 30.0


@dataclass(frozen=True)
class Run:
    exit_code: int
    output: str
    timed_out: bool = False
    flooded: bool = False
    seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out and not self.flooded


def docker_ready() -> bool:
    if not shutil.which("docker"):
        return False
    done = subprocess.run(
        ["docker", "image", "inspect", IMAGE], capture_output=True, check=False
    )
    return done.returncode == 0


def docker_command(name: str, workspace: Path, args: Sequence[str]) -> list[str]:
    return [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=16m",
        "--mount", f"type=bind,src={workspace},dst=/work,readonly",
        "--workdir", "/work",
        "--user", "65534:65534",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", str(PROCESSES),
        "--memory", f"{MEMORY_MB}m",
        "--memory-swap", f"{MEMORY_MB}m",
        "--cpus", "1",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        "--env", "HOME=/tmp",
        IMAGE, "python", *args,
    ]  # fmt: skip


# Runs first inside the new process, sets its own limit, then becomes the program.
_LIMITED = (
    "import os, resource, sys; "
    "size = int(sys.argv[1]) * 1024 * 1024; "
    "resource.setrlimit(resource.RLIMIT_AS, (size, size)); "
    "os.execv(sys.executable, [sys.executable, *sys.argv[2:]])"
)


def _stop(process: subprocess.Popen[bytes]) -> None:
    """Stop the process and everything still in its group."""
    if sys.platform == "win32":
        process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _collect(
    process: subprocess.Popen[bytes], timeout: float, flood_limit: int | None
) -> tuple[bytes, bool, bool]:
    """Read output without letting it fill memory, and enforce the time limit."""
    kept = bytearray()
    seen = 0
    flooded = threading.Event()

    def drain(stream: IO[bytes]) -> None:
        nonlocal seen
        while chunk := stream.read1(65_536):  # type: ignore[attr-defined]
            seen += len(chunk)
            if len(kept) < OUTPUT_LIMIT:
                kept.extend(chunk[: OUTPUT_LIMIT - len(kept)])
            if flood_limit is not None and seen > flood_limit:
                flooded.set()
                _stop(process)
                return

    assert process.stdout is not None
    reader = threading.Thread(target=drain, args=(process.stdout,), daemon=True)
    reader.start()
    timed_out = False
    try:
        process.wait(timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _stop(process)
        process.wait()
    # A child that left the group can hold the pipe open, so do not wait for ever.
    reader.join(1.0)
    return bytes(kept), timed_out, flooded.is_set()


def run_python(
    args: Sequence[str],
    workspace: Path,
    backend: Backend = "tidy",
    timeout: float = 10.0,
) -> Run:
    """Run `python *args` in the workspace and return a bounded result."""
    started = time.perf_counter()
    name = f"week42-{uuid.uuid4().hex[:12]}"
    env: Mapping[str, str] | None = None
    flood: int | None = FLOOD_LIMIT
    with tempfile.TemporaryDirectory(prefix="week42-home-") as home:
        if backend == "docker":
            command = docker_command(name, workspace, args)
        else:
            command = [sys.executable, *args]
        if backend == "bare":
            timeout, flood = BARE_TIMEOUT, None
        elif backend == "tidy":
            # Name what the program may see. Never remove secrets one by one.
            env = {
                k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ
            } | {
                "HOME": home,
                "TMPDIR": home,
                "TEMP": home,
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONIOENCODING": "utf-8",
            }
            if sys.platform == "linux":
                command = [
                    sys.executable, "-I", "-S", "-c", _LIMITED, str(MEMORY_MB), *args
                ]  # fmt: skip
        process = subprocess.Popen(
            command,
            cwd=workspace,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        output, timed_out, flooded = _collect(process, timeout, flood)
        if backend == "docker":
            # Stopping the docker client does not stop the container.
            subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        elif backend == "tidy":
            _stop(process)
        if process.stdout is not None and not process.stdout.closed:
            try:
                process.stdout.close()
            except (OSError, ValueError, RuntimeError):
                pass
    return Run(
        exit_code=process.returncode,
        output=output.decode("utf-8", errors="replace"),
        timed_out=timed_out,
        flooded=flooded,
        seconds=round(time.perf_counter() - started, 2),
    )
