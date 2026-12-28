# Measuring Bloodlight

Build the example first, then run one or both workloads with Python 3.10+ on macOS or Linux.

```sh
python3 benchmarks/measure.py build/light --size 1000000
python3 benchmarks/measure.py build/light --size 100000 --varied
```

The script generates a temporary manifest, checks results, then discards it. Three fresh workers each get a warm-up and five shuffled rounds. The timer covers writing a request, searching, ranking and reading the complete response, up to eight names. It excludes disk discovery, GUI work and reference validation. Memory is process RSS after one quiet second and the process high-water mark from wait4. Startup and memory are medians across launches. Search percentiles pool individual warm requests.

## One Apple Silicon test

Apple M1 Max, 32 GB, macOS 27.2 build 26B5091g, Blood 0.0.23 release build. The original run used the same requests from a local comparison harness, interleaved with other engines. No user files. These are measurements of one machine, with a warm filesystem cache.

| Manifest | Median | 95th percentile | Idle RSS | Peak RSS |
|---|---:|---:|---:|---:|
| 1,000,000 generated names, 32 terms | 0.126 ms | 1.524 ms | 119.17 MiB | 119.19 MiB |
| 100,000 varied names, 88 terms | 0.038 ms | 0.090 ms | 15.34 MiB | 15.36 MiB |

The first generator repeats words with distinct numbers. The second mixes separators, extensions, word order and prefixes. These measure **literal** lookups on flat manifests, including misses. Real directory structures, application memory, typing latency, fuzzy fallback and update-heavy workloads can differ. The measurements do not establish whole-machine savings or a speedup over a desktop search UI.
