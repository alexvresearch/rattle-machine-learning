# Random forest training

The updated batch fit reduced median training time by
**38–52%** across six synthetic workloads. All six saved forests were
byte-for-byte identical to the earlier Rattle models. Both Rattle
revisions made the same predictions on every held-out row.

On this single-CPU Docker run, the updated Rattle library trained faster
than scikit-learn in all six cases. The host ran x86-64 code through
Rosetta. Native performance and performance on real datasets remain open.

[Raw samples](forests.json) · [Before, e41030a](https://github.com/alexvresearch/rattle-machine-learning/tree/e41030a8b76519f60ea68ec150daa83f6b0cc81d) · [After, 8858270](https://github.com/alexvresearch/rattle-machine-learning/tree/8858270841dad935424dbdcf7ec5a889059b8b10) · [Driver](forests.py) · [Rattle worker](workflows.rt)

## Fit time

Each cell gives **median milliseconds (minimum–maximum)** over nine rounds.
The last column measures the reduction relative to the earlier Rattle fit.

| Input and model | Rows | Rattle before | Rattle after | scikit-learn | Time saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standard classifier | 4,096 | 22.12 (21.56–22.72) | 11.21 (10.97–11.63) | 30.37 (27.28–39.12) | 49.3% |
| Standard regressor | 4,096 | 36.69 (35.85–38.01) | 22.76 (22.38–23.74) | 40.10 (38.77–41.71) | 38.0% |
| Skewed classifier | 16,384 | 86.34 (84.28–88.80) | 41.79 (40.86–42.56) | 81.29 (77.94–85.99) | 51.6% |
| Skewed regressor | 16,384 | 130.90 (129.10–135.29) | 71.00 (69.92–72.12) | 105.37 (103.42–114.00) | 45.8% |
| Distinct classifier | 16,384 | 100.31 (99.09–101.38) | 48.86 (47.67–51.29) | 122.74 (120.98–125.43) | 51.3% |
| Distinct regressor | 16,384 | 162.63 (159.06–169.91) | 83.04 (80.78–86.59) | 164.19 (159.62–173.25) | 48.9% |

## Predict time and total time

Each prediction batch contains 256 rows. The last three columns give
the median of each round's fit time plus its prediction time. All times
are in milliseconds. The [raw data](forests.json) include individual
samples and ranges for both phases and their sum.

| Input and model | Predict before | Predict after | Predict scikit-learn | Total before | Total after | Total scikit-learn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard classifier | 0.0817 | 0.0778 | 0.8122 | 22.21 | 11.29 | 31.15 |
| Standard regressor | 0.1066 | 0.1048 | 0.9741 | 36.79 | 22.85 | 41.11 |
| Skewed classifier | 0.1046 | 0.1005 | 0.9849 | 86.45 | 41.88 | 82.37 |
| Skewed regressor | 0.1062 | 0.1012 | 0.9035 | 131.01 | 71.11 | 106.43 |
| Distinct classifier | 0.0966 | 0.0912 | 0.9048 | 100.39 | 48.96 | 123.65 |
| Distinct regressor | 0.1041 | 0.1145 | 1.0770 | 162.74 | 83.15 | 165.41 |

The regressor on distinct values took 10% longer to predict a batch in
the newer build, a difference of about 10 microseconds. The observed
ranges overlap (0.0993–0.1131 ms before and 0.0929–0.1348 ms after).
Both builds use the same prediction code.

## Model quality

The engines can draw different bootstrap samples and choose different
splits for the same seed. The classifier columns report accuracy against
the test labels and the number of rows where the two engines disagree.
The regression columns give root mean squared error against the targets
and the mean and maximum absolute differences between the predictions.
The same Rattle scores apply to both revisions.

| Input | Rattle accuracy | scikit-learn accuracy | Disagreements | Rattle RMSE | scikit-learn RMSE | Mean / max difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard | 100.00% | 100.00% | 0 | 0.10406 | 0.08268 | 0.05104 / 0.43035 |
| Skewed | 100.00% | 98.44% | 4 | 0.10365 | 0.10544 | 0.05586 / 0.24141 |
| Distinct | 99.61% | 98.83% | 4 | 0.07111 | 0.08330 | 0.05490 / 0.22976 |

Scikit-learn had lower regression error on the standard input. Rattle
had lower regression error on the two larger inputs. These comparisons
use one forest seed and one test split per input.

## What changed

In a separate instrumented run of the earlier library, sorting feature
values took 56–61% of fit time on the standard and skewed inputs.
The new [batch fit](../tree_models/src/forest.rt) validates inputs once and shares
encoded class labels across trees. It [ranks feature values](../tree_models/src/order.rt)
on demand, then uses stable counting or radix passes to order the rows
at each split. Repeated values retain their order within the node. This
preserves bootstrap duplicates and the order of floating-point additions
for regression. Small nodes can still use a comparison sort.

Rank arrays use at most 64 MiB per fit. Sorting buffers, feature metadata
and trees use additional memory. The cache is temporary and individual
`fit_tree` calls bypass it. [Binary splits](../tree_models/src/classifier.rt) can also
compute Gini scores from two integer counts. The timing tables measure
all of these changes together, with instrumentation removed.

## Method

- Both builds used the same worker and compiler with `-O3 --unproved`.
  The [runner](local.sh) rebuilt the earlier library from Git. The
  [driver](forests.py) compared complete Rattle snapshots outside the
  timers and checked the two builds' predictions on every round. The JSON
  includes snapshot lengths and SHA-256 digests.
- All three engines used six features, 11 bootstrap trees of depth at most
  seven and seed 42. Classification used Gini impurity and two features
  per split. Regression used squared error and three features per split.
  The [scikit-learn estimators](workflows.md#workloads) used one job.
- The [standard features](protocol.md#data) have up to 997 values per
  column. The [skewed input](workflows.md) creates additional ties.
  The distinct input adds `((7907*i + 23*j) % 1048576) / (1048576*997)`
  to row `i`, column `j` of the standard features. The driver checks
  that each such column has unique values. Both programs recompute all
  targets from the resulting features.
- The three engines rotated through first, second and third place three
  times each. Each round ran one warmup per engine followed by a fresh
  timed fit and prediction. Estimator construction, process startup,
  input generation, output and validation were outside the timers.
- The host was an Apple M4 Pro running Linux x86-64 Docker under Rosetta.
  All processes used guest CPU 7 with one thread per native pool.
  Python 3.12.16 used scikit-learn 1.8.0, NumPy 2.5.5 and SciPy 1.18.1.
  No other containers ran during measurement.

## Reproduce

Run from a Git checkout with Docker available and other CPU-intensive
work idle. A shallow clone may need
`git fetch --depth=1 origin e41030a8b76519f60ea68ec150daa83f6b0cc81d`.
The smoke check uses 512 training rows and one round per case.

```sh
./run benchmark --forests --smoke
./run benchmark --forests > /tmp/forests.json
```
