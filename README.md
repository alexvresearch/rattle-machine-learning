<p align="center">
  <img src="assets/learning.svg" width="96" alt="">
</p>
<h1 align="center">Machine learning for Rattle</h1>
<p align="center">Train models, compare predictions on held-out data and save fitted pipelines.</p>
<p align="center">
  <a href="https://github.com/alexvresearch/rattle-machine-learning/releases/latest"><img src="https://img.shields.io/github/v/release/alexvresearch/rattle-machine-learning" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/alexvresearch/rattle-machine-learning" alt="Apache License 2.0"></a>
</p>
<p align="center">
  <strong><a href="#quick-start">Quick start</a></strong> ·
  <a href="docs/README.md">Documentation</a> ·
  <a href="API.md">API reference</a> ·
  <a href="#examples">Examples</a> ·
  <a href="#compare-with-scikit-learn">Benchmarks</a> ·
  <a href="#contributing">Get help</a>
</p>

**rattle-machine-learning** brings familiar [scikit-learn](https://scikit-learn.org/)
workflows to [Rattle](https://github.com/anthropics/rattle). Fit a
[mixed pipeline](docs/README.md#fit-numeric-and-categorical-columns-together)
inside each validation fold so it learns scales and categories only from
training rows. Save those transformations with the model and reuse them
on new data without Python.

[Version 0.7.0](CHANGELOG.md) includes the features marked as available on main.

## Installation

[Add the library to a Rattle project](docs/install.md#add-the-library-to-a-rattle-project)
or try the example with Docker. The pinned toolchain runs on Linux x86-64
with AVX2, under translation on Apple silicon. The library declares that
target, so it doesn't support the community macOS port.
You can also [use a compiler that you built](docs/install.md#use-a-compiler-that-you-built)
from Anthropic's source, without Docker.

```sh
git clone --branch v0.7.0 https://github.com/alexvresearch/rattle-machine-learning.git
cd rattle-machine-learning
./run
```

The library is written in plain Rattle. You can import it from plain Rattle
and from files that use the Rust dialect. The runner builds examples with
`--unproved`. Run `./run prove` to check the library's
[AnTT contracts](CONTRIBUTING.md#proof-coverage). The quality of a fitted model
has runtime tests.

## Quick start

The [example](examples/quickstart.rt) learns two classes of parts from
six measurements. It scales the new measurements using the training
statistics and takes a vote among the three nearest examples.

```rust
use learning::{Classifier, ClassifierModel, Matrix, Pipeline};
use learning::neighbors::KNeighborsClassifier;

fn main() {
    // Each row contains the length and width of a part in millimeters.
    let x = Matrix::new(6, 2, vec![
        10.0, 4.0,   12.0, 5.0,   11.0, 4.0,
        25.0, 9.0,   22.0, 8.0,   24.0, 9.0,
    ]).unwrap();
    let labels = [0, 0, 0, 1, 1, 1];

    let pipeline = Pipeline::new(KNeighborsClassifier::new(3)).standardize();
    let model = pipeline.fit(&x, &labels).unwrap();
    let parts = Matrix::new(2, 2, vec![11.0, 5.0, 23.0, 9.0]).unwrap();
    let predictions = model.predict(&parts).unwrap();
    assert_eq!(predictions, vec![0, 1]);
    println!("{predictions:?}");
}
```

```text
[0, 1]
```

## Examples

| Task | Example | Guide |
| --- | --- | --- |
| Score sparse one-hot rows and expand them on demand (main) | [one_hot_indices.rt](examples/one_hot_indices.rt) | [Sparse one-hot rows](API.md#sparse-one-hot-rows) |
| Choose among three classes with logistic regression | [multiclass.rt](examples/multiclass.rt) | [Class order and probabilities](docs/README.md#fit-one-logistic-model-per-class) |
| Weigh missed faults against false alarms | [imbalance.rt](examples/imbalance.rt) | [Class weights and balanced accuracy](docs/README.md#when-one-class-is-rare) |
| Fit a tree to the previous model’s errors (main) | [boosting.rt](examples/boosting.rt) | [Gradient boosting](docs/README.md#fit-the-error-left-by-a-tree) |
| Let boosting choose its number of trees (main) | [early_stopping.rt](examples/early_stopping.rt) | [Boosting for two classes](API.md#boosting-for-two-classes) |
| Find similar rows with an index (main) | [indexed_neighbors.rt](examples/indexed_neighbors.rt) | [Search with an index](API.md#search-with-an-index) |
| Compare accuracy, balanced accuracy and macro F1 when faults are rare (main) | [choose_score.rt](examples/choose_score.rt) | [Choosing a score](docs/README.md#choose-a-classifier-score) |
| Choose a regression loss (main) | [choose_loss.rt](examples/choose_loss.rt) | [Squared and absolute errors](docs/README.md#choose-a-regression-loss) |
| Compare ridge penalties across folds | [regression.rt](examples/regression.rt) | [Model selection](docs/README.md#compare-models) |
| Train and reload a forest on mixed columns | [forest.rt](examples/forest.rt) | [Saving a model](docs/README.md#save-a-model) |
| Compare forecasts with a reporting delay (main) | [forecast.rt](examples/forecast.rt) | [Time windows](docs/README.md#forecast-with-a-reporting-delay) |
| Estimate out-of-bag predictions and count votes per row (main) | [out_of_bag.rt](examples/out_of_bag.rt) | [Out-of-bag votes](API.md#out-of-bag-votes) |
| Score mixed rows with sparse indicators (main) | [sparse_mixed.rt](examples/sparse_mixed.rt) | [Feature indices](API.md#sparse-mixed-rows) |
| Fit and save a model on sparse one-hot rows (main) | [sparse_fit.rt](examples/sparse_fit.rt) | [Fit sparse rows](API.md#fit-sparse-rows) |
| Compare sparse and dense models and score the whole search (main) | [choose_family.rt](examples/choose_family.rt) | [Score the choice itself](docs/README.md#score-the-choice-itself) |
| Reload a sparse regression predictor (main) | [sparse_linear.rt](examples/sparse_linear.rt) | [Sparse linear scoring](API.md#sparse-linear-scoring) |
| Separate classes by a wide margin (main) | [linear_svm.rt](examples/linear_svm.rt) | [Linear support vector machine](API.md#linear-support-vector-machine) |
| Choose how many PCA directions to keep (main) | [projected.rt](examples/projected.rt) | [PCA in a pipeline](API.md#directions-inside-a-pipeline) |
| Record how a model was trained and check a rerun (main) | [manifest.rt](examples/manifest.rt) | [Training record](API.md#record-how-a-model-was-trained) |
| Turn margins into probabilities and choose a cutoff (main) | [calibration.rt](examples/calibration.rt) | [Probability calibration](API.md#probability-calibration) |
| Fit three products together and weight some orders (main) | [multinomial.rt](examples/multinomial.rt) | [One logistic model for all classes](API.md#one-logistic-model-for-all-classes) |
| Route tickets from token counts (main) | [naive_bayes.rt](examples/naive_bayes.rt) | [Multinomial naive Bayes](API.md#multinomial-naive-bayes) |
| Learn from each day's tickets (main) | [daily_tickets.rt](examples/daily_tickets.rt) | [Count in batches](API.md#count-in-batches) |
| Follow a relation that changes over time (main) | [online.rt](examples/online.rt) | [One row at a time](API.md#one-row-at-a-time) |
| Classify parts by continuous measurements (main) | [gaussian.rt](examples/gaussian.rt) | [Gaussian naive Bayes](API.md#gaussian-naive-bayes) |
| Replace four columns with two | [reduce.rt](examples/reduce.rt) | [Fewer columns](API.md#fewer-columns) |
| Compare K-means starts on data with outliers | [cluster_starts.rt](examples/cluster_starts.rt) | [Starting centers](docs/README.md#choose-k-means-starting-centers) |

Run `./run examples/forest.rt` or choose another file from [examples/](examples/). The [CSV workflow](examples/integrations/train.rt)
uses Rattle DataFrame to read the data and Rattle Parallel to fit trees
concurrently. Try it with `./run workflow`. To train a forecast and score
a separate CSV in a new process, run
[`sh examples/integrations/run.sh forecast`](docs/README.md#forecast-orders-in-a-new-process).
To score a [DataFrame by column name](docs/README.md#score-a-dataframe-by-column-name),
run `sh examples/integrations/run.sh scoring`.

## Compare with scikit-learn

These are **median milliseconds** for a fresh fit and 256 predictions or
transformations. Lower is faster. Both libraries used the same synthetic
inputs. The last column compares outputs on held-out rows.

| Workload | Rattle | scikit-learn 1.8.0 | Held-out results |
| --- | ---: | ---: | --- |
| Standard scaling | 0.058 | 0.609 | First column within 5.33 × 10⁻¹⁵ |
| Ridge regression | 0.483 | 0.525 | Predictions within 2.40 × 10⁻¹⁴ |
| Five-neighbor classification | 9.783 | 4.014 | Same labels |
| K-means, fixed centers | 4.849 | 2.745 | Same assignments |
| Random forest classification | 11.508 | 33.083 | Both classified 256 of 256 correctly |
| Random forest regression | 23.251 | 41.429 | RMSE of 0.1041 vs 0.0827 |
| One-hot encoding, scaling and ridge | 1.213 | 4.415 | Predictions within 1.85 × 10⁻¹⁴ |
| Ridge, four rolling windows | 0.939 | 1.808 | Predictions within 1.43 × 10⁻¹⁴ |

Scikit-learn finished the nearest-neighbor and fixed-center K-means
workloads sooner. Rattle trained and ran both forests in less time.
For regression, scikit-learn's forest had lower root mean squared error
(RMSE). The two libraries can draw different bootstrap samples from
the same seed.

Each run used 4,096 training rows, except for rolling validation, which
used four 2,048-row windows and 64 predictions per window. We ran seven
rounds on one Linux x86-64 Docker CPU under Rosetta on an Apple M4 Pro.
Translation can affect the two libraries differently. See
[the tested revision, 23e15ae](https://github.com/alexvresearch/rattle-machine-learning/tree/23e15aea1b002d61ca2e4dae693205ed1b8e13db),
[timing ranges and method](benches/README.md#fit-and-predict-on-4096-rows)
and [raw samples](benches/comparison.json).

## K-means with outliers

The comparison above fixes the starting centers. By default,
`KMeans::new(4).fit(&points)` uses one greedy k-means++ start with seed 0.
For ten starts, use `KMeans::new(4).with_kmeans_plus_plus(42, 10).fit(&points)`.
The fit keeps the lowest inertia, the sum of squared distances to the
assigned centers. The earlier `with_farthest_first()` rule starts at the
first row and can spend a center on a distant outlier.

<details>
<summary>Compare fit times, inertia and cluster recovery across starting methods</summary>

In the [example with 2,000 points and eight outliers](examples/cluster_starts.rt),
the default and the ten-start fit both reached inertia 12,807.85.
Farthest-first gave 408,810.99. The example checks that the ten-start
fit kept all four groups together.

```sh
./run examples/cluster_starts.rt
```

In a separate test with four grids and four outliers, a successful fit
kept each grid together and assigned it a distinct cluster. Fit times
include initialization and all restarts. The randomized runs measured
time at seed 0 and checked recovery across seeds 0 through 19.

| Initialization | Rattle fit | scikit-learn fit | Rattle recovery | scikit-learn recovery |
| --- | ---: | ---: | ---: | ---: |
| Farthest first | 0.029 ms | 0.675 ms | 0/1 | 0/1 |
| Greedy k-means++, one start | 0.051 ms | 0.887 ms | 19/20 | 20/20 |
| Greedy k-means++, ten starts | 0.512 ms | 3.836 ms | 20/20 | 20/20 |

Farthest first is deterministic. The Python benchmark supplied an
equivalent NumPy initializer for that row. The [seeding protocol](benches/seeding.md)
explains the 404-point dataset and the recovery check.

</details>

## Documentation

- [User guide](docs/README.md) and [API reference](API.md) for the `learning` crate.
- [Model snapshots](API.md#persistence) for supported formats and stored data.
- [Benchmark results](benches/README.md) and [forest training comparisons](benches/forests.md) for timings and prediction quality.

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Project history](docs/history.md)

## Contributing

[Ask a usage question](https://github.com/alexvresearch/rattle-machine-learning/discussions),
[report a bug](https://github.com/alexvresearch/rattle-machine-learning/issues)
or read the [contribution guide](CONTRIBUTING.md) for local checks and pull requests.

## License

Copyright 2026 [alexvresearch](https://github.com/alexvresearch). Licensed under the [Apache License 2.0](LICENSE).
