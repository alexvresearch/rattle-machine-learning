# Machine learning guide

[Installation](install.md) · [API reference](../API.md) · [Examples](../examples) · [Model selection](#compare-models)

## Choose a starting point

| Goal | Estimator or function | Runnable program |
| --- | --- | --- |
| Classify new rows from similar examples | `KNeighborsClassifier` | [Quick start](../examples/quickstart.rt) |
| Fit a line or regularize the coefficients | `Ridge` | [Select a penalty and reload the model](../examples/regression.rt) |
| Predict the probability of a binary label | `LogisticRegression` | [Read and classify CSV rows](../examples/integrations/train.rt) |
| Learn a series of threshold decisions | `DecisionTreeClassifier`, `DecisionTreeRegressor` | [Tree examples in the test suite](../tests/tree.rt) |
| Train a forest on named numeric and categorical columns | `MixedPipeline`, `RandomForestClassifier` | [Group machines and save a model](../examples/forest.rt) |
| Predict a future observation | `TimePlan`, `backtest_regressor` | [Forecast daily orders](../examples/forecast.rt) |
| Cluster unlabelled observations | `KMeans` | [Cluster and score six points](../examples/clusters.rt) |
| Replace many related columns with a few | `Pca` | [Keep two of four columns](../examples/reduce.rt) |
| Distinguish two models with the same accuracy | `confusion_matrix`, `classification_report`, `roc_auc_score` | [Scoring examples](../tests/metrics.rt) |

Run a program from the repository root, for example `./run examples/regression.rt`.
Use `./run workflow` for the CSV example.

## Prepare features

Construct a `Matrix` from a flat vector of doubles in row order. Keep the
targets separate. Pass class IDs as `usize` and regression targets as
`f64`. The model checks feature counts. You must preserve column meaning,
order and units when you predict.

Use `NaN` for missing numeric measurements. Build a
`Pipeline::new(estimator).impute().standardize()` when a column needs
mean imputation and scaling. Each fit learns means from observed training
values, fills missing entries, then calculates the population mean and
standard deviation of the filled column. A constant feature uses scale 1.
A completely missing training feature returns `Error::MissingColumn`.

## Fit numeric and categorical columns together

Run `./run examples/forest.rt`. The [alarm example](../examples/forest.rt)
has two measurements per machine, a missing temperature and a site name.

1. Construct a `mixed::Table` with a named `Column::Numeric` for temperature
   and a `Column::categorical` for site. Supply the same names, order and
   types at prediction time.
2. Wrap `RandomForestClassifier` in `MixedPipeline`. Call `impute()` for
   missing numbers. Add `standardize()` for models that need scaled inputs.
   Each string column expands into one indicator per training category.
3. Decide how to handle a new site. By default prediction returns
   `Error::UnknownCategory`. The example calls `ignore_unknown()`, so the
   new site `south` gets zeros in the site columns and retains its temperature.
4. Build a grouped plan from the machine IDs. Call the recipe's
   `cross_validate_classifier` method with the raw table and that plan.
   This fits a new imputer and vocabulary inside every fold.
5. Call `fit_classifier` on the training data. Inspect `schema().names()`
   and `schema().vocabularies()` to map an encoded feature back to a column.
   Use `predict_classifier` on the saved and restored model. The example
   prints `alarm predictions [0, 1]`.

For regression, use `fit_regressor` and `predict_regressor`. For direct
control over a single string column, fit a `OneHotEncoder` on the training
strings, then append its output with `Matrix::hstack`.

## Choose K-means starting centers

`KMeans::new(4).fit(&x)` runs greedy k-means++ once with seed 0.
Repeated fits on the same rows give the same result. To compare several
starting configurations, try
`KMeans::new(4).with_kmeans_plus_plus(42, 10).fit(&x)`. The first argument
is a seed and the second is the number of starts. The fit keeps the
lowest inertia. Inspect `inertia()`, `iterations()` and `converged()`
on the returned model. Compare partitions by membership because cluster
numbers can change with the seed.

Use `with_farthest_first()` to reproduce the earlier rule that starts at
row zero and repeatedly selects the point farthest from its nearest
center. Use `fit_from(&x, &initial)` to run once from your own centers. The
[seeding comparison](../benches/seeding.md) measures the cost of
additional starts and their effect on four grids with outliers.

## Compare models

1. Reserve a final test set. Use `selection::train_test_split` for
   independent rows. Hold back entire groups for repeated observations,
   or the most recent period for a forecast.
2. Build one `FoldPlan` for the remaining rows. Reuse it across candidates.
   `k_fold` keeps contiguous validation blocks. `shuffled` permutes the
   indices from a seed. `stratified` spreads each class across the folds.
   For repeated observations, `grouped` holds out every row from a group
   together. Use `assignments()` to inspect each row's validation fold.
3. Pass the unfitted pipeline to `cross_validate_classifier` or
   `cross_validate_regressor`. Each fit sees only the current training rows.
   `predictions[i]` is the result for original row `i`, even after shuffling.
4. Use `search_classifier` to maximize mean accuracy or `search_regressor`
   to minimize mean squared error over a list of configurations of the
   same type. Both return a new model fitted to every supplied row.
5. Predict on the untouched test set once. Report that score separately from
   the score that selected the configuration.

Fold scores have equal weight. On uneven folds the mean can differ from a
score computed over the full predicted vector. Check that each training set
contains both labels for binary logistic regression. The search functions
take numeric matrices. For mixed inputs compare the scores from each
recipe's validation method on the same raw table and plan.

## Forecast with a reporting delay

Run `./run examples/forecast.rt`. The [daily orders example](../examples/forecast.rt)
uses seven days of observations. Both sites on day 6 must be scored together.
The labels arrive one day late, and each fit uses three days of history.

`TimePlan::new(&days, 2, 1, 1, Some(3))` builds two one-day forecasts.
The plan counts distinct timestamps, so the number of rows can vary.

| Forecast | Train | Skip | Predict |
| --- | --- | --- | --- |
| First | Days 2–4 | Day 5 | Both rows on day 6 |
| Second | Days 3–5 | Day 6 | Day 7 |

Sort rows chronologically before constructing the plan. Use `None` in
place of `Some(3)` to include all eligible history. Choose a gap large
enough for the target to be available. Each feature must also be available
at prediction time.

Call `backtest_regressor` or `backtest_classifier`. Pair each prediction
with its original row via `indices`. Here the indices are `[5, 6, 7]`.
The score gives the two days equal weight. For a numeric pipeline, use
`search_time_regressor` or `search_time_classifier` to compare candidates
on the same windows. Both refit the winner on all supplied rows. Keep
the final evaluation period separate.

## Save a model

Import `learning::persistence::Snapshot`. Write `model.to_bytes()` to a
file and load its bytes with the fitted type's `from_bytes`. The
[forest example](../examples/forest.rt) uses
`FittedMixed::<ClassificationForest>::from_bytes(&bytes)` so prediction
can start with raw columns. A numeric matrix has no names or units.
Store that information with your file.

**Neighbor snapshots include the training rows.** Supervised neighbor
models also retain their targets. Mixed models store category strings.
Apply the same access controls to these files as to the underlying data.

See the [format table](../API.md#persistence) for supported types. Use
`load_ridge` and `load_logistic` for files written by `save_ridge` and
`save_logistic`. The [regression example](../examples/regression.rt)
shows that interface.

## Use all three libraries

```sh
./run workflow
```

The [training program](../examples/integrations/train.rt) reads the
[example CSV](../examples/integrations/parts.csv) through
[Rattle DataFrame](https://github.com/alexvresearch/rattle-dataframe).
[Rattle Parallel](https://github.com/alexvresearch/rattle-parallel) runs
the logistic parameter search and tree evaluation on one pool. Both use
the same stratified folds. It saves the winning **logistic** configuration
with its fitted scaler, reloads it and checks two fresh predictions.

The program also fits two seeded forests. `Pool::map_range` assigns tree
indices to workers and `assemble` places the results back in index order.
The example checks probabilities, regression predictions and saved bytes
against sequential fits with one, two and four workers.

The [runner](../examples/integrations/run.sh) pins
[DataFrame v0.1.1](https://github.com/alexvresearch/rattle-dataframe/tree/v0.1.1)
and [Parallel v0.2.0](https://github.com/alexvresearch/rattle-parallel/tree/v0.2.0).
It uses those exact commits from sibling repositories when available
and otherwise fetches them with Git.
The model file lives in the disposable example container. The example
illustrates the workflow on 12 synthetic rows. Its scores do not measure
accuracy on real parts.
