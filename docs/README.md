# Machine learning guide

[Installation](install.md) · [API reference](../API.md) · [Examples](../examples) · [Model selection](#compare-models)

## Choose a starting point

| Goal | Estimator or function | Runnable program |
| --- | --- | --- |
| Classify new rows from similar examples | `KNeighborsClassifier` | [Quick start](../examples/quickstart.rt) |
| Fit a line or regularize the coefficients | `Ridge` | [Select a penalty and reload the model](../examples/regression.rt) |
| Predict the probability of a binary label | `LogisticRegression` | [Read and classify CSV rows](../integrations/train.rt) |
| Learn a series of threshold decisions | `DecisionTreeClassifier`, `DecisionTreeRegressor` | [Tree examples in the test suite](../tests/tree.rt) |
| Cluster unlabelled observations | `KMeans` | [Cluster and score six points](../examples/clusters.rt) |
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

For a string column, fit `OneHotEncoder` on the training labels. Reuse it
on other rows and append the resulting columns with `Matrix::hstack`.
Categories are sorted. Pick `transform` to reject an unknown label or
`transform_or_zero` to leave the entire block at zero. Encoding is manual.
Fit a new encoder **inside each fold** if the categories come from the data.

## Compare models

1. Reserve a final test set with `selection::train_test_split`. Use the
   returned indices to select the same rows from the features and targets.
2. Build one `FoldPlan` for the remaining rows. Reuse it across candidates.
   `k_fold` keeps contiguous validation blocks. `shuffled` permutes the
   indices from a seed. `stratified` spreads each class across the folds.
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
contains both labels for binary logistic regression. For chronological data
or repeated measurements on one subject, make a split appropriate for the
data before fitting. The built-in folds do not enforce time or group isolation.

## Save a model

Use `persistence::save_ridge` or `save_logistic` on a fitted pipeline.
The returned bytes include the intercept, slopes, optional imputation and
scaling statistics, and logistic label IDs. Keep feature names, units and
any external categorical vocabulary with the model. The format omits
training rows, optimizer state and convergence history.

See [the regression example](../examples/regression.rt) for an in-memory
round trip and [the CSV workflow](../integrations/train.rt) for file I/O.

## Use all three libraries

```sh
./run workflow
```

The [training program](../integrations/train.rt) reads the
[example CSV](../integrations/parts.csv) through
[Rattle DataFrame](https://github.com/alexvresearch/rattle-dataframe).
[Rattle Parallel](https://github.com/alexvresearch/rattle-parallel) runs
the logistic parameter search and tree evaluation on one pool. Both use
the same stratified folds. It saves the winning **logistic** configuration
with its fitted scaler, reloads it and checks two fresh predictions.

The [runner](../integrations/run.sh) uses pinned commits from sibling
repositories when available and otherwise fetches those revisions with Git.
The model file lives in the disposable example container. The example
illustrates the workflow on 12 synthetic rows. Its scores do not measure
accuracy on real parts.
