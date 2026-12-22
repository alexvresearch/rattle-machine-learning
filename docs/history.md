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

## Forests and named features

- [Mixed pipelines](https://github.com/alexvresearch/rattle-machine-learning/commit/a02b3860c5dc1b8f3eab2a5a5a70388a23dc8b8a) fit numeric steps and category dictionaries inside each fold.
  [Saved schemas](https://github.com/alexvresearch/rattle-machine-learning/commit/3649b3f24492705a9c975744a2613694862f55a0) preserve column names, order and the policy for unknown categories.
- [Random forests](https://github.com/alexvresearch/rattle-machine-learning/commit/6d2533a0081ec75b2fc71836b15ea1fe0e490b7e) added seeded bootstrap classification and regression.
  [Parallel training](https://github.com/alexvresearch/rattle-machine-learning/commit/03abc4e416b5af7775fda33f51ee79fd28d21344) checks that worker counts leave predictions and snapshots unchanged.
  [Probability tie handling](https://github.com/alexvresearch/rattle-machine-learning/commit/d0f37e8966c6c27fb6fb299578f18e24aafc3d15) makes label selection agree with the returned probability matrix.

## Validation and prediction

- [Balanced fold contracts](https://github.com/alexvresearch/rattle-machine-learning/commit/86b2bdcbe270dd959df8f8eb8dfed98f43d5dde4) specify block boundaries and inverse positions.
  [Row assignments](https://github.com/alexvresearch/rattle-machine-learning/commit/45193cbff389d59626fb1ec37094bfa502826180) expose validation fold IDs in input order.
- [Grouped folds and time windows](https://github.com/alexvresearch/rattle-machine-learning/commit/68d5b08dedae6f4b370e0c0a426ce62b4d0abe74) keep related observations together and support forward-only search.
  [Mixed backtests](https://github.com/alexvresearch/rattle-machine-learning/commit/c0b786902c14373f507323e151a9691d6ea748aa) learn preprocessing from the eligible history.
  [Scaled score averaging](https://github.com/alexvresearch/rattle-machine-learning/commit/30aea527e4fc42c4a185871cd4c7d6e6ba332600) keeps perfect accuracy exact and avoids overflowing the sum of large errors.
- [Typed snapshots](https://github.com/alexvresearch/rattle-machine-learning/commit/4dfb1d8cf39082e133839d0d6135c14b7ff1ed00) kept the linear readers and added a common interface for fitted pipelines.
  [K-means and neighbor models](https://github.com/alexvresearch/rattle-machine-learning/commit/7980a8b7718bc2e135b59c0044b31dc4a63d73fd), [trees](https://github.com/alexvresearch/rattle-machine-learning/commit/fdcaf1eb606bb5d495725704228c220c1927403c) and [forests](https://github.com/alexvresearch/rattle-machine-learning/commit/516521ba54856bfa7488b16c32fbd55cf7b3803c) can be restored from bytes.
- [The forecast and alarm examples](https://github.com/alexvresearch/rattle-machine-learning/commit/49e6b17fb5efab7c3d17aee518352d310b9bb6ec) show how to apply the new interfaces.
  [Workflow benchmarks](https://github.com/alexvresearch/rattle-machine-learning/commit/e0267d9f7d46a38eb972d67ca350747d4163b424) time fitting and prediction separately and measure snapshot size and latency.
  [Skewed inputs](https://github.com/alexvresearch/rattle-machine-learning/commit/5467c30f13281e5bed3e9fdb0eb0b9167b4ff7e2) introduce repeated values and uneven category frequencies.

## Initialization and training time

- [Greedy k-means++](https://github.com/alexvresearch/rattle-machine-learning/commit/bf5d61567c9a07fa87d10c06290960f0682aa958)
  added seeded restarts while preserving farthest-first initialization by default.
  [The seeding comparison](https://github.com/alexvresearch/rattle-machine-learning/commit/6dfc8759074e9d61f83f14a07f5df117dd61736d)
  measures recovery of four groups in the presence of outliers.
- Batch forests now [validate inputs once](https://github.com/alexvresearch/rattle-machine-learning/commit/a064b209d7122be79c4aac5a50fd73fee891e5ee)
  and [share feature ranks](https://github.com/alexvresearch/rattle-machine-learning/commit/86071a0b2c1f3126676dfd6310ed71e0fd8b0b33)
  across trees. [Two stable passes](https://github.com/alexvresearch/rattle-machine-learning/commit/1e8585626278c457728ecf1eeb985623572b61ff)
  cover features with many distinct values.
- [Binary split scoring](https://github.com/alexvresearch/rattle-machine-learning/commit/8858270841dad935424dbdcf7ec5a889059b8b10)
  uses exact integer counts for nodes of up to 67,108,864 observations.
  [The forest comparison](https://github.com/alexvresearch/rattle-machine-learning/commit/0d0328687e1f86ab676265f03cd8e66ce8746da6)
  checks fitted model bytes and times both Rattle revisions alongside scikit-learn.
- [Scaled candidate costs](https://github.com/alexvresearch/rattle-machine-learning/commit/9c36779df0bd19bf2e7763a9e8567489d7bf8297)
  let greedy seeding distinguish two overflowing sums when a finite fit is possible.
- [The first release](https://github.com/alexvresearch/rattle-machine-learning/commit/68d7cea9d3db3a1a965784def624ff7406ca3744)
  switched the default to one greedy k-means++ start with seed 0. Use
  `with_farthest_first()` to reproduce the earlier initialization.
