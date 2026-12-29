# Training and prediction benchmarks

[Latest comparison · Standardizing Ridge inputs one row at a time](workload-rows.md)

[Previous comparison · Reusing validation across Ridge fits](workload-finiteness.md)

[Previous comparison · Ridge regression with the updated QR solver](workload-tuning.md)

[Earlier changes to validation and scaling](workload-optimization.md)

[Ridge and logistic fits on sparse one-hot rows](sparse.md)

[NYC green taxi pickups one hour ahead](taxi.md) · [Hourly office demand on a two-week holdout](workload.md)

## Fit and predict on 4,096 rows

[Raw reports](comparison.json) · [Tested revision 23e15ae](https://github.com/alexvresearch/rattle-machine-learning/tree/23e15aea1b002d61ca2e4dae693205ed1b8e13db) · [Basic models](protocol.md) · [Workflows](workflows.md) · [Starting centers](seeding.md)

Each cell shows **median milliseconds (minimum–maximum)** over seven
rounds. The first four cases time a fit and a batch of 256 predictions
or transformations together. For the next four, add the fit and predict
times within each round before taking the median. This preserves the
pairing of slow and fast phases.

| Workload | Rattle | scikit-learn 1.8.0 |
| --- | ---: | ---: |
| Standard scaling | 0.058 (0.053–0.072) | 0.609 (0.569–0.899) |
| Ridge regression | 0.483 (0.471–0.501) | 0.525 (0.501–0.904) |
| Five-neighbor classification | 9.783 (9.523–10.068) | 4.014 (3.833–4.725) |
| K-means, fixed centers | 4.849 (4.582–5.101) | 2.745 (2.435–2.988) |
| Random forest classification | 11.508 (10.813–11.908) | 33.083 (30.987–33.689) |
| Random forest regression | 23.251 (22.919–23.671) | 41.429 (39.542–62.423) |
| One-hot encoding, scaling and ridge | 1.213 (1.063–1.284) | 4.415 (3.363–4.898) |
| Ridge, four rolling windows | 0.939 (0.917–1.112) | 1.808 (1.678–2.317) |

- All three reports use one guest CPU on an Apple M4 Pro running x86-64
  Linux Docker through Rosetta. Rattle used `-O3 --unproved`. Python 3.12.16
  used NumPy 2.5.5 and SciPy 1.18.1. Native thread pools used one thread.
  The engines alternated order with one warmup before each measurement.
  Startup, input generation, printing and output checks were outside the timers.
- Both forests use 11 trees, bootstrap sampling and a depth limit of seven.
  The mixed pipeline has two numeric columns and one categorical column.
  Rolling regression sums four fits on windows of 2,048 rows and four
  predictions on 64 rows each, with a three-row gap.
- Class labels and fixed-center cluster IDs matched exactly. The forest
  regressor had a root mean squared error of 0.10406 in Rattle and 0.08268
  in scikit-learn. For ridge, mixed and rolling predictions the maximum
  absolute differences were 2.40e-14, 1.84e-14 and 1.42e-14 respectively.
  Scaling covered six columns and checked the first, with a maximum
  absolute difference of 5.33e-15.
- Five-neighbor classification took 9.783 ms here and 5.626 ms in the
  [earlier Rattle run](results.json). The runs used different revisions
  and ran separately. They do not isolate the cause of the difference.
- The fixed-center case runs Lloyd's algorithm once from the same three
  rows. The separate seeding report measures fit alone on 404 points
  with four centers. It includes the cost of choosing those centers.

To reproduce the [README tables](../README.md), run `./run benchmark`,
`./run benchmark --workflows` and `./run benchmark --seeding` with
other CPU-intensive jobs idle. The `base`, `workflows` and `seeding`
keys in [comparison.json](comparison.json) contain the three outputs.

## Random forests

[Compare forest training before and after optimization](forests.md)
on three synthetic inputs. Median training time fell 38–52% across
the six cases on one translated x86-64 CPU. The report includes held-out
scores, scikit-learn timings and [all nine rounds](forests.json).
Both Rattle builds produced identical model bytes and predictions.

## K-means seeding

[Compare three initialization settings](seeding.md) on four grids with
outliers. The test checks inertia and cluster membership over 20 seeds,
and measures the time spent fitting from one or ten starts.

## Earlier workflow results

[Compare training, batch prediction and snapshots](workflow-results.md)
on 4,096 rows and 16,384 rows with skewed features. The comparison includes
classification and regression forests, a mixed numeric and categorical
pipeline, rolling evaluation and tree serialization. It reports prediction
differences and model sizes alongside timings.

On the larger input, the earlier Rattle classifier predicted 256 rows
in 0.101 ms and scikit-learn took 0.885 ms. Training those models took
83.24 ms and 75.68 ms respectively. Both measurements are medians of
seven rounds on a single guest CPU under Rosetta.

[Workflow protocol](workflows.md) · [Standard input](workflows.json) · [Skewed input](skewed.json)

## Earlier basic model results

On the earlier single-CPU Linux Docker run, Rattle had lower median times for
standard scaling and ridge regression. Scikit-learn had lower medians for
five-neighbor classification and K-means. Timings include a fresh fit on
4,096 rows and prediction or transformation of 256 held-out rows. Each
row has six numeric features.

## Results

Each cell reports **median milliseconds (minimum–maximum)** over seven
alternating rounds. Lower is faster. The last column reports differences
between the engines on held-out outputs.

| Workload | Rattle | scikit-learn 1.8.0 | Maximum absolute difference |
| --- | ---: | ---: | ---: |
| Ridge regression | 0.448 (0.429–0.480) | 0.560 (0.492–1.006) | 2.40e-14 |
| Five-neighbor classification | 5.626 (5.606–5.643) | 3.925 (3.798–4.287) | Exact labels |
| Standard scaling | 0.055 (0.050–0.060) | 0.525 (0.494–0.598) | 5.33e-15 |
| K-means | 4.797 (4.655–4.922) | 2.671 (2.480–3.232) | Exact labels |

[Raw samples](results.json) · [Tested revision 5557540](https://github.com/alexvresearch/rattle-machine-learning/tree/55575404a5e7a13e959419c6e6e85c0022322688) · [Protocol](protocol.md)

- The driver checked 14,336 values across the timed runs and warmups.
  It compared all class and cluster IDs exactly. Numeric outputs used
  an absolute tolerance of `1e-9` plus `1e-9` times the reference magnitude.
  For scaling, it checked the first column after both engines transformed
  all six columns. These comparisons measure numerical agreement on
  the generated input. They give no estimate of predictive quality.
- The host was an Apple M4 Pro running x86-64 Linux under Colima and
  Rosetta. Both processes used guest CPU 7. The measured BLAS and
  OpenMP thread counts were one. Translation can affect the two engines
  differently. Native x86-64 performance remains unmeasured.
- Rattle used `-O3 --unproved`. Python 3.12.16 used NumPy 2.5.5, SciPy
  1.18.1 and scikit-learn 1.8.0. Startup, data generation, validation
  and printing were outside the timer.
- The comparison includes the costs of each library's public API. On
  small problems, array validation and model setup can be a substantial
  part of elapsed time. The implementations also use different solvers.
  The [ridge estimator](../linear_models/src/lib.rt) applies Givens rotations,
  and [nearest neighbors](../neighbor_models/src/lib.rt) scans the training set
  with a bounded heap per query.

## Distance calculation

The [earlier version](https://github.com/alexvresearch/rattle-machine-learning/tree/eeb5b989267b34e527f58aed263d40218382ce20)
rescaled partial Euclidean distances for every coordinate. The
[updated calculation](https://github.com/alexvresearch/rattle-machine-learning/commit/7276e0aa8c02d13e798baa9963ab564ceb52999d)
sums squared differences directly and falls back to rescaling when the sum
is zero, subnormal or non-finite. The workload evaluates 1,048,576 distances
per fit and prediction. The earlier nearest-neighbor median and range were
19.272 (19.038–19.438) ms. [Extreme-value tests](../tests/neighbors.rt)
cover distances whose squares overflow or underflow.

| Rattle workload | [Earlier median, ms](baseline.json) | [Updated median, ms](results.json) |
| --- | ---: | ---: |
| Ridge regression | 0.467 | 0.448 |
| Five-neighbor classification | 19.272 | 5.626 |
| Standard scaling | 0.054 | 0.055 |
| K-means | 4.749 | 4.797 |

The other three operations did not change their algorithms between runs.
Their small timing changes illustrate run-to-run variation.

## Reproduce

Use Docker on Linux x86-64. The first comparison downloads the pinned
[Python packages](requirements.txt) into a Docker volume. The timing
container runs offline.

```sh
./run benchmark --forests --smoke
./run benchmark --forests > /tmp/forests.json
./run benchmark --seeding --smoke
./run benchmark --seeding > /tmp/seeding.json
./run benchmark --smoke
./run benchmark > /tmp/results.json
./run benchmark --workflows --smoke
./run benchmark --workflows > /tmp/workflows.json
./run benchmark --workflows --size 16384 --skewed > /tmp/skewed.json
```

See [the Rattle worker](worker.rt), [the Python driver](compare.py)
and [the input and timing protocol](protocol.md).
