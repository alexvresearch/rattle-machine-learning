<p align="center">
  <img src="assets/learning.svg" width="96" alt="">
</p>
<h1 align="center">Machine learning for Rattle</h1>
<p align="center">
  <strong><a href="docs/README.md">Documentation</a></strong> ·
  <a href="API.md">API reference</a> ·
  <a href="examples/">Examples</a> ·
  <a href="#compare-with-scikit-learn">Benchmarks</a> ·
  <a href="ROADMAP.md">Roadmap</a> ·
  <a href="docs/history.md">Project history</a>
</p>

**rattle-machine-learning** brings familiar [scikit-learn](https://scikit-learn.org/)
workflows to [Rattle](https://github.com/anthropics/rattle). Train classifiers,
regressors and random forests on numeric and categorical data. Cluster
observations, compare models on held-out rows and save fitted pipelines.

A [mixed pipeline](docs/README.md#fit-numeric-and-categorical-columns-together)
learns scaling statistics and categories from the training rows. Fit it
inside each validation fold to keep held-out rows out of preprocessing.
Then [save the fitted pipeline](docs/README.md#save-a-model) and reuse it
in a Rattle application without Python.

Use the `learning` crate on its own or [read a CSV and compare models in parallel](integrations/train.rt)
with [Rattle DataFrame](https://github.com/alexvresearch/rattle-dataframe)
and [Rattle Parallel](https://github.com/alexvresearch/rattle-parallel).

## Installation

[Add the library to a Rattle project](docs/install.md#add-the-library-to-a-rattle-project)
or try the example with Docker. The pinned toolchain runs on Linux x86-64
with AVX2, under translation on Apple silicon. The community macOS port
is untested. The runner builds examples with `--unproved`.

```sh
git clone --branch v0.1.0 https://github.com/alexvresearch/rattle-machine-learning.git
cd rattle-machine-learning
./run
```

## Quick start

The [example](examples/quickstart.rt) learns two classes of parts from
six measurements. It scales the new measurements using the training
statistics and takes a vote among the three nearest examples.

```rust
#![dialect(Rust)]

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
Translation can affect the two libraries differently. See the
[timing ranges and method](benchmarks/README.md#fit-and-predict-on-4096-rows)
and [raw samples](benchmarks/comparison.json).

## K-means with outliers

The timing above uses the same three starting centers for both libraries.
By default, `KMeans::new(4).fit(&points)` uses one greedy k-means++ start
with seed 0. For the earlier behavior, use `with_farthest_first()`. That
rule starts at the first row and picks the farthest points next. A distant
outlier can take a center that would otherwise represent a dense group.

Use `KMeans::new(4).with_kmeans_plus_plus(42, 10).fit(&points)` to try
ten initializations with seed 42. The fit keeps the lowest inertia, the
sum of squared distances to the assigned centers. In the
[example with 2,000 points and eight outliers](examples/cluster_starts.rt),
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
equivalent NumPy initializer for that row. The [seeding protocol](benchmarks/seeding.md)
explains the 404-point dataset and the recovery check.

## Documentation

Start with the [guide](docs/README.md), [train and reload a forest](examples/forest.rt)
or [forecast daily orders](examples/forecast.rt). The API reference covers
[preprocessing](API.md#features), [mixed columns](API.md#mixed-columns),
[linear models](API.md#linear-models), [random forests](API.md#random-forests),
[decision trees](API.md#decision-trees), [nearest neighbors](API.md#nearest-neighbors),
[clustering](API.md#clustering), [model selection](API.md#selection),
[time windows](API.md#time-windows), [metrics](API.md#metrics) and [persistence](API.md#persistence).

See how [forest training](benchmarks/forests.md) compares with scikit-learn
and how [K-means initialization](benchmarks/seeding.md) affects cluster
recovery. The [benchmark index](benchmarks/README.md) includes prediction
times, snapshot sizes and raw samples. [Proof coverage](CONTRIBUTING.md#proof-coverage)
lists the checked fold calculations. The [changelog](CHANGELOG.md)
summarizes the features and limits of 0.1.0.

## Contributing

See the [contribution guide](CONTRIBUTING.md) for local checks and pull requests.

## License

Copyright 2026 [alexvresearch](https://github.com/alexvresearch). Licensed under the [Apache License 2.0](LICENSE).
