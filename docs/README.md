# Machine learning guide

[Installation](install.md) · [API reference](../API.md) · [Examples](../examples) · [Model selection](#compare-models)

## Choose a starting point

| Goal | Estimator or function | Runnable program |
| --- | --- | --- |
| Classify new rows from similar examples | `KNeighborsClassifier` | [Quick start](../examples/quickstart.rt) |
| Fit a line or regularize the coefficients | `Ridge` | [Select a penalty and reload the model](../examples/regression.rt) |
| Fit a curve with a linear model (main) | `PolynomialFeatures`, `Ridge` | [A parabola](../tests/polynomial.rt) |
| Predict the probability of a binary label | `LogisticRegression` | [Read and classify CSV rows](../examples/integrations/train.rt) |
| Separate classes that spread differently (main) | `Discriminant` | [A narrow class inside a wide one](../tests/discriminant.rt) |
| Learn a series of threshold decisions | `DecisionTreeClassifier`, `DecisionTreeRegressor` | [Tree examples in the test suite](../tests/tree.rt) |
| Fit a sequence of corrections (main) | `GradientBoostingRegressor` | [Estimate shipping charges](../examples/boosting.rt) |
| Train a forest on named numeric and categorical columns | `MixedPipeline`, `RandomForestClassifier` | [Group machines and save a model](../examples/forest.rt) |
| Compare forecasts on named columns (main) | `TimePlan`, `mixed::search_time_regressor` | [Forecast daily orders](../examples/forecast.rt) |
| Cluster unlabelled observations | `KMeans` | [Cluster and score six points](../examples/clusters.rt) |
| Find clusters of any shape, and outliers (main) | `Dbscan` | [Two rings and an outlier](../tests/density.rt) |
| Learn those columns inside each fold (main) | `Projected` | [Forecast from repeating sensors](../examples/projected.rt) |
| Replace many related columns with a few | `Pca` | [Keep two of four columns](../examples/reduce.rt) |
| Record how a model was trained (main) | `Manifest`, `sha256` | [Check a rerun](../examples/manifest.rt) |
| Keep the columns that tell the most (main) | `class_scores`, `regression_scores`, `ColumnChoice` | [Drop a constant column](../tests/column_choice.rt) |
| See which columns a model relies on (main) | `classifier_importance`, `regressor_importance` | [A column that is never used](../tests/importance.rt) |
| Turn scores into probabilities (main) | `SigmoidCalibration`, `best_cutoff` | [Predict failing machines](../examples/calibration.rt) |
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
strings, then append the result of `transform` with `Matrix::hstack`.

On `main`, use [sparse one-hot rows](../API.md#sparse-one-hot-rows) when
you only need the active column. The [site example](../examples/one_hot_indices.rt)
uses `indices_or_zero` to look up a weight per site. An unseen site gets
`None` and contributes zero. Use `indices` to reject unseen sites instead.
If a second model needs a dense table, check `sites.dense_cells(rows.len())`
before calling `sites.expand(&rows)` on the same encoder. The example needs
12 cells, or 96 bytes of site data. The helper checks the signed byte limit.
Available memory depends on the machine and other allocations.
Expansion reuses the indices without looking up the labels again.
The example appends the site columns to a temperature column. The unseen
site keeps its temperature of 22 and gets zeros in all three site columns.

### Check the columns before scoring

On `main`, run [the snapshot test](../tests/mixed_snapshot.rt) with
`./run tests/mixed_snapshot.rt`. Before fitting, it calls
`train.check_target_absent("class")` to catch a response column left in
the feature table. The comparison is case-sensitive.

The restored model expects a categorical `site` followed by numeric
`mass`. Call `loaded.schema().check_input(&batch)` before encoding.
A table with these two columns and zero rows is enough to check the
layout. Reversing the columns returns `Error::FeatureMismatch`, even
though the input width is still two. Existing prediction calls check
the same layout automatically.

An unseen site still has the right column type. The
[scoring test](../tests/scoring_schema.rt) shows it passing this check
and then failing prediction with `Error::UnknownCategory` under the
default policy.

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

## Fit one logistic model per class

Run `./run examples/multiclass.rt`. In the [example](../examples/multiclass.rt),
the training rows start with
class 91, but the fitted columns are ordered 4, 17, 91. Always read
`model.classes()` to interpret them.

```rust
let model = LogisticRegression::new(0.5).one_vs_rest().fit(&x, &y).unwrap();
let labels = model.predict(&query).unwrap();
let probabilities = model.predict_proba(&query).unwrap();
```

The model trains one binary classifier for each class and divides its
probability by the sum for that row. It scales the probabilities in log
space first, so even very negative scores can be compared. This is
one-vs-rest logistic regression. On `main`,
[`MultinomialLogistic`](../API.md#one-logistic-model-for-all-classes) fits
all classes together instead, and takes sample weights. Its
[example](../examples/multinomial.rt) counts one order five times. For class
predictions the model compares the scores directly, because distinct large
scores can both produce a probability that rounds to one.

During cross-validation, each fit sees only its training labels.
A missing class has no column and cannot win a prediction in that fold.
With a single training class, fitting returns `Error::InvalidLabel`.
For a binary problem, the original `LogisticRegression` interface still
fits once and returns only the larger label's probability per row.

To reload, save `model.classes()` and the bytes of each member of
`model.models()` in order. Load each with `LogisticModel::from_bytes`
and pass the class and model vectors to `OneVsRestModel::from_parts`.
A snapshot preserves the predictions and omits solver history.

### Compare the example with scikit-learn

In a Python 3.12 environment with [the pinned dependencies](../benches/requirements.txt)
installed, run the [reference check](../benches/multiclass.py).

```sh
./run examples/multiclass.rt | python3 benches/multiclass.py
```

It checks the class order, five held-out predictions and all 15
probabilities against scikit-learn's `OneVsRestClassifier`. Both fits
leave the intercept unpenalized and limit each solver to 100 iterations.
Each adds `0.5 / 2 * sum(weight²)` to the summed binary loss
(`alpha = 0.5`, `C = 2`). For its mean loss, the reference solver uses
a gradient tolerance of `1e-9 / 9` on nine rows. The check allows an
absolute probability difference of `1e-8`.

## Fit many categories without a dense table

Run `./run examples/sparse_fit.rt` on `main`. The [example](../examples/sparse_fit.rt)
learns delivery costs from a zone name and a weight. The schema turns each
order into its stored cells, and the fit reads only those.

```rust
let schema = MixedSchema::fit_unscaled(&train, true).unwrap();
let rows = schema.sparse_rows(&train).unwrap();
let fit = SparseRidge::new(0.01).fit(&rows, &costs).unwrap();
```

`schema.bind_ridge` then saves the weights together with the zone names. See
[the sparse calls](../API.md#fit-sparse-rows) and the [timings](../benches/sparse.md).
`SparsePipeline` does these steps in one call and
[works in searches](../API.md#sparse-pipelines).

## When one class is rare

Run `./run examples/imbalance.rt`. In this [example](../examples/imbalance.rt),
a sensor flag appears on three healthy parts and both faulty parts in
the training set. The other five healthy parts have no flag. The two
models see the same rows.

```rust
let balanced = LogisticRegression::new(1.)
    .with_balanced_class_weights()
    .fit(&train, &faults).unwrap();
```

On the five held-out parts, one is faulty. The ordinary model calls
every part healthy. Weighting catches the fault at the cost of two
false alarms.

| Fit | Faults found | False alarms | Accuracy | Balanced accuracy |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 0 of 1 | 0 | 80% | 50% |
| Weighted | 1 of 1 | 2 | 60% | 75% |

`metrics::balanced_accuracy` gives equal weight to the recall of each
observed class. For the weighted model that is the mean of 2/4 healthy
parts and 1/1 faulty part classified correctly. Choose a score that
reflects the cost of a miss and a false alarm in your application.

To use fixed costs, call `with_class_weights([1., 4.])` to put four
times the weight on the larger label. In a one-vs-rest fit that larger
label is always the membership indicator 1. See the [weighting rules](../API.md#linear-models).

With the [benchmark dependencies](../benches/requirements.txt) installed,
compare both weighting modes against scikit-learn.

```sh
./run benches/class_weights.rt | python3 benches/class_weights.py
```

## Fit the error left by a tree

Run `./run examples/boosting.rt` on `main`. The [shipping example](../examples/boosting.rt)
has eight parcels in two price bands. Four cost 2 each and four cost 10 each.
The initial prediction is the mean charge, 6. A tree with one split learns
the remaining error in each band. A learning rate of 0.5 applies half of
each correction.

| Step | 2.5 kg | 6.5 kg |
| --- | ---: | ---: |
| Start at the mean | 6 | 6 |
| Add half of −4 or +4 | 4 | 8 |
| Add half of −2 or +2 | 3 | 9 |

The second tree learns from the errors left by the first. To inspect a
single correction, call `predict` on one of `model.trees()`. To get the
combined price, call `model.predict(&parcels)`. The [API](../API.md#gradient-boosting)
describes how fitting and prediction handle overflow.

For two classes, use `GradientBoostingClassifier`. Too many trees start to
learn the noise, so wrap it in `EarlyStopping`, which watches part of the
training rows and keeps the trees that suit them best. Run
[early_stopping.rt](../examples/early_stopping.rt) to see how many rounds it
takes. The [API](../API.md#boosting-for-two-classes) explains which rows are
watched.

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
contains both labels for binary logistic regression.

### Search a named table

On `main`, run [the sales example](../examples/mixed_search.rt) with
`./run examples/mixed_search.rt`. Pass the original table and the candidate
pipelines to `mixed::search_classifier`. Each fit learns its own category
vocabulary and numeric statistics. In this example the two training folds
give mean prices of 3.5 and 1. Using the full table's mean of 2 would
pick three neighbors instead of one. Only the final fit uses all six sales.

For numeric targets, `mixed::search_regressor` chooses the lowest mean
squared error. Both calls use a `FoldPlan`. With a `TimePlan`, use
`mixed::search_time_classifier` or `mixed::search_time_regressor` as in
the [daily orders example](#forecast-with-a-reporting-delay).

### Score the choice itself

The best score in a search is a little too good, because the same rows
picked the winner. Run `./run examples/choose_family.rt` on `main`. The
[example](../examples/choose_family.rt) compares two ridge penalties on
sparse rows with a nearest-neighbor model:

```rust
let choices = vec![
    OneOf::First(SparsePipeline::new(SparseRidge::new(10.0)).ignore_unknown()),
    OneOf::First(SparsePipeline::new(SparseRidge::new(0.1)).ignore_unknown()),
    OneOf::Second(MixedPipeline::new(KNeighborsRegressor::new(2)).ignore_unknown()),
];
let recipe = Tuned::<AbsoluteError, _>::new(choices.clone(), 2, 7);
let honest = mixed::cross_validate_regressor::<AbsoluteError, _>(&recipe, &table, &sales, &outer).unwrap();
```

Each outer fold runs the whole search again on its own training days. The
mean errors of the three candidates are 7.221, 1.048 and 9.667, as in
scikit-learn 1.8.0. Every fold picks the smaller penalty here, so the outer
score comes to 1.05 as well.

### Choose a classifier score

Seven of ten parts pass inspection. A five-neighbor classifier calls
every part good. That gives it 70% accuracy while it misses every fault.
A one-neighbor classifier gets fewer parts right in total, but catches
all three faults. Which one you pick depends on the cost of a miss.

Run [the comparison](../examples/choose_score.rt) with
`./run examples/choose_score.rt` on `main`. All three searches use the same
readings and the same two folds.

```rust
let hits = search_classifier(&choices, &readings, &faulty, &folds).unwrap();
let recall = search_classifier_with::<BalancedAccuracy, _>(
    &choices, &readings, &faulty, &folds,
).unwrap();
let f1 = search_classifier_with::<MacroF1, _>(
    &choices, &readings, &faulty, &folds,
).unwrap();
```

```text
accuracy           k=5  0.700
balanced accuracy  k=1  0.708
macro F1           k=1  0.583
next two parts     [1, 0]
```

These numbers measure different things. Balanced accuracy gives the two
classes equal weight within each fold. Five neighbors score 0.500 on
both folds. One neighbor scores 0.750 and about 0.667. Search averages
those two scores to get 0.708. Pooling all ten predictions would give
0.714 because the two folds have different numbers of faults.

`MacroF1` accounts for false alarms as well as missed faults. In the
first fold, one neighbor flags three parts and catches the only fault.
The F1 score for faulty parts is 2 / (1 + 3) = 0.500. For good parts it
is 4 / (4 + 2), about 0.667. Their average is about 0.583. The second
fold gives the same average. A class that appears only in predictions
still counts in this average with a score of zero.

The one-neighbor model, refitted on all ten readings, flags the first new part
for inspection. For chronological data, use
[`search_time_classifier_with`](../API.md#classifier-scores) with a `TimePlan`.
Import it from `learning::selection` for a matrix or `learning::mixed` for
a named table. In the [daily inspection test](../tests/validation.rt),
three neighbors miss the one fault each day. Balanced accuracy chooses
one neighbor, which catches the fault and flags two good parts too.

### Choose a regression loss

How much should a large miss cost? In [the delivery example](../examples/choose_loss.rt),
one neighbor predicts two delays exactly and misses the other two by six
minutes each. Two neighbors miss by four, two, one and seven minutes.

Run `./run examples/choose_loss.rt` on `main`. Both searches use the same
four deliveries and the same two folds.

| Neighbors | Mean squared error (min²) | Mean absolute error (min) |
| --- | --- | --- |
| 2 | **17.50** | 3.50 |
| 1 | 18.00 | **3.00** |

The default `search_regressor` picks two neighbors. If each minute of
error costs the same, call `search_regressor_with::<AbsoluteError, _>`
to pick one neighbor. After refitting, those two models predict delays
of five and eight minutes for the next delivery.

For a named table, import the search functions from `learning::mixed`.
Use [`search_time_regressor_with`](../API.md#regression-losses) to compare
forecasts on a `TimePlan`. Each window then counts once, even when
the number of deliveries varies by day.

## Forecast with a reporting delay

On `main`, run `./run examples/forecast.rt`. The [daily orders example](../examples/forecast.rt)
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

Day 4 is missing its opening hours. The first window fills them with
7.5 hours, the mean of days 2 and 3. The second uses 8 hours, the mean
of days 3 and 5. Neither training window includes the new `hill` site.
Use `ignore_unknown()` to give it zeros in the location columns. The
default policy would stop the search with `Error::UnknownCategory`.

```rust
let recipe = |alpha| MixedPipeline::new(Ridge::new(alpha)).impute().standardize().ignore_unknown();
let choices = [recipe(0.25), recipe(4.0)];
let found = learning::mixed::search_time_regressor(&choices, &x, &orders, &plan).unwrap();
```

Each day has equal weight even though day 6 has two sites. The penalties
0.25 and 4 give mean daily squared errors of 69.88 and 39.74. To inspect
the winning recipe's held-out predictions, call
`choices[found.best_index].backtest_regressor(&x, &orders, &plan)`.
Pair each prediction with its original row via `indices`, here `[5, 6, 7]`.

Use `found.model` for future orders. Search refits the winner on every
supplied row, so the final schema knows `hill`. With labels through day 7
and a one-day gap, the forecast for eight hours at `hill` on day 9 is
55.2 orders. Keep a later period separate to assess forecast quality.

### Keep production lots together

On `main`, run [the yield example](../examples/grouped_time.rt) with
`./run examples/grouped_time.rt`. Two readings from the same lot can
share a defect. To measure performance on new lots, check the schedule
before fitting.

```rust
let days = [1, 2, 2, 3, 4, 5, 6, 7, 8];
let lots = [7, 8, 7, 9, 10, 11, 12, 13, 13];
let plan = TimePlan::new(&days, 2, 2, 1, None).unwrap().with_groups(&lots).unwrap();
```

The first fit uses days 1–3, skips day 4 and predicts days 5–6.
Both readings from lot 7 stay in training. Lot 13 stays together in
the next forecast on days 7–8. If the day 5 reading belongs to lot 9,
the first fit would see the same lot on day 3. The check then returns
`Error::InvalidSplit`. It also rejects a lot spanning days 4 and 5
because that would split it across the gap and test window.

The example adds days 9–11 to evaluate the selected model on new lots.
Lot 14 appears on days 9 and 11. Start the holdout between row indices
9 and 11, and require two usable inner windows before it.

```rust
let days = [1, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
let lots = [7, 8, 7, 9, 10, 11, 12, 13, 13, 14, 15, 14];
let (checked, outer) = TimePlan::grouped_evaluation(&days, &lots, 2, 2, 1, None, 9, 11).unwrap();
let cut = checked.rows();
assert_eq!(outer.test(), &[9, 10, 11]);
```

Starting on day 10 or 11 would divide lot 14. With the cut on day 9,
`outer.train()` gives the first nine rows, including both readings on
day 2. The example uses these indices to select the development matrix,
then passes the first nine yields and the inner plan to search.
[Checking the outer cut alone](../API.md#time-windows) can give a later
answer when an inner window splits a different group.

Search sees only the nine earlier rows. Once results through day 8 are
available, the refitted model predicts 88 for each held-out row. Its mean absolute
error is 2 percentage points. The inner windows enforce the one-day
gap. The final holdout has no built-in gap.

## Save a model

Import `learning::persistence::Snapshot`. Write `model.to_bytes()` to a
file and load its bytes with the fitted type's `from_bytes`. The
[forest example](../examples/forest.rt) uses
`FittedMixed::<ClassificationForest>::from_bytes(&bytes)` so prediction
can start with raw columns. A numeric matrix has no names or units.
Store that information with your file.

On `main`, run [the linear reload example](../examples/linear_reload.rt)
with `./run examples/linear_reload.rt`. It fits a ridge model for daily
orders and a binary classifier for busy days, then scores fresh opening
hours from their saved bytes. Use `RidgeModel::predict_from_bytes` for
the order forecast and `LogisticModel::predict_proba_from_bytes` for
the probability of class 1. These helpers accept [bare linear models](../API.md#score-a-batch-from-linear-model-bytes).
Use the pipeline loader when the model also needs a fitted transform.

On `main`, run `./run examples/distance_reload.rt` to
[estimate delivery times](../examples/distance_reload.rt) from saved
clusters and historical routes. The example assigns two new routes
to clusters, shows which earlier routes are closest and estimates
travel times from the two nearest deliveries. Each
[batch helper](../API.md#query-saved-clusters-and-neighbors) decodes its
own snapshot. A search file supplies row indices and distances, while
a regression file includes the durations needed to estimate minutes.

**Neighbor snapshots include the training rows** and no
[index](../API.md#search-with-an-index). Supervised neighbor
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
[DataFrame v0.4.0](https://github.com/alexvresearch/rattle-dataframe/tree/v0.4.0)
and [Parallel v0.3.1](https://github.com/alexvresearch/rattle-parallel/tree/v0.3.1).
It uses those exact commits from sibling repositories when available
and otherwise fetches them with Git.
The model file lives in the disposable example container. The example
illustrates the workflow on 12 synthetic rows. Its scores do not measure
accuracy on real parts.

### Forecast orders in a new process

```sh
sh examples/integrations/run.sh forecast
```

The [forecast program](../examples/integrations/forecast/main.rt) uses
scheduled hours to predict order counts. The runner pins separate
[DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/b24ac41580ed9272b56ddbc02e6c6eb18f4808e9)
and [Parallel](https://github.com/alexvresearch/rattle-parallel/tree/c122ac372e23176e9cbf4382ac66cf694b437bba)
commits for this example.

1. **Reserve the last lot.** In `hours.csv`, IDs 10 and 12 share lot 14.
   Cutting after row 10 or 11 would let the model see that lot during
   training. `TimePlan::grouped_evaluation` cuts after row 9 and keeps
   whole lots and tied days together in two validation windows. Each
   window forecasts two rows after a one-row gap.
2. **Match counts by ID.** The rows of `counts.csv` arrive out of order.
   `RecordBatch::reindex` requests targets only for the nine development
   IDs in feature order. Ridge search picks penalty zero (candidate index
   1), refits on all nine rows and saves `orders.rml`.
3. **Check the handoff.** A second process starts in a directory containing
   only the snapshot, `upcoming.csv` and `counts.csv`. It predicts from
   the saved bytes and upcoming hours before looking up actual counts.
   Both processes check predictions of 30, 14 and 38 for this fixture.

Each `score` line lists the worker count, ID, prediction and actual count.
Only absolute errors above half an order appear, so IDs 10 and 12 appear
in input order and ID 11 drops out. The example checks this with one, two
and four workers. It also checks that `par_zip` rejects a short batch of
actuals, which would otherwise hide the error for ID 12.

### Score a DataFrame by column name

```sh
sh examples/integrations/run.sh scoring
```

The [scoring program](../examples/integrations/scoring/main.rt) predicts
rents from area, rooms and city. The runner pins the
[DataFrame](https://github.com/alexvresearch/rattle-dataframe/tree/d575b16e92a823c17772a0c3848bf2c3d63da4dd)
commit it uses.

1. **Train.** `features` copies three named columns of a `RecordBatch`
   into a `mixed::Table`, so the rent and the ID stay out. Missing numbers
   become NaN and are filled with the training mean. A missing city
   becomes an empty text, as it is in a CSV file.
2. **Save.** The snapshot holds the column names, their order, their kinds
   and the city labels along with the model.
3. **Score.** A second process has only the snapshot and `upcoming.csv`.
   It reads the CSV two rows at a time, with its columns in another order,
   and `MixedSchema::arrange` puts them in training order.
4. **Compare.** The same rows built in memory, with nulls for the gaps
   and an extra rent column, give the same predictions bit for bit. A city
   column of integers and a batch without a city are both refused.

Copy `features` into your own program to use it. It is a match over the
DataFrame's column types. The column builders, `pick` and `arrange` are
proved in the library. The match itself is only tested.
