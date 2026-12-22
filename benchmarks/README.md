# Training and prediction benchmarks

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

## Original workloads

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
  The [ridge estimator](../src/linear.rt) applies Givens rotations,
  and [nearest neighbors](../src/neighbors.rt) scans the training set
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
