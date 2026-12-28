"""Small standard-library client for a trusted, locally built Bloodlight worker.

Usage: python3 examples/python_client.py build/light
Keep one session open for multiple lookups. Calls are synchronous. Each session
is for one caller and the client never traverses a directory.
"""
from collections.abc import Iterable
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def encode(value: str, *, path: bool = False) -> bytes:
    data = value.encode("utf-8")
    if len(data) > 4096 or any(c < 32 or c == 127 for c in data):
        raise ValueError("Expected one line of at most 4096 UTF-8 bytes")
    if path and any(part in ("", ".", "..") for part in value.split("/")):
        raise ValueError("Expected a relative path with no empty or dot components")
    return data


class Session:
    def __init__(self, process):
        self._process = process

    def _request(self, op: bytes, data: bytes) -> list[str]:
        if self._process.poll() is not None:
            raise RuntimeError("The session is closed")
        self._process.stdin.write(op + data + b"\n")
        self._process.stdin.flush()
        result = []
        while True:
            line = self._process.stdout.readline(4098)
            if line == b".\n":
                return result
            if len(result) >= 8 or not line.endswith(b"\n"):
                raise RuntimeError("Invalid or incomplete response from the worker")
            result.append(line[:-1].decode("utf-8"))

    def search(self, query: str, *, suggest: bool = False) -> list[str]:
        return self._request(b"~" if suggest else b"?", encode(query))

    def insert(self, path: str) -> None:
        if self._request(b"+", encode(path, path=True)):
            raise ValueError("Insert rejected")

    def remove(self, path: str) -> None:
        if self._request(b"-", encode(path, path=True)):
            raise ValueError("Removal rejected")


@contextmanager
def open_index(worker: Path, paths: Iterable[str]):
    """Open one temporary index. Supply unique paths and a locally built worker."""
    binary = Path(worker).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bloodlight-") as directory:
        with (Path(directory) / "names").open("xb") as manifest:
            for path in paths:
                manifest.write(encode(path, path=True) + b"\n")
        with subprocess.Popen([binary], cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env={"PATH": os.defpath, "HOME": directory, "TMPDIR": directory}) as proc:
            try:
                if proc.stdout.readline(16) != b"ready\n":
                    raise RuntimeError("Bloodlight did not load the manifest")
                yield Session(proc)
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
            if proc.returncode:
                raise RuntimeError(f"Worker exited with status {proc.returncode}")


if __name__ == "__main__":
    with open_index(Path(sys.argv[1]), ["Archive/Aurora.md", "Field notes/Iceland/Aurora.md"]) as index:
        print(index.search("auroar", suggest=True))
        index.insert("Studio/Orchid.txt")
        print(index.search("orchid"))
        index.remove("Studio/Orchid.txt")
        print(index.search("orchid"))
