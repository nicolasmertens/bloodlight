# Bloodlight

[![BloodPkg](https://bloodpkg.org/badge/nicolasmertens/bloodlight.svg)](https://bloodpkg.org/pkg/nicolasmertens/bloodlight/)

A small, in-memory filename search library written in [Blood](https://github.com/anomalyco/blood). Give it relative paths. It returns ranked matches with the original spelling and folder intact.

```text
?aurora
Studio/Aurora.md
Archive/aurora.md
Studio/Aurora notes.txt
.
```

The core has no dependencies outside the standard library. It does no disk discovery, file opening, networking or background work. The example worker reads one manifest and talks over standard input and output.

**Experimental 0.1.0.** Built with Blood 0.0.23 on Linux x86-64 and Apple Silicon. Blood is pre-alpha. Use generated test data while evaluating it. The Mac app is a separate Humble Tools experiment.

## Try it

Use [Blood 0.0.23](https://github.com/anomalyco/blood/releases/tag/v0.0.23) with Clang 16 or newer. From a checkout run the following.

```sh
mkdir -p build
blood build light.main --release -o build/light
cp examples/names build/names
cd build
printf '?aurora\n~auorra\n+Notes/Comet.md\n?comet\n-Notes/Comet.md\n?comet\n' | ./light
```

Expect a `ready` line and a dot on its own line after each response. The example uses only the supplied synthetic filenames. End input to stop the worker. Changes last for the current process.

## Try the Python example

The standard-library [Python client](examples/python_client.py) starts your locally built worker once, then reuses the same index. No package installation is needed. From the repository root after building the CLI, run `python3 examples/python_client.py build/light` or try this in Python 3.9+.

```python
from pathlib import Path
from examples.python_client import open_index

names = ["Archive/Aurora.md", "Field notes/Iceland/Aurora.md"]
with open_index(Path("build/light"), names) as index:
    print(index.search("auroar", suggest=True))  # finds both notes
    index.insert("Studio/Orchid.txt")
    print(index.search("orchid"))  # ['Studio/Orchid.txt']
    index.remove("Studio/Orchid.txt")
```

The example writes only the supplied names to a temporary manifest. It never opens the files they describe. Calls are synchronous. Use one caller per session and a trusted local build.

## Embed the library

Copy the `lib` directory into your Blood workspace as a member alongside your app. In the app's package manifest add `deps: [Dep { name: "bloodlight", caps: [] }]`. The CLI in this repo is a working consumer. This function needs no host services.

```blood
namespace demo

pub fn example() -> Vec<bloodlight.Hit> fails { std.Malformed } {
    let files = bloodlight.build("Studio/Aurora.md\nNotes/Blue hour.txt\n")?
    let _ = bloodlight.insert(mut files,"Archive/Aurora.md")
    bloodlight.search(files,"aurora",8)
}
```

| Call | Behavior |
|---|---|
| `empty()`, `build(text)` | Start empty or load one unique relative path per line. Supports LF, CRLF and a final line without a newline. Blank lines are ignored. |
| `valid(path)` | Checks the manifest grammar. The caller remains responsible for file access and symlinks. |
| `search(index, query, limit)` | Match a literal substring of the basename. An empty query returns no hits. The result limit is capped at 100. |
| `suggest(index, query, limit)` | Try literal search first. On a miss, try all words in any order or one edit in an ASCII word of 5 to 64 characters. Suggestions score zero. |
| `insert(mut index, path)`, `remove(mut index, path)` | Return true if the index changed. Insert is idempotent. Removal uses the complete path. |
| `count(index)`, `compact(mut index)` | Read the live row count or reclaim deleted storage, preserving order. |

Each hit owns its `path` and `score`. An exact basename scores 5, a prefix followed by a dot 4, another prefix 3, a first occurrence after a space, dot, underscore or hyphen 2, and any other substring 1. Ties follow input order.

## Protocol and limits

The example reads a UTF-8 file named `names` in its working directory. Send one LF or CRLF terminated request at a time. Use `?text` for literals, `~text` for suggestions, `+path` to insert and `-path` to remove. A leading question mark disambiguates names that start with an operator. The worker emits at most eight paths. Invalid edit paths or oversized commands produce an error line before the dot. Invalid UTF-8 or an invalid initial manifest ends the process. A partial input line at EOF is discarded.

- Input paths are relative, slash-separated and up to 4096 UTF-8 bytes. Exclude empty components, dot components, ASCII controls and DEL. Supply unique paths for bulk loading. Separate folders can contain the same basename.
- Keys use lowercase Unicode text. No accent stripping or Unicode normalization. Compose or decompose consistently at the caller. Each packed string buffer must fit 32-bit offsets. Keep inputs bounded by available memory.
- Signature columns filter groups of 64 rows. Literal verification handles collisions. Queries prefer prefixes, then word boundaries, then other substrings. Updates scan rows. The typo fallback can scan the whole index. Compaction runs after at least 64 removals when a quarter of rows are dead.
- This is a filename index. It does not search file contents, watch a volume or implement a system launcher.

## Test and measure

Run `./test.sh` with Python 3.9+ and Blood on PATH. It checks the library and compares the release worker against a separate brute-force ranking implementation, including mixed additions and deletions at 64-row boundaries. It checks suggestions against independently generated one-edit word sets. Other cases cover the Python example, independent sessions, the 4096-byte UTF-8 boundary, oversized commands and interrupted input.

See [measurements and limitations](benchmarks/README.md) for a reproducible synthetic workload. Contributions with small generated examples are welcome. Keep personal filenames and private logs out of reports.

[MIT license](LICENSE)
