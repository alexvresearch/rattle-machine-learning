# Project history

This page tracks changes on [main](https://github.com/alexvresearch/rattle-machine-learning/commits/main/).
Each link points to the commit that introduced or changed a capability.

## Data preparation and evaluation

- [Feature matrices and standard scaling](https://github.com/alexvresearch/rattle-machine-learning/commit/98a48ba5f9fb4fc25021f4109010fdd181d047dd) established the training input.
  [Mean imputation and one-hot encoding](https://github.com/alexvresearch/rattle-machine-learning/commit/8cbea58e02e142fd2287194cba4d67b136f616ec) added support for incomplete and categorical data.
- [The holdout proof](https://github.com/alexvresearch/rattle-machine-learning/commit/f0fe6f923f11d48980f75a545670c5f7b5fed308) established the training index mapping.
  [Fold plans](https://github.com/alexvresearch/rattle-machine-learning/commit/bee0da71d0a767e0914e5a49e024743fc9e72edf) applied that mapping to ordered, shuffled and stratified rows.
- [Classification, ranking and regression scores](https://github.com/alexvresearch/rattle-machine-learning/commit/ebd7b996c004b7dbb7791e41bb4b75ab48f29bd8) introduced metrics for labelled data.

## Model fitting

- [Decision trees](https://github.com/alexvresearch/rattle-machine-learning/commit/9e9c90eb46b321a34504afd03bc3d0792cf479fe) added classification, regression and feature importances.
- [K-means](https://github.com/alexvresearch/rattle-machine-learning/commit/64a5a66abb56b1e8a5d77e166ff529f885c323d4) added clustering and silhouette scores.
- [Nearest neighbors](https://github.com/alexvresearch/rattle-machine-learning/commit/87d63adc927bd57285ac18fd67caacb2f69ecd89) added exact queries and weighted predictions.
  [A distance calculation update](https://github.com/alexvresearch/rattle-machine-learning/commit/7276e0aa8c02d13e798baa9963ab564ceb52999d) retained scaled arithmetic for extreme inputs.
- [Linear models](https://github.com/alexvresearch/rattle-machine-learning/commit/bf6702fada7cbd9bd3a275b1e27647da1ec8455c) added ridge and logistic regression.

## Workflows

- [Fitted pipelines](https://github.com/alexvresearch/rattle-machine-learning/commit/e88b5db60936eb1ad89068bb0020d2bf507dda5a) and [candidate selection](https://github.com/alexvresearch/rattle-machine-learning/commit/eeb5b989267b34e527f58aed263d40218382ce20) combined preprocessing with cross-validation.
- [Model snapshots](https://github.com/alexvresearch/rattle-machine-learning/commit/806cf56b0f6563a25d0fb4cf51e5cc0e2b9f0c6b) added byte-level persistence for fitted linear pipelines.
- [The CSV workflow](https://github.com/alexvresearch/rattle-machine-learning/commit/b9acd8a19942e4f5cb2cab7f0edefa697b53d981) combined DataFrame, Parallel and Machine Learning.
- [Runnable examples](https://github.com/alexvresearch/rattle-machine-learning/commit/55575404a5e7a13e959419c6e6e85c0022322688) and [the benchmark results](https://github.com/alexvresearch/rattle-machine-learning/commit/d076d9765d4e8f467578aa5be03b9f7d2fc9864b) demonstrate the public interfaces.
