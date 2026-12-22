# Contributing

Build with a Docker engine that supports Linux x86-64 with AVX2.
The [runner](run) streams sources to a pinned compiler container and
does not require a shared host directory.

| Command | Check |
| --- | --- |
| `./run tests/validation.rt` | Run a single suite |
| `./run test` | Run every test program |
| `./run prove` | Build the library and check the AnTT proofs |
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

The library is plain Rattle, and `./run prove` checks every crate and the
public [learning target](BUILD.bazel). When a call meets the function's
requirements, the library is proved to stay inside its slices, not to overflow
an integer and not to panic. `Matrix::row(i)` requires `i < rows()`. Functions
that fit or predict with your own estimator can panic if it does.

`holdout`, `counting` and `numeric` use `#![total]`, so they are also proved
to finish. The [holdout crate](holdout/src/lib.rt) covers fold positions.

| Function | What its contract covers |
| --- | --- |
| `train_index` | Map a training position past the excluded interval. Check bounds, exclusion and the invalid-input sentinel. |
| `fold_bounds` | Specify the endpoints of each balanced validation block, including the first and last boundaries, nonempty valid blocks and invalid requests. |
| `fold_for_row` | Map a valid position to a fold whose endpoints contain it, and use a sentinel for invalid inputs. |
| `split_rows` | Return exactly the rows of the interval, and exactly the others in order. |

The [counting crate](counting/src/lib.rt) covers labels and row plans.

| Function | What its contract covers |
| --- | --- |
| `agreements`, `class_counts` | Equal the counts defined over the two label columns. |
| `distinct`, `encode` | Return the labels in strictly ascending order. Each code leads back to its value. |
| `confusion` | Every cell equals the number of rows with its actual and predicted label. |
| `in_order`, `shuffle`, `holdout_rows` | Shuffle by one exact sequence of swaps. Put each row on exactly one side. |
| `members` | Return exactly the rows of a group fold, and exactly the others. |
| `gather` | Copy exactly the requested rows of a table. |

The [numeric crate](numeric/src/lib.rt) covers prediction and transforms.
Its contracts name the exact 64-bit floating-point operations and their
order. They make no claim about the distance to a real-number result.

| Function | What its contract covers |
| --- | --- |
| `lookup` | Return the leaf at the end of the path that the thresholds select. |
| `largest`, `nearest` | Return the first best position. |
| `squared`, `linear` | Equal a left-to-right sum of squared differences or products. |
| `fill`, `standardize`, `restore` | Give each cell from its value and its column's statistics. |

The other crates build on these.

| Crate | What its contracts cover |
| --- | --- |
| [tables](tables/src/lib.rt) | A matrix always holds height times width values. `row` and `select` return the right rows. `hstack` has its size only. |
| [wire](wire/src/lib.rt) | The exact bytes that are written, and what is left after each read. |
| [scaling](scaling/src/lib.rt) | The learned means and scales, and every cell of a transform. One-hot encoding has its size only. |
| [scores](scores/src/lib.rt) | Accuracy, the confusion matrix, precision, recall, F1, the report, MAE, MSE, RMSE and R². |
| [linear_models](linear_models/src/lib.rt) | Predictions from the coefficients, and the label that each score gives. |
| [model_selection](model_selection/src/lib.rt) | Each row lands on exactly one side of every split. Every training row of a time window comes before its test rows. Cross-validation returns one prediction per row. A search returns the index of a candidate. |
| [pipelines](pipelines/src/lib.rt), [mixed_tables](mixed_tables/src/lib.rt) | Equal column lengths, and the size of each transformed table. |
| [neighbor_models](neighbor_models/src/lib.rt), [cluster_models](cluster_models/src/lib.rt), [tree_models](tree_models/src/lib.rt) | One prediction per row, and valid trees after a fit or a load. |

These have runtime tests only:

- The coefficients that a linear fit finds, the clusters of k-means, the splits
  that a tree picks, and that the returned neighbors are the nearest.
- `roc_auc_score`, `log_loss`, the probabilities and the silhouette score.
- That each row is tested once over all folds, that classes are balanced, and
  that groups stay together.
- That a saved model loads as the same model.

A contract says what a successful call returns. It does not say when a call
succeeds. Example, test and benchmark programs compile with `--unproved`. See
the [split tests](tests/split.rt), [time and group tests](tests/time.rt),
[mixed backtests](tests/mixed_time.rt) and the
[worker-count checks](examples/integrations/train.rt).

