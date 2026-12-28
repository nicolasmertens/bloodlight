# Contributing to Bloodlight

A small, reproducible example is the best starting point. Please use generated filenames and omit home paths, screenshots of your own directories and private logs.

1. Fork the repo and build the worker using the [quick start](README.md#try-it).
2. Run `./test.sh` from the checkout with Blood 0.0.23 and Python 3.9 or later.
3. Include the expected ordering and the actual reply for a search bug. Add a regression test that fails before your change and passes afterward.
4. For performance work, use the [two synthetic workloads](benchmarks/README.md) on the same machine before and after the change. Include workload size, hardware, software versions, median, 95th percentile and memory. Keep startup and steady-state comparisons separate.

Keep disk discovery, host integration and file access outside the index. The core library needs no host capabilities. The worker and Python client are examples of consumers.
