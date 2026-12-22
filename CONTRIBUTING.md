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
| `./run benchmark --smoke` | Check the original four workloads against scikit-learn |
| `./run benchmark --workflows --smoke` | Check both forests, a mixed pipeline, rolling predictions and a tree snapshot |
| `./run benchmark --workflows --smoke --skewed` | Repeat with tied features and a frequent category |
| `./run benchmark --forests --smoke` | Compare forest snapshots and predictions with the [baseline revision](benches/forests.md) and score against scikit-learn |
| `./run benchmark --seeding --smoke` | Check initialization, assignments and inertia against scikit-learn |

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
   choose the relevant [benchmark](benches/README.md) and compare both
   revisions with other CPU-intensive work idle.

## Proof coverage

The [holdout module](holdout/src/lib.rt) uses `#![total]` and the
[AnTT default tactic](holdout/proofs/Lib.antt). `./run prove` checks
23 postconditions across three functions.

| Function | Clauses | What they cover |
| --- | ---: | --- |
| `train_index` | 8 | Map a training position past the excluded interval. Check bounds, exclusion and the invalid-input sentinel. |
| `fold_bounds` | 9 | Specify the endpoints of each balanced validation block, including the first and last boundaries, nonempty valid blocks and invalid requests. |
| `fold_for_row` | 6 | Map a valid position to a fold whose endpoints contain it, and use a sentinel for invalid inputs. |

The proof concerns positions in an ordering. [Boundary tests](holdout/tests/main.rt)
also check the functions at machine-width limits. [Split tests](tests/split.rt)
compare `assignments()` with actual train and validation indices in the
original row order.

Shuffling, stratification, group assignment, timestamp windows, fitted
transforms, numerical algorithms and the full pipelines have runtime tests.
The [learning target](BUILD.bazel) uses `proved = False`. Example and
benchmark binaries compile with `--unproved`. See [time and group tests](tests/time.rt),
[mixed backtests](tests/mixed_time.rt) and the [worker-count checks](examples/integrations/train.rt).
