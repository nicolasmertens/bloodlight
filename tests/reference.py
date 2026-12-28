"""Generate names and compare every literal reply with a stable full sort.

Usage: python3 tests/reference.py ./build/light
Only standard Python modules and temporary, generated data are used.
"""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile


def rank(path, query):
    key = path.rsplit("/", 1)[-1].lower()
    q = query.lower()
    if not q or q not in key:
        return 0
    if key == q:
        return 5
    if key.startswith(q + "."):
        return 4
    if key.startswith(q):
        return 3
    return 2 if key[key.index(q) - 1] in " .-_" else 1


def exercise(exe, count, seed):
    rng = Random(seed)
    vocabulary = "star river sunrise frost rose orchard café snow 京都 music floor red cloud ink blue summer light".split()
    fixed = ["art/Rose.txt", "a/rose", "b/ROSE", "Field notes/Rose.txt", "f/Été.txt",
             "c/-rose.md", "d/+rose.txt", "x/?rose.txt", "new/ice cream.txt", "map/雪の日.md"]
    paths = fixed[:count]
    while len(paths) < count:
        words = rng.choices(vocabulary, k=rng.randrange(1, 5))
        title = rng.choice([".", " ", "_", "-", ""]).join(words)
        paths.append(f"Group {len(paths)}/{title}.{rng.choice(['md', 'csv', 'png', 'txt'])}")
    rng.shuffle(paths)
    commands, truth = [], []

    def query(q):
        commands.append("?" + q)
        scores = [(rank(p, q), p) for p in paths]
        scores.sort(key=lambda item: -item[0])
        truth.append([p for score, p in scores if score][:8])

    def edit(op, p):
        commands.append(op + p)
        truth.append([])
        if op == "+" and p not in paths:
            paths.append(p)
        if op == "-" and p in paths:
            paths.remove(p)

    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "names").write_bytes("\r\n".join(paths).encode("utf-8"))
        for q in ["", "ros", "rose", "ROSE", "é", "txt", "snow", "京", "雪", ".",
                  "-rose", "?rose", "+rose", "unmatched-123", " ", "ice cream", "ÉTÉ"]:
            query(q)
        for i in range(120):
            if not paths or rng.random() < 0.3:
                edit("+", f"created/{rng.choice(vocabulary)}-{i}.txt")
            p = rng.choice(paths)
            name = p.split("/")[-1]
            start = rng.randrange(len(name))
            query(name[start:start+rng.randint(1, 14)])
            if rng.random() < 0.5:
                edit("-", p)
            else:
                edit("+", p)
        for path in paths[:count//2]:
            edit("-", path)
        for q in vocabulary + ["txt", "png", "e", "é"]:
            query(q)
        commands.extend(["?/not-a-name", "+../invalid", "?" + "x"*5000])
        truth.extend([[], ["! invalid path"], ["! too long"]])
        query("txt")
        data = "\r\n".join(commands) + "\r\n"
        run = subprocess.run([exe], cwd=d, input=data.encode("utf-8"), stdout=subprocess.PIPE,
                             check=True, timeout=30)
        lines = iter(run.stdout.decode("utf-8").split("\n"))
        if next(lines) != "ready":
            raise AssertionError("Missing readiness response")
        if len(commands) != len(truth):
            raise AssertionError("Mismatched command and expected reply counts")
        for request, want in zip(commands, truth):
            actual = []
            for line in lines:
                if line == ".":
                    break
                actual.append(line)
            else:
                raise AssertionError("Incomplete response")
            if actual != want:
                raise AssertionError((seed, count, request[:100], actual, want))
        if list(lines) != [""]:
            raise AssertionError("Unexpected trailing output")
        return len(commands)


if __name__ == "__main__":
    exe = str(Path(sys.argv[1]).resolve(strict=True))
    cases = (0, 1, 2, 8, 63, 64, 65, 127, 128, 129, 511, 4097)
    total = sum(exercise(exe, n, 4711 + n) for n in cases)
    print(f"{total} synthetic commands matched the independent reference.")
