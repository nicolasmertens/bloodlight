"""Measure the Bloodlight CLI with temporary synthetic data and a warm query loop."""
import argparse
from pathlib import Path
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
import varied

WORDS = "Cedar Orchid Sparrow Pebble Lunar Harbor Orchard Winter".split()
FIXED = ["Wildrose.txt", "Rose Garden.txt", "Spring-Rose.png", "Rose.md", "rose",
         "Rosemary.txt", "Banana.txt"]


def names(n):
    yield from FIXED
    for i in range(len(FIXED), n):
        ext = "txt" if i % 3 else "png"
        yield f"{WORDS[i%8]}-{i:06}-{WORDS[(i//8)%8]}.{ext}"


def queries(n):
    terms = ["rose", "cedar", "000071", "orch", "zzzzzz", "ar", "banana", "sparrow",
             "00999", "winter", "txt", "arbor", "lunar-000012", "orchid", "000123", "pebble",
             "sunbeam", "rose.md", "00", "winter.", "sp", "lunar", "bor", "garden"]
    terms += [f"{i:06}" for i in random.Random(912).sample(range(7, n), 8)]
    return terms


def run(binary, directory, terms, valid, counts, trial):
    start = time.perf_counter_ns()
    proc = subprocess.Popen([binary], cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        if proc.stdout.readline() != b"ready\n":
            raise RuntimeError("Index failed to load")
        ready = (time.perf_counter_ns()-start)/1e6
        times = []
        for cycle in range(6):
            order = list(terms)
            random.Random(245*trial+cycle).shuffle(order)
            for q in order:
                data = (q+"\n").encode()
                t = time.perf_counter_ns()
                proc.stdin.write(data)
                proc.stdin.flush()
                hits = []
                while True:
                    line = proc.stdout.readline()
                    if line == b".\n":
                        break
                    if not line or len(hits) >= 8:
                        raise ValueError(f"Incorrect response for {q}")
                    hits.append(line[:-1])
                dt = (time.perf_counter_ns()-t)/1e6
                rows = [h.decode("utf-8") for h in hits]
                if len(rows) != len(set(rows)) or len(rows) != counts[q] or any(
                        x not in valid or q not in x.lower() for x in rows):
                    raise ValueError((q, counts[q], rows))
                if cycle:
                    times.append(dt)
        time.sleep(1)
        idle = int(subprocess.check_output(["ps", "-p", str(proc.pid), "-o", "rss="])) / 1024
        proc.stdin.close()
        _, status, usage = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        if proc.returncode:
            raise RuntimeError(f"Worker exited with {proc.returncode}")
        peak = usage.ru_maxrss / (1024*1024 if sys.platform == "darwin" else 1024)
        return ready, idle, peak, times
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--size", type=int, default=10000, choices=(10000, 100000, 1000000))
    parser.add_argument("--varied", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    source = varied.names if args.varied else names
    terms = (varied.queries if args.varied else queries)(args.size)
    with tempfile.TemporaryDirectory() as d:
        with (Path(d)/"names").open("w") as f:
            for name in source(args.size):
                print(name, file=f)
        valid = set(source(args.size))
        if len(valid) != args.size:
            raise ValueError("Generator produced duplicate names")
        counts = {q: 0 for q in terms}
        for name in valid:
            s = name.lower()
            for q in terms:
                if counts[q] < 8 and q in s:
                    counts[q] += 1
        runs = [run(binary, d, terms, valid, counts, i) for i in range(3)]
    samples = sorted(t for r in runs for t in r[3])
    print(f"{args.size:,} names, {len(samples)} timed queries")
    print("ready_ms idle_MiB peak_MiB p50_ms p95_ms")
    metrics = [statistics.median(r[i] for r in runs) for i in range(3)]
    print(*(round(t, 4) for t in metrics + [statistics.median(samples),
          samples[math.ceil(0.95*len(samples))-1]]))


if __name__ == "__main__":
    main()
