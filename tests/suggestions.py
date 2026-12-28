"""Compare one-edit suggestions with independently generated word neighborhoods."""
from itertools import product
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

from reference import rank


def edits(word):
    """Enumerate all single edits in the test alphabet, including transposition."""
    result = set()
    for i in range(len(word) + 1):
        left, right = word[:i], word[i:]
        for letter in "abc":
            result.add(left + letter + right)
            if right:
                result.add(left + letter + right[1:])
        if right:
            result.add(left + right[1:])
        if len(right) >= 2:
            result.add(left + right[1] + right[0] + right[2:])
    return result


def compare(exe, paths, cases):
    # Include the longest legal CRLF line and an interrupted final request.
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / "names").write_bytes("\r\n".join(paths).encode("utf-8"))
        payload = "".join(command + "\r\n" for command, _ in cases) + "?unfinished"
        response = subprocess.run([exe], cwd=directory, input=payload.encode("utf-8"),
                                  stdout=subprocess.PIPE, check=True, timeout=30)
    lines = iter(response.stdout.decode("utf-8").split("\n"))
    if next(lines) != "ready":
        raise AssertionError("Worker did not start")
    for command, expected in cases:
        actual = []
        for line in lines:
            if line == ".":
                break
            actual.append(line)
        else:
            raise AssertionError("Incomplete response")
        if actual != expected:
            raise AssertionError((command[:50], str(actual)[:200], str(expected)[:200]))
    if list(lines) != [""]:
        raise AssertionError("Worker processed an incomplete line at EOF")


def suggestions(exe):
    # A full dictionary hides transpositions because a swapped word is another
    # literal match. Keep just one parity of the sum of b positions. Swapping
    # two different neighbors then always moves outside the dictionary.
    words = ["".join(w) for w in product("ab", repeat=6)
             if sum(i for i, letter in enumerate(w) if letter == "b") % 2 == 0]
    words = words * 2  # Same basename in two folders, one full 64-row block.
    paths = [f"Group {i}/{w}.md" for i, w in enumerate(words)]
    nearby = {path: edits(w) for path, w in zip(paths, words)}
    Random(513).shuffle(paths)
    cases = []
    for length in (5, 6, 7):
        for letters in product("abc", repeat=length):
            q = "".join(letters)
            direct = [path for path in paths if rank(path, q)]
            direct.sort(key=lambda path: -rank(path, q))
            expected = direct or [path for path in paths if q in nearby[path]]
            cases.append(("~" + q, expected[:8]))
    compare(exe, paths, cases)
    print(f"{len(cases)} literal and typo queries matched the edit sets.")


def boundaries(exe):
    path = "雪" * 1365 + "z"  # Exactly 4096 bytes in UTF-8.
    initial = ["D/a.md", "D/a-b.txt"]
    compare(exe, initial, [
        ("+" + path, []), ("?" + path, [path]), ("-" + path, []), ("?雪", []),
        ("+" + path + "a", ["! too long"]), ("+" + "q" * 8500, ["! too long"]),
        ("?a", initial), ("+n", []), ("-n", []), ("?n", []), ("?.md", initial[:1]),
    ])
    print("UTF-8 length limits, CRLF, error recovery and interrupted EOF passed.")


if __name__ == "__main__":
    exe = str(Path(sys.argv[1]).resolve(strict=True))
    suggestions(exe)
    boundaries(exe)
