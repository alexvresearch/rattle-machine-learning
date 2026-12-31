# Roadmap

The library covers classical machine learning. The
[scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
is a reference for coverage. The Rattle interface uses typed configurations
and separately fitted models.

## Available

| Workflow | What works today | Current limit |
| --- | --- | --- |
| [Features](API.md#mixed-columns) | Numeric imputation and scaling, named columns and one-hot vocabularies learned inside each split. On `main`, [check training and scoring columns](docs/README.md#check-the-columns-before-scoring) before fitting or prediction. Make [products of columns](API.md#curves-and-joint-effects) for curves and joint effects, and [choose columns](API.md#choose-columns) by a score, also on `main`. Export [sparse mixed rows](API.md#sparse-mixed-rows) or [single-column indices](API.md#sparse-one-hot-rows). [Score unscaled rows](API.md#sparse-linear-scoring) with ridge or binary logistic coefficients. | `MixedPipeline` expands each string column into a dense matrix. On `main`, [`SparsePipeline`](API.md#sparse-pipelines) avoids that for ridge and binary logistic fits, without scaling or filling. |
| [Classification and regression](API.md#estimators) | Ridge, [lasso and elastic net](API.md#lasso-and-elastic-net) on `main`, binary and [one-vs-rest logistic regression](docs/README.md#fit-one-logistic-model-per-class), [one logistic model for all classes](API.md#one-logistic-model-for-all-classes) and [linear support vector machines](API.md#linear-support-vector-machine) on `main`, [boosting for two classes with early stopping](API.md#boosting-for-two-classes) on `main`, [multinomial](API.md#multinomial-naive-bayes) and [Gaussian naive Bayes](API.md#gaussian-naive-bayes) on `main`, [linear and quadratic discriminant analysis](API.md#discriminant-analysis) on `main`, ridge and binary logistic fits on [sparse rows](API.md#fit-sparse-rows) on `main`, exact neighbors with [an index](API.md#search-with-an-index) on `main`, decision trees, seeded random forests with [out-of-bag votes](API.md#out-of-bag-votes) on `main` and [squared-error boosting](API.md#gradient-boosting) | Logistic regression supports [class weights and balanced accuracy](docs/README.md#when-one-class-is-rare). Snapshots of the multinomial, one-vs-rest, support vector and discriminant models are unavailable. |
| [Probabilities](API.md#probability-calibration) | On `main`, a sigmoid curve fitted on held-out scores, the best cutoff for a goal, Brier score, log loss and reliability bins | Two classes only. |
| [Fewer columns](API.md#fewer-columns) | Principal component analysis with variances, ratios and the way back. On `main`, [learn it inside each fold](API.md#directions-inside-a-pipeline) and save it with the model. | Dense data only. |
| [Clustering](API.md#clustering) | K-means with farthest-first, explicit or repeated greedy k-means++ starts, inertia and silhouette scoring. On `main`, [clusters of any shape](API.md#clusters-of-any-shape) with DBSCAN | Dense Euclidean data only. |
| [Validation](API.md#selection) | Ordered, shuffled, stratified and grouped folds, forward-only evaluation with expanding or rolling windows | On `main`, [plan a grouped outer holdout and inner windows together](API.md#time-windows). A split group still rejects a fixed schedule. |
| [Model selection](API.md#time-windows) | Accuracy and mean squared error by default. On `main`, choose [classifier scores including macro F1](API.md#classifier-scores) or [regression losses](API.md#regression-losses) and search [named tables](docs/README.md#search-a-named-table) across folds or time windows. Refit the winner on all rows. [Mix kinds and nest searches](API.md#mix-kinds-and-nest-searches) on `main`. [See which columns matter](API.md#which-columns-matter), also on `main`. | `Tuned` deals inner folds, not inner time windows. |
| [Persistence](API.md#persistence) | Linear, tree, forest, neighbor and clustering models, fitted numeric and mixed pipelines. On `main`, score a batch from [bare linear](API.md#score-a-batch-from-linear-model-bytes) or [cluster and neighbor](API.md#query-saved-clusters-and-neighbors) snapshots. | Neighbor files include training data. A [manifest](API.md#record-how-a-model-was-trained) on `main` keeps the training record, unsigned. |
| [Integration](docs/README.md#use-all-three-libraries) | Optional CSV input, parallel evaluation, per-tree parallel training and [forecasting in a fresh process](docs/README.md#forecast-orders-in-a-new-process) | Core fits run sequentially. Use the optional Parallel workflow for multiple workers. |

## Research on main

[Gaussian process regression](research/gp/README.md) predicts a mean and
latent variance at one point from supplied covariances for up to 256
observations. Fitting kernel parameters, storing a model and making
batched predictions remain open. This target is separate from `learning`.

## Next

1. Scale numbers in a sparse pipeline without filling in the zeros.
2. Measure forest fitting and batch prediction on native x86-64 hardware
   and real datasets. Compare parallel fits under matched CPU budgets.
   The [serial comparison](benches/forests.md) uses synthetic data and
   translated Linux x86-64.

## Later

- Column choices learned inside each fold, and choices that drop the weakest column step by step.
- Robust and sparse covariance estimates.
- Isotonic calibration, and curves for more than two classes.
- Learning in batches for [more models](API.md#one-row-at-a-time), such as
  Gaussian naive Bayes.
- Prove that every fitted tree, forest and pipeline meets the
  [conditions for loading again](API.md#persistence).

See [project history](docs/history.md) for completed work.
