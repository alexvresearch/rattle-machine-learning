# Changelog

[Installation](docs/install.md) · [User guide](docs/README.md) · [Roadmap](ROADMAP.md) · [Project history](docs/history.md)

## Unreleased

- Classify with a normal distribution per class, with [linear or quadratic discriminant analysis](API.md#discriminant-analysis).

- Score every column on its own and [keep the best ones](API.md#choose-columns), or drop the ones that never change.

- Fit lines that leave out columns which don't help, with [`ElasticNet`](API.md#lasso-and-elastic-net) and its lasso.

- See which columns a fitted model relies on, by [shuffling them one at a time](API.md#which-columns-matter).
  It works with every classifier, regressor, score and loss.

- The proofs now know that no `Matrix` ever holds an infinity.

- Fit curves and joint effects with a linear model. [`PolynomialFeatures`](API.md#curves-and-joint-effects)
  makes the products of columns that scikit-learn makes, in the same order.

- Find clusters of any shape and leave outliers out with [`Dbscan`](API.md#clusters-of-any-shape).
  What every label means is proved.

- Get scikit-learn's predictions next to a split. [`SingleInputs`](API.md#inputs-in-32-bits)
  rounds the features to 32 bits as its trees do, both when fitting and when predicting.

- Add a separate [Gaussian process research example](research/gp/README.md).
  One Cholesky factor serves both the mean and variance calculation for
  a single query. The `learning` exports are unchanged.

- [Conventions](API.md#conventions) for tables, labels, missing values and
  the order of errors are written down. A test makes every public call of
  0.6.0 and gets the same numbers.
- Learn from rows as they arrive, save the state and carry on later.
  [Count rows in batches](API.md#count-in-batches) for multinomial naive
  Bayes, fit a line or a logistic model [one row at a time](API.md#one-row-at-a-time),
  or [move K-means centers with each batch](API.md#move-the-centers-with-each-batch).
  A refused batch changes nothing.
- [Search neighbors with an index](API.md#search-with-an-index). `indexed()`
  on a fitted search, classifier or regressor gives the same results without
  reading every row. It's about 100 times faster at two columns and doesn't
  help from about twelve.
- [Boost trees on the log loss](API.md#boosting-for-two-classes) of two
  classes, and stop early. `EarlyStopping` watches some of the training rows,
  so held-out rows never decide when to stop. Boosted trees save, load and
  replay any stage.
- [Learn PCA inside a pipeline](API.md#directions-inside-a-pipeline) with
  `Projected`, separately in each fold. `Pca` saves and loads.
- [Record how a model was trained](API.md#record-how-a-model-was-trained) in
  a file of its own: row numbers, digests, seeds and settings. SHA-256 is
  included and proved. `keeps_rows()` tells whether a model file holds
  training rows. Files from 0.6.0 are now part of the tests.
- [Turn scores into probabilities](API.md#probability-calibration) with
  `SigmoidCalibration`. `best_cutoff` finds the cutoff with the highest
  accuracy, balanced accuracy or F1. `brier_score` and `reliability` check
  the probabilities.

- [Fit a linear support vector machine](API.md#linear-support-vector-machine)
  with `LinearSvm`, on dense or sparse rows, with sample and class weights.

- [Fit one logistic model for all classes](API.md#one-logistic-model-for-all-classes)
  with `MultinomialLogistic`. It takes dense or sparse rows, sample weights
  and class weights, and matches scikit-learn's coefficients.

- [Search on named tables without dense rows](API.md#sparse-pipelines).
  `SparsePipeline` fits ridge or logistic regression on sparse rows and
  works in every fold, window and search in `learning::mixed`. It's proved
  that those rows hold the same numbers as the dense table.

- [Compare two kinds of estimator](API.md#mix-kinds-and-nest-searches) in
  one search with `OneOf`, and score a whole search on rows it never saw
  with `Tuned`. `mixed::cross_validate_regressor` and its siblings score
  any candidate on a named table.

- [Score DataFrame batches by column name](docs/README.md#score-a-dataframe-by-column-name).
  `MixedSchema::arrange` finds the training columns in any table, and
  `Table::pick` leaves out the target. `Column::numbers`, `integers` and
  `texts` take columns with missing values.

- [Saved models load again](API.md#persistence), as the same model. This is
  proved for linear, clustering and neighbor models, and for numeric and
  mixed pipelines around them. Trees and forests load again when they pass
  the loader's checks, which `Snapshot` now states.

- `RandomForestClassifier::fit_tree_oob` returns each tree's label for the
  rows it wasn't trained on. See [out-of-bag votes](API.md#out-of-bag-votes).

- `StandardScaler::from_parts` and `MeanImputer::from_parts` refuse
  missing and infinite numbers.

- [Fit ridge and logistic regression on sparse rows](API.md#fit-sparse-rows)
  with `SparseRidge` and `LogisticRegression::fit_sparse`.
  `MixedSchema::sparse_rows` turns named columns into those rows. Neither
  the training nor the scoring step builds a dense matrix.

- Fit [Gaussian naive Bayes](API.md#gaussian-naive-bayes) to continuous
  measurements with a minimum variance for each class and feature.

- Fit [multinomial naive Bayes](API.md#multinomial-naive-bayes)
  on count data and inspect joint log scores in class order.

- [Score sparse mixed rows](API.md#sparse-linear-scoring) with ridge
  or binary logistic coefficients. Save the model and its unscaled
  schema together using the existing mixed snapshot format.

- [Export sparse mixed rows](API.md#sparse-mixed-rows) with
  `MixedSchema::fit_unscaled` and `sparse_row`. Keep numeric values
  and one-hot feature indices in dense feature order.

- Collect [out-of-bag regression predictions](API.md#out-of-bag-votes)
  with `RandomForestRegressor::fit_tree_oob`. Reuse each fitted tree to
  assemble the final forest.

- [Forecast orders in a new process](docs/README.md#forecast-orders-in-a-new-process)
  from a saved ridge model. The example aligns counts by ID and checks
  the same error report with one, two and four workers.

- [Query saved clusters and neighbors](API.md#query-saved-clusters-and-neighbors)
  for one batch. Assign centers, find nearest rows or predict regression
  targets using existing `RKM1`, `RNS1` and `RNR1` files.

- [Score a batch from saved linear models](API.md#score-a-batch-from-linear-model-bytes)
  with `RidgeModel::predict_from_bytes` or
  `LogisticModel::predict_proba_from_bytes`. Both read existing bare
  `RML1` snapshots.

- Reserve a [grouped outer holdout](API.md#time-windows) while planning
  validation windows with `TimePlan::grouped_evaluation`. It returns
  separate development and final test indices for search and scoring.

- Shift [chronological windows](API.md#time-windows) together with
  `TimePlan::grouped`. Choose a row limit for how far the last window
  may move back to keep timestamps and groups intact.

- Check that a [named training table](API.md#mixed-columns) excludes the
  target with `Table::check_target_absent`. Use `MixedSchema::check_input`
  to validate column names, order and types before encoding a scoring batch.

- Reserve a [chronological holdout](API.md#time-windows) with
  `TimePlan::grouped_holdout`. It finds the latest allowed row that keeps
  tied timestamps and repeated groups together.

- Standardize each row with one pass over its means and scales.
  See the [office and taxi forecasts](benches/workload-rows.md).

- Development builds now use [Linear Algebra at eb08d56](https://github.com/alexvresearch/rattle-linear-algebra/commit/eb08d564bb985d5bd4e84614e75591936527bed7).
  Ridge, logistic regression, one-vs-rest fitting and principal component
  analysis now have termination proofs. Projected fitting also requires
  the wrapped estimator to terminate. The
  [office and taxi forecasts](benches/workload-tuning.md) measured the
  earlier [QR revision](https://github.com/alexvresearch/rattle-linear-algebra/commit/1e594681bcc3403b2f99b8396d303d40179c842b).

- Store one flag per matrix so repeated validation takes constant time.
  Selection keeps the flag for finite inputs and checks the selected cells
  when the source has missing values. See the
  [office and taxi results](benches/workload-finiteness.md).
- Standardization now advances a column index instead of computing a
  remainder at each cell.

- Keep groups intact in [chronological windows](API.md#time-windows)
  with `TimePlan::with_groups`. Reject a schedule that splits a group
  at a training, gap or test boundary.

- Get [sparse one-hot rows](API.md#sparse-one-hot-rows) from a fitted
  `OneHotEncoder`. Use `indices` to reject unseen labels or
  `indices_or_zero` to preserve each one as an empty row. Check the size with
  `dense_cells` and use `expand` to turn cached indices into a dense matrix
  without repeating the lookups. Dense one-hot operations return
  `Error::Shape` if the byte length would exceed `isize::MAX`.

- [Search named tables](docs/README.md#search-a-named-table) for a classifier
  or regressor. Relearn the schema in each fold or
  [time window](docs/README.md#forecast-with-a-reporting-delay) and refit the
  first winner on all supplied rows.

- Choose [mean absolute error or a custom loss](docs/README.md#choose-a-regression-loss)
  for regression validation and search on matrices and named tables. Existing
  calls still minimize mean squared error.

- Choose [balanced accuracy, macro F1 or a custom score](docs/README.md#choose-a-classifier-score)
  for classifier validation and search across folds or time windows.
  Existing calls still use accuracy.

- Fit squared-error gradient boosting on dense data and inspect each tree’s
  contribution. See the [two-round example](docs/README.md#fit-the-error-left-by-a-tree).

## 0.6.0

- Call `LogisticRegression::new(alpha).one_vs_rest()` to fit one binary
  model per label. Existing binary calls keep their behavior. See
  the [worked example](docs/README.md#fit-one-logistic-model-per-class) and
  the [coverage notes](CONTRIBUTING.md#proof-coverage).
- Give the two classes fixed weights or balance them by training count.
  Use `metrics::balanced_accuracy` to give the recall of each actual
  class equal weight. See [the fault detection example](docs/README.md#when-one-class-is-rare).
- Use linear algebra 0.2.1. Projects that import the library need
  [that version](docs/install.md#add-the-library-to-a-rattle-project) too.

## 0.5.1

- `Pca::fit` is about 4 times faster with 200 columns and 3 times with 50. The
  last digits can differ from 0.5.0, and so can the sign of a component.
- Use linear algebra 0.2.0. Projects that import the library need
  [that version](docs/install.md#add-the-library-to-a-rattle-project) too.

## 0.5.0

- Add `Pca`, principal component analysis with variances, ratios, `transform`
  and `inverse_transform`. Every public function has a proved contract.
- Projects that import the library also need the linear algebra library. The
  [install page](docs/install.md#add-the-library-to-a-rattle-project) has both.
  `./run` fetches it by itself.
- Build ridge and logistic regression on the
  [linear algebra library](https://github.com/alexvresearch/rattle-linear-algebra).
  Results are the same bit for bit.
- Add `Error::NoConvergence`. A `match` that lists every error needs it.

## 0.4.0

- Prove when each public function fails and which error it gives, from a
  matrix with the wrong shape to a damaged model file. Before, contracts only
  described successful calls.
- Prove which rows k-means starts from, how grouped folds fill up, what each
  default setting is, and what a loaded classifier holds.
- `Classifier`, `Regressor`, their models and `Snapshot` have new optional
  clauses for errors. Existing implementations don't have to change.
- `./run` can use a [compiler that you built](docs/install.md#use-a-compiler-that-you-built)
  from Anthropic's source. Set `RATTLE_SOURCE` to the checkout.
- Keep the public paths, results and saved model bytes of 0.3.0.

## 0.3.0

- Prove what every public function returns, from the splits and metrics to
  fitted models, cross-validation and saved files. The
  [proof coverage](CONTRIBUTING.md#proof-coverage) says what each contract
  covers and what still has runtime tests only.
- Keep the public paths, results and saved model bytes of 0.2.0.

## 0.2.0

- Rewrite the library, tests, examples and benchmarks in plain Rattle. No
  file uses the Rust dialect.
- Prove the public `learning` target. Calls that meet a function's
  requirements stay in bounds, don't overflow an integer and don't panic.
  Contracts describe the splits, transforms, linear predictions and most
  metrics. The
  [proof coverage](CONTRIBUTING.md#proof-coverage) lists what still has
  runtime tests only.
- Split the source into one folder per crate. Keep depending on
  `@rattle_machine_learning//:learning` and importing `learning`. The public
  paths, results and saved model bytes are the same as in 0.1.1.
- Declare `x86_64-linux`, Rattle's only official target. The proofs rely on
  64-bit integers. The community macOS port was untested before and is now
  unsupported.
- Ask for `Drop` on your own model types. Your own `predict` must return one
  value per row, which a proved build checks.
- The three-library example now uses Parallel 0.2.0.

## 0.1.1

- Move the benchmark programs from `benchmarks/` to `benches/`, and the
  three-library example from `integrations/` to `examples/integrations/`.
  The library is unchanged.

## 0.1.0

First versioned release of Rattle Machine Learning. Depend on
`@rattle_machine_learning//:learning` and import `learning`.

### Training and evaluation

- Fit imputers, scalers and one-hot encoders on training rows. Build numeric
  or mixed pipelines with explicit handling for unknown categories.
- Fit ridge regression, binary logistic regression, nearest neighbors,
  decision trees, seeded random forests and k-means. Clustering defaults to
  one greedy k-means++ start with seed 0. Refit results and cluster numbers
  can differ from earlier development builds. Use `with_farthest_first()`
  for the old initialization, or provide explicit centers or repeated starts.
- Use ordered, shuffled, stratified or grouped folds. Backtest with expanding
  or rolling time windows and an optional gap. Score and refit candidates
  with cross-validation.
- Evaluate predictions with classification, ranking, regression and
  clustering metrics. Save and reload fitted models and pipelines.
- Run the [three-library example](docs/README.md#use-all-three-libraries)
  to read CSV with DataFrame and use Parallel for model selection and
  per-tree forest training.

### Verification and limits

Run `./run check` for tests, examples and [AnTT proofs](CONTRIBUTING.md#proof-coverage).
The `holdout` module checks 23 postconditions for training indices, fold
bounds and fold lookup. The public `learning` target sets `proved = False`.
Fitted preprocessing, numerical results and reloads have runtime tests.

- Matrices are dense. Automated search uses numeric inputs and candidates
  of the same type. Group and time constraints use separate split plans.
- Core fits run sequentially. Parallel evaluation uses the optional workflow.
- Inference snapshots omit training recipes. Neighbor snapshots include
  training rows and targets. Mixed pipelines store category strings.
