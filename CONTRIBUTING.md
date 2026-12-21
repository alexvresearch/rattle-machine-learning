# Contributing

Build with a Docker engine that supports Linux x86-64 with AVX2.
The [runner](run) streams sources to a pinned compiler container and
does not require a shared host directory.

| Command | Check |
| --- | --- |
| `./run tests/validation.rt` | Run a single suite |
| `./run test` | Run the holdout and machine learning test programs |
| `./run prove` | Build the library and check the AnTT holdout proof |
| `./run check` | Run the suites, all standalone examples and the proof build |
| `./run workflow` | Run the optional CSV, parallel fitting and file round trip |
| `./run benchmark --smoke` | Validate held-out outputs against scikit-learn |

## Change a model

1. Add a small failing case under [tests](tests) that exercises the public
   estimator. Include an independent calculation or an explicit expected result.
2. Cover invalid dimensions, missing or non-finite inputs and deterministic
   tie handling where applicable. Check empty prediction batches.
3. Keep fitted state separate from the estimator configuration. When a
   transform learns data-dependent parameters, change held-out values in
   a test and verify the training state stays fixed.
4. Update [the API reference](API.md) and run `./run check`. Include the
   command and its result in a pull request. For performance changes,
   follow the [benchmark protocol](benchmarks/protocol.md) on both revisions.

## Proof coverage

The [holdout function](holdout/src/lib.rt) is total. Its
[eight postconditions](holdout/proofs/Lib.antt) specify how to map the
training position `i` past a contiguous validation interval. They include
bounds and exclusion from the interval, and a sentinel for invalid input.
[Boundary tests](holdout/tests/main.rt) exercise empty intervals, oversized
indices and machine-width limits.

[FoldPlan](src/selection.rt) uses the function to index an ordering of rows.
Shuffling, stratification, the construction of that ordering, fitted
statistics, numerical algorithms and full pipelines have runtime tests.
The [learning target](BUILD.bazel) uses `proved = False`. The example
runner compiles with `--unproved`.
