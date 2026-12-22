<p align="center">
  <img src="assets/learning.svg" width="96" alt="">
</p>
<h1 align="center">Machine learning for Rattle</h1>
<p align="center">
  <strong><a href="docs/README.md">Documentation</a></strong> ·
  <a href="API.md">API reference</a> ·
  <a href="examples/">Examples</a> ·
  <a href="benchmarks/README.md">Benchmarks</a> ·
  <a href="ROADMAP.md">Roadmap</a> ·
  <a href="docs/history.md">Project history</a>
</p>

**rattle-machine-learning** brings familiar [scikit-learn](https://scikit-learn.org/)
workflows to [Rattle](https://github.com/anthropics/rattle). Train classifiers,
regressors and random forests on numeric and categorical data. Cluster
observations, compare models on held-out rows and save fitted pipelines.
Training and prediction run in Rattle.

Use the `learning` crate on its own or [read a CSV and compare models in parallel](integrations/train.rt)
with [Rattle DataFrame](https://github.com/alexvresearch/rattle-dataframe)
and [Rattle Parallel](https://github.com/alexvresearch/rattle-parallel).

## Installation

[Add the library to a Rattle project](docs/install.md#add-the-library-to-a-rattle-project)
or try it with Docker on Linux x86-64 with AVX2.

```sh
git clone https://github.com/alexvresearch/rattle-machine-learning.git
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
lists the checked fold calculations.

## Contributing

See the [contribution guide](CONTRIBUTING.md) for local checks and pull requests.

## License

Copyright 2026 [alexvresearch](https://github.com/alexvresearch). Licensed under the [Apache License 2.0](LICENSE).
