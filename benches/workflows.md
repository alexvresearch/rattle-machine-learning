# Workflow benchmarks

[Measured results](workflow-results.md) · [Raw samples](workflows.json) · [Skewed input](skewed.json)

Measure training and batch prediction separately for two forests, a mixed
table and a rolling evaluation. A fifth case measures how much space a
fitted tree takes and how long it takes to save and reload in memory.

Run from the repository root with Docker available and other CPU-intensive
work idle.

```sh
./run benchmark --workflows --smoke
./run benchmark --workflows > /tmp/workflows.json
./run benchmark --workflows --size 16384 --skewed > /tmp/skewed.json
```

The smoke check uses 512 training rows and one round. A full run defaults
to 4,096 training rows and seven rounds. Choose 512 to 1,000,000 rows and
at least five rounds. Each case evaluates the same 256 held-out rows per
round using the [shared data generator](protocol.md#data).

The optional `--skewed` input squares column 0, rounds column 1 down to a
multiple of 1/8 and sets column 3 to 0.25 for every row whose index is
not divisible by five. Those rows also get category `g0` before introducing
the unknown test labels. Both generators recompute the numeric and binary
targets from the changed columns. This adds ties and a frequent category.

## Workloads

| Case | Model and input | Measurements |
| --- | --- | --- |
| `forest` | [Random forest classifier](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestClassifier.html) on six columns with Gini impurity and two candidate features per split | Fit and predict binary labels |
| `regression` | [Random forest regressor](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestRegressor.html) on six columns with squared error and three candidate features per split | Fit and predict numeric targets |
| `mixed` | [Column-wise preprocessing](https://scikit-learn.org/1.8/modules/generated/sklearn.compose.ColumnTransformer.html) followed by ridge regression with alpha 1 and an intercept | Fit the pipeline and predict from raw columns |
| `time` | Ridge regression with alpha 1 and an intercept on six columns in four [time-ordered splits](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) | Sum four fits and, separately, four predictions of 64 rows each |
| `snapshot` | Binary decision tree with maximum depth 7 | Save, load and count bytes |

Both forests fit 11 trees to bootstrap samples, with maximum depth 7 and
seed 42. The scikit-learn estimators use one job. Equal seeds provide
repeatability within each engine. The engines can draw different samples
and choose different splits.

For `mixed`, row `i` contains the first two numeric features and category
`g` followed by `i % 7`. Held-out offsets 0, 11, 22 and so on use the unseen
category `unknown`. The pipeline learns numeric means, scales and a category
vocabulary on training rows only. Unseen categories encode as seven zeros.
The Python input is a NumPy object array prepared before timing. Both fit
and prediction include their respective preprocessing steps.

For `time`, the first test block starts at row `N`, where `N` is `--size`.
Each fit uses the preceding `N // 2` training rows with a three-row gap
before the test block. The window advances 64 rows per fit. Previous test
rows can enter a later training window. The data are synthetic, so this
case checks rolling evaluation mechanics and prediction agreement.

For `snapshot`, each engine fits a tree and records its predictions before
timing. The [Python driver](workflows.py) saves the fitted estimator with
[pickle protocol 5](https://scikit-learn.org/1.8/model_persistence.html)
and loads only the bytes it just produced. Each engine predicts again
after loading and requires an exact match to its own original labels.
The byte counts cover each engine's in-memory format. Timing excludes
predictions and file I/O.

## Timing and checks

The driver runs in Linux Docker with scikit-learn 1.8.0 and a Rattle
worker built with `-O3 --unproved`. Both run on the same logical CPU.
The driver limits native thread pools to one thread and checks their
reported sizes. The JSON report includes image and package versions,
CPU settings, host and guest details, source revision and worker hash.

Each round alternates which engine goes first. The Python process stays
loaded, and each Rattle invocation starts a fresh process. Both engines
run one warmup followed by a measured sample with a fresh fit. Timing
excludes startup, data generation, split construction, row slicing,
output formatting and validation. For each measured phase the report
gives all samples, median, minimum and maximum in nanoseconds.

The worker command `.work/bench/workflows CASE N [--skewed]` prints two lines, warmup
first. Each contains two positive durations in nanoseconds, the snapshot
byte count (zero for other cases) and 256 predictions in row order.

- Every run must produce finite, nonconstant predictions and repeat each
  engine's outputs exactly across warmups and rounds. Snapshot sizes must
  also repeat. Classification outputs must be binary.
- For `mixed` and `time`, each Rattle prediction must agree with scikit-learn
  within `1e-8 + 1e-8 * abs(reference)`.
- For classification, the report gives each engine's accuracy and the count
  and fraction of labels that differ between engines. For numeric outputs,
  it gives each engine's root mean squared error against the targets and
  the mean and maximum absolute difference between engines. Forest and tree
  results can differ across engines.

Scores use 256 distinct test rows per case. The `values_compared` count
includes repeated checks of warmup and measured predictions. Seven rounds
over all five cases check 17,920 pairs of values.
