# API reference

Import from `learning`. See the [guide](docs/README.md) for a workflow,
or go directly to [conventions](#conventions), [features](#features),
[estimators](#estimators),
[selection](#selection), [metrics](#metrics) or [persistence](#persistence).

For the separate research target on main, see
[Gaussian process regression with a supplied covariance](research/gp/README.md).
Import that function from `gp`. It has no estimator or snapshot interface.

## Conventions

These hold for the whole library and stay as they are.

| Topic | Rule |
| --- | --- |
| Tables | `f64` cells in row-major order: cell `(i, j)` is `data()[i * cols() + j]`. One row per example. |
| Rows by number | `row(i)` needs `i < rows()`. A proved build asks its caller to prove that, and an unproved one panics. Calls that take a list of row numbers, such as `select`, return `Error::InvalidSplit` instead. |
| Estimator and model | An estimator holds settings. `fit` borrows it and returns a separate model, so one estimator can fit many tables. A model never changes. |
| Class labels | Any `usize`. `classes()` lists them in ascending order and probability columns follow it. Equal scores choose the smaller label. |
| Missing values | NaN marks a missing cell and infinity is refused by `Matrix::new`. Only an imputer, or a pipeline with one, accepts NaN. `fit` and `predict` return `Error::NonFinite` for it. |
| Errors when predicting | Width first, as `Error::FeatureMismatch`, then missing cells. |
| Errors when fitting | No rows gives `Error::Empty`, then a wrong number of targets `Error::LengthMismatch`, then missing cells `Error::NonFinite`. A setting out of range gives `Error::InvalidParameter`. |
| No rows to predict | An empty result, no error. |

Every public call of 0.6.0 still compiles and gives the same numbers, bit for
bit. [One test](tests/calls_0_6.rt) makes all those calls and also compiles
against 0.6.0. [A small consumer](tests/consumer/src/lib.rt) proves what a
program can rely on, from the contracts of the public calls alone.

## Features

[Matrix](tables/src/lib.rt) stores double-precision values in row-major order.
The termination contract covers the methods of both `Matrix` and
[`SparseRows`](tables/src/sparse.rt) when their preconditions hold.
An estimator that uses these tables needs its own termination proof.

| Call | Result |
| --- | --- |
| `Matrix::new(rows, cols, data)` | Consume a `Vec<f64>`. Require a positive width and exactly `rows * cols` values. Infinity is invalid. NaN denotes missing data. |
| `rows()`, `cols()`, `data()` | Dimensions and a borrowed flat slice. |
| `row(i)` | Borrow the zero-based row. An out-of-range index panics, and a proved build requires `i < rows()`. |
| `select(indices)` | Copy rows in the requested order. Repeated indices are allowed. |
| `hstack(other)` | Append columns. Both matrices must have the same row count. |
| `validate()`, `check_width(cols)`, `check_fit(len)` | Require finite values. The last two also check prediction width or nonempty training data and target length. |

[Preprocessing](scaling/src/lib.rt) functions return fitted objects.
The termination guarantee covers fitting and applying these transforms,
including [polynomial features](scaling/src/products.rt).

| Fit | Apply |
| --- | --- |
| `MeanImputer::fit(x)` | `transform(x)` replaces NaNs with training column means. Inspect `means()`. |
| `StandardScaler::fit(x)` | `transform(x)` centers and scales. `inverse_transform(x)` reverses it. Inspect `means()` and `scales()`. Variances use the population denominator. |
| `OneHotEncoder::fit(labels)` | Fit one `&[&str]` column. `categories()` gives output order. `transform(labels)` rejects unknowns. `transform_or_zero(labels)` encodes an unknown as a row of zeros. |

### Curves and joint effects

On `main`, `PolynomialFeatures` turns each row into products of its columns,
so that a linear model can fit a curve, or an effect that two columns have
only together.

| Call | Result |
| --- | --- |
| `PolynomialFeatures::new(columns, degree)` | Every product of one through `degree` columns, repeats included. Columns `a` and `b` with degree two give `a`, `b`, `a*a`, `a*b` and `b*b`. |
| `PolynomialFeatures::interactions(columns, degree)` | The same without repeats: `a`, `b` and `a*b`. |
| `with_ones()` | Put a column of ones first. The linear models here fit an intercept of their own and don't need it. |
| `terms()` | The columns that each output column multiplies, as in `[[0], [1], [0, 0], [0, 1], [1, 1]]`. |
| `transform(x)` | One output column per term. |

```rust
let curve = PolynomialFeatures::new(1, 2)?;
let model = Ridge::new(1e-9).fit(&curve.transform(&x)?, &y)?;
let predicted = model.predict(&curve.transform(&new_rows)?)?;
```

Nothing is learned from the rows, so it is safe to transform them before
splitting. Scale columns with large values first, since powers grow quickly.
A product beyond the range of an `f64` returns `Error::NonFinite`. The
constructors return `Error::InvalidParameter` for zero columns, degree zero
or more than 1,000,000 generated terms. Each later call to `with_ones()`
adds a column outside that construction limit.

The proof covers which terms there are, their order, every product and every
refusal. The order is scikit-learn's, and so is each product to the last bit
in [11 compared tables](tests/polynomial.rt). There the column of ones is on
unless you pass `include_bias=False`. Here it is off unless you ask for it.

### Choose columns

On `main`, give each column a score, then keep the ones you want:

```rust
let scores = learning::class_scores(&train, &labels)?;
let best = ColumnChoice::best(&scores, 10)?;
let model = LogisticRegression::new().fit(&best.transform(&train)?, &labels)?;
let predicted = model.predict(&best.transform(&test)?)?;
```

| Score for each column | Meaning |
| --- | --- |
| `variances(x)` | How much it varies, over the number of rows. |
| `class_scores(x, labels)` | How far apart the class means lie, next to the spread inside the classes. This is the F value of a one-way analysis of variance. |
| `regression_scores(x, y)` | How well a line through that column alone fits the targets, also as an F value. |

A column with a single value gets exactly zero in all three. If nothing is
left over, such as when each class has a value of its own, the score is
`f64::MAX`. The F values come without p-values. A score that isn't finite
returns `Error::NonFinite`.

| `ColumnChoice` | What it keeps |
| --- | --- |
| `above(scores, least)` | Every column above `least`. `above(&variances(x)?, 0.0)` drops the constant ones. None left returns `Error::Empty`. |
| `best(scores, count)` | The `count` largest scores. Of equal scores, the earlier column wins. |
| `new(width, columns)` | The columns you name, in ascending order. |

`transform(x)` keeps the same columns of any table with that width, whatever
the values there. `kept()` returns their positions, and `names(all)` picks
their names. Your own scores work too, such as the `worse` field of
[column importance](#which-columns-matter).

Choose from training rows only. A choice made with the test rows makes the
model look better than it is. A `ColumnChoice` isn't an estimator, so it
can't go inside a `Pipeline` or a search yet.

The proof covers each score as named steps in 64-bit arithmetic, that no
column left out scores above one that `best` keeps, every cell of the
smaller table, the names and which error each input gives. It doesn't bound
rounding. On three tables of up to 200 rows, no score was off by more than
one part in a billion from the same score in exact fractions. A [test](tests/column_choice.rt) has values you can check by hand.

### Sparse one-hot rows

On `main`, a fitted `OneHotEncoder` can return the active column of each
row without allocating the dense matrix. The width is `categories().len()`,
even when a batch contains only unseen labels or no rows.

| Call | Result |
| --- | --- |
| `indices(labels)` | `Result<Vec<Option<usize>>, Error>`. Every entry is `Some(j)` on success. Any unseen label returns `Error::UnknownCategory`. |
| `indices_or_zero(labels)` | `Vec<Option<usize>>`. Each unseen label contributes one `None` in its original position, representing a row of zeros. |
| `dense_cells(row_count)` | Return `Some(row_count * categories().len())` without allocating, or `None` if the byte length would exceed `isize::MAX`. |
| `expand(rows)` | Convert `&[Option<usize>]` to `Result<Matrix, Error>` in fitted column order. After the shape check, reject any index at or above the fitted width with `Error::InvalidLabel` before allocating. |

Both index methods use one binary search per label. Each index is zero-based
and refers to `categories()`. Use the same encoder to expand cached rows.
The indices alone cannot identify which vocabulary produced them.

`expand`, `transform` and `transform_or_zero` return `Error::Shape` for
`2^60` cells or more, before checking indices or labels. Each `f64` takes
eight bytes. The size check covers the signed byte limit. Compare
`8 * cells` with your own memory budget before allocating.

Given the same labels and encoder, `expand` on the output of `indices`
agrees with `transform` whenever both succeed. The same holds for
`indices_or_zero` and `transform_or_zero`. In each dense result, cell
`(i, j)` is `1.0` exactly when `rows[i] == Some(j)` and `0.0` otherwise.
See the [scoring example](examples/one_hot_indices.rt).

### Fewer columns

`Pca::fit(x, count)` finds the `count` directions along which the rows differ
most. It needs two rows, finite cells and at least `count` columns.

| Call | Result |
| --- | --- |
| `transform(x)` | Each row's place along the directions, one column per direction. |
| `inverse_transform(places)` | Rows from their places. What the other directions held is lost. |
| `components()` | One direction per row, the one with the largest variance first. The largest coordinate of each is positive. |
| `variances()`, `ratios()` | The variance along each direction, over the number of rows less one, and its part of the total. |
| `means()`, `total_variance()` | The mean of each column, and the variance of all columns together. |

Columns are centered but not scaled. Fit a `StandardScaler` first if their
units differ. A table whose values are too large to square returns
`Error::NonFinite`, and one whose directions do not settle returns
`Error::NoConvergence`.

#### Directions inside a pipeline

On `main`, `Projected::new(estimator, count)` gives an estimator each row's
place along `count` directions. It's an estimator itself, so it goes in a
`Pipeline`, a search or a `OneOf`.
[Pick the number of directions by folds](examples/projected.rt):

```rust
let recipe = Pipeline::new(Projected::new(Ridge::new(0.1), 2)).standardize();
```

Each fit learns the directions from its own rows. Validation rows get their
places from the means and directions of the training rows.
`FittedProjection` gives them back with `pca()` and the model behind them with
`estimator()`. Errors come in the order of the steps: the PCA fit, the places,
then the estimator.

`Pca` and `FittedProjection` [save and load](#persistence). A loaded `Pca`
returns the same bits from `transform` and `inverse_transform`. If two
directions hold the same variance, only the plane they span is meaningful.
Another library may return other axes in that plane.

### Mixed columns

Import [learning::mixed](mixed_tables/src/lib.rt). `Table::new(fields)` takes a
`Vec<(&str, Column)>` with unique, nonempty names and equal column lengths.
Use `Column::Numeric(Vec<f64>)`, `Column::Categorical(Vec<String>)` or the
shortcut `Column::categorical(&[&str])`. Tables support `rows()`, `cols()`,
`names()` and `select(indices)`.

On `main`, these build columns with missing values and choose columns by
name. The [scoring program](docs/README.md#score-a-dataframe-by-column-name)
uses them on DataFrame batches.

| Call | Result |
| --- | --- |
| `Column::numbers(&[Option<f64>])` | Build a numeric column. `None` becomes NaN, which `impute` fills. |
| `Column::integers(&[Option<i64>])` | Build a numeric column from integers. Integers beyond 2^53 in either direction return `Error::InvalidParameter`, since `f64` could round them. |
| `Column::texts(&[Option<String>], missing)` | Build a categorical column. A missing text takes the label in `missing`. With `None` there, a missing text returns `Error::InvalidParameter`. |
| `table.pick(&[&str])` | Copy the columns with these names, in this order. Use it to keep the features and leave out the target. A name that the table lacks returns `Error::FeatureMismatch`. |
| `schema.arrange(&table)` | Find the training columns by name, copy them in training order and leave out the rest. A missing column or a column of another kind returns `Error::FeatureMismatch`. |

On `main`, two optional checks help separate the target from the features
and validate a [scoring batch](tests/scoring_schema.rt) before encoding.

| Check | Result |
| --- | --- |
| `table.check_target_absent(target)` | Return `Error::InvalidParameter` if any column has exactly this name. Pass the original target name as `&str` before fitting or search. This check cannot detect renamed or derived copies of the target. |
| `model.schema().check_input(&batch)` | Return `Error::FeatureMismatch` for a missing, extra, renamed, reordered or differently typed column. Accept a matching layout even with zero rows. |

Both return `Ok(())` on success. Neither check reads cell values.
`transform` and prediction still check the layout and apply the fitted
policies for missing numbers and unseen categories. The same checks
work with [reloaded models](tests/mixed_snapshot.rt).

| Call | Behavior |
| --- | --- |
| `MixedPipeline::new(estimator)` | Set up one-hot encoding for string columns. Numeric columns pass through by default. |
| `impute()`, `standardize()` | Fit the requested numeric steps in that order. Categorical columns keep their indicator values. |
| `ignore_unknown()` | Encode an unseen string as zeros for its column only. The default returns `UnknownCategory`. |
| `fit_classifier(table, y)`, `fit_regressor(table, y)` | Learn preprocessing and fit the estimator. Return a `FittedMixed` model. |
| `cross_validate_classifier(table, y, plan)`, `cross_validate_regressor(table, y, plan)` | Fit a fresh schema per `FoldPlan` split. Return `Validation`. |
| `backtest_classifier(table, y, plan)`, `backtest_regressor(table, y, plan)` | Fit a fresh schema per `TimePlan` window. Return `TimeValidation`. |
| `cross_validate_regressor_with::<L>(table, y, plan)`, `backtest_regressor_with::<L>(table, y, plan)` | On `main`, use a [regression loss](#regression-losses) on each fold or window. |
| `predict_classifier(table)`, `predict_regressor(table)` | Apply the fitted schema and predict. Input names, order and types must match training. |

On `main`, the search functions in `learning::mixed` take a slice of
candidates of one type, the raw table, targets and a plan. A candidate is
a `MixedPipeline`, a [`SparsePipeline`](#sparse-pipelines) or a
[mix of kinds](#mix-kinds-and-nest-searches).

| Call | Plan | Objective |
| --- | --- | --- |
| `search_classifier(candidates, table, y, plan)` | `FoldPlan` | Highest mean accuracy |
| `search_classifier_with::<S, _>(candidates, table, y, plan)` | `FoldPlan` | Highest mean [classifier score](#classifier-scores) |
| `search_regressor(candidates, table, y, plan)` | `FoldPlan` | Lowest mean squared error |
| `search_regressor_with::<L, _>(candidates, table, y, plan)` | `FoldPlan` | Lowest mean [regression loss](#regression-losses) |
| `search_time_classifier(candidates, table, y, plan)` | `TimePlan` | Highest mean accuracy |
| `search_time_classifier_with::<S, _>(candidates, table, y, plan)` | `TimePlan` | Highest mean [classifier score](#classifier-scores) |
| `search_time_regressor(candidates, table, y, plan)` | `TimePlan` | Lowest mean squared error |
| `search_time_regressor_with::<L, _>(candidates, table, y, plan)` | `TimePlan` | Lowest mean [regression loss](#regression-losses) |

Each candidate learns a fresh schema on the training rows of each split.
Each fold or [time window](#time-windows) has equal weight. A category
seen only in a gap or outside the training window is unknown at prediction
time. Use `ignore_unknown()` on that candidate to allow it.
The returned `SearchResult` has `mean_scores` in input order, the first
best index and the winning model refitted on all supplied rows.
An empty slice returns `Error::Empty`. The first evaluation error, a
nonfinite mean or a failed refit stops the search.

To score one candidate, pass it to `mixed::cross_validate_classifier::<S, _>`
or `mixed::cross_validate_regressor::<L, _>` with a `FoldPlan`, or to
`mixed::backtest_classifier::<S, _>` or `mixed::backtest_regressor::<L, _>`
with a `TimePlan`.

`FittedMixed` exposes `schema()`, `estimator()` and `transform(table)`.
The `MixedSchema` can also `transform(table)` independently. Its `names()`
and `vocabularies()` follow input order. Numeric entries are `None` and
each string column has a sorted vocabulary. Each numeric column contributes
one feature and each category contributes one indicator. `width()` gives the
encoded width. Inspect `imputer()`, `scaler()` and `ignores_unknown()` for
the stored policy and statistics. See [an end-to-end example](examples/forest.rt).

### Sparse mixed rows

On `main`, call `MixedSchema::fit_unscaled(&train, ignore_unknown)` on
each fold's training table. This learns the same sorted categories and
feature order as the plain mixed pipeline. Empty training data returns
`Error::Empty`. Fitting reads the category columns and leaves numeric
validation to export.

`schema.sparse_row(&batch, i)` returns
`Result<Vec<Option<(usize, f64)>>, Error>`. Each input field has one slot,
in order. The indices are absolute, strictly increasing across present
slots and below `schema.width()`.

| Input | Export |
| --- | --- |
| Numeric | Its index and raw value, including zero. A missing number returns `Error::NonFinite`. |
| Known label | Its fitted feature index and `1.0`. |
| Unseen label | `Error::UnknownCategory` when strict, or `None` when `ignore_unknown` is true. Later fields keep their indices. |

An incompatible name, order or kind returns `Error::FeatureMismatch`.
A schema with imputation or scaling returns `Error::InvalidParameter`.
Use `transform` for those schemas. An out-of-range row returns
`Error::InvalidSplit`. For an empty scoring table use `check_input`
before starting the row loop.

The [scoring example](examples/sparse_mixed.rt) skips absent entries and
numeric zeros to build compressed sparse row arrays. Schema fitting stores
vocabularies and temporary labels for one column at a time. Row export
allocates one slot per input field and uses binary search for each label.
Neither step allocates a rows-by-expanded-width buffer. `MixedPipeline`
fits use dense matrices. Use a [`SparsePipeline`](#sparse-pipelines) to
avoid them.

### Sparse linear scoring

On `main`, bind fitted coefficients to the **same unscaled schema** that
produced the training rows. The [regression example](examples/sparse_linear.rt)
saves the resulting model and scores a new table after reload.

| Call | Result |
| --- | --- |
| `schema.bind_ridge(coefficients, intercept)` | `Result<FittedMixed<RidgeModel>, Error>` |
| `schema.bind_logistic(coefficients, intercept, classes)` | `Result<FittedMixed<LogisticModel>, Error>` |
| `model.predict_sparse_regressor(&batch, row)` | One regression prediction as `Result<f64, Error>` |
| `model.predict_sparse_classifier(&batch, row)` | One binary label as `Result<usize, Error>` |

Both constructors consume the schema and a `Vec<f64>` with one coefficient
per **expanded** feature in fitted order. Equal lengths cannot detect
permuted coefficients. Pass the intercept separately. Wrong widths,
nonfinite parameters and unordered or equal class IDs return
`Error::InvalidModel`. Use `[lower, higher]` for the two class IDs.

Scoring starts at the intercept and adds the product of each present
field and its coefficient in input order. A positive score selects
the higher class. A tie selects the lower class. A nonfinite score
returns `Error::NonFinite`. [Sparse row checks](#sparse-mixed-rows)
apply, including the schema's policy for unseen labels. Binding or
scoring with an imputer or scaler returns `Error::InvalidParameter`.

Use the existing `RMC1` mixed snapshot format to keep the vocabulary,
policy and model together. The sparse prediction methods also work
with unscaled mixed ridge and logistic fits made by `MixedPipeline`.
Each call allocates one slot per input field. Get the coefficients from
[a sparse fit](#fit-sparse-rows) to avoid the expanded matrix in
training as well.

### Fit sparse rows

On `main`, `SparseRows` holds a table that is mostly zeros. Import it from
`learning`. Memory grows with the stored pairs, not with rows times columns.

| Call | Result |
| --- | --- |
| `SparseRows::new(width)` | No rows yet. A width of zero returns `Error::Shape`. |
| `rows.push(&[(feature, value)])` | Adds one row. Features must rise and lie below the width. Values must be finite. A refused row leaves the table as it was. |
| `SparseRows::from_matrix(&x)` | Every nonzero cell of a dense matrix |
| `schema.sparse_rows(&table)` | Every row of a [mixed table](#sparse-mixed-rows) in fitted feature order, without zeros and ignored labels. The schema must be unscaled. |
| `rows()`, `cols()`, `count()`, `row(i)` | The shape, the number of stored pairs and one row |
| `select(&indices)` | A copy of those rows in that order, for folds |

`SparseRidge::new(alpha).fit(&rows, &y)` minimizes the same objective as
[`Ridge`](#linear-models). `LogisticRegression::fit_sparse(&rows, &labels)`
uses the same objective, class weights and solver settings as `fit`. Both
leave the intercept out of the penalty and return the usual `RidgeModel`
and `LogisticModel`, so saving and dense prediction work too.

The solver takes Newton steps and solves each one with conjugate gradients.
It never builds a columns-by-columns matrix. `SparseRidgeFit` has `model()`,
`into_model()`, `rounds()` and `settled()`. Ridge stops when the largest
gradient component falls to `tolerance` times its value at zero. Change
that with `with_solver(max_iter, tolerance)`. Check `settled()`, or
`converged()` on a logistic model, since a limit can end a fit early.
A run that overflows returns `Error::NonFinite`.

`predict_sparse` gives one prediction per row for either model and
`predict_proba_sparse` gives the probability of the larger label. The
[delivery example](examples/sparse_fit.rt) fits named columns, saves the
model with its schema and scores new orders.

### Sparse pipelines

On `main`, `SparsePipeline` learns the labels and fits on sparse rows in
one call. Import it from `learning::mixed`.

| Call | Result |
| --- | --- |
| `SparsePipeline::new(estimator)` | Takes a `SparseRidge` or a `LogisticRegression`. |
| `ignore_unknown()` | Gives a label that training lacked no feature. The default returns `Error::UnknownCategory`. |
| `fit(&table, &y)` | A `FittedMixed` model, with the same snapshot format as a dense fit |
| `model.predict_sparse(&table)` | One prediction per row without a dense table |

Numbers go in unscaled, and a missing one returns `Error::NonFinite`. A
ridge fit that runs out of rounds returns `Error::NoConvergence`. A logistic
fit returns its model, so check `converged()`.

Pass sparse pipelines to any search or score in `learning::mixed`. Each
training fold learns its own labels. In [the test](tests/sparse_folds.rt),
two folds over 20,000 rows and 20,000 labels raise peak memory by less than
60 MB. A dense table for that data would take over 2 GB.

It's proved that the sparse rows hold the same numbers as the table that
`schema.transform` gives, apart from the sign of a zero.

## Estimators

`Classifier` and `Regressor` expose `fit(&x, &y)`. Import `ClassifierModel`
or `RegressorModel` for `predict(&x)` on the returned model. Class IDs
are `usize`. Regression targets are finite `f64`. Prediction returns a
vector in input order. Empty prediction batches retain the training width.

### Linear models

Import from [learning::linear](linear_models/src/lib.rt). Use a finite,
nonnegative penalty. Each ridge or binary logistic fit exposes
`coefficients()` and an unpenalized `intercept()`.

- `Ridge::new(alpha)` minimizes summed squared residuals plus
  `alpha * sum(weight²)`. Zero selects ordinary least squares. Rank-deficient
  unregularized problems can return `Error::Singular`. Use
  `RidgeModel::from_parts(weights, intercept)` for an existing predictor.
- `LogisticRegression::new(alpha)` minimizes summed binary log loss plus
  `alpha / 2 * sum(weight²)`. It requires exactly two distinct labels.
  `with_solver(max_iter, tolerance)` controls the iteration limit and the
  largest absolute gradient component. Defaults are 100 and `1e-8`.
  Check `converged()` and `iterations()` after fitting. A limit can yield
  a usable but unconverged predictor. Imported predictors return `None`.
- `with_class_weights([low, high])` multiplies each row's log loss by the
  weight for the smaller or larger label. Both weights must be finite
  and positive. Otherwise fitting returns `Error::InvalidParameter`.
  The penalty stays the same. The solver checks the gradient of the
  weighted sum, so multiplying both weights can change the fit.
- `with_balanced_class_weights()` gives each class equal total weight.
  A class with `k` rows in a binary fit of `n` rows gets `n / (2 * k)`
  per row. Counts come from the training rows of that fit. The last
  weighting call wins. The default gives each row weight one.
- `LogisticModel::classes()` returns sorted labels. `predict_proba(x)` gives
  one probability per row for the larger label. A tie selects the smaller
  label. `LogisticModel::from_parts(weights, intercept, classes)` needs two
  increasing label IDs.
- `LogisticRegression::new(alpha).one_vs_rest()` returns
  [`OneVsRestLogistic`](linear_models/src/multiclass.rt). Each
  `fit(&x, &y)` needs at least two classes. It fits a separate binary
  model for each observed label, with 1 for that label and 0 for the
  rest. Configure the solver and weights before `one_vs_rest`. Fixed
  weights mean `[rest, member]` for each binary fit. Balancing recomputes
  the two counts independently for every class and fold.
- `OneVsRestModel::classes()` gives ascending labels. `models()[i]` is
  the binary predictor for `classes()[i]`. Inspect its `converged()` and
  `iterations()` separately. `predict(&x)` selects the largest linear
  score, breaking ties in favor of the smaller label.
  `predict_proba(&x)` returns a row-major matrix with one column per
  class. It scales the binary probabilities in log space before dividing
  by their row sum. An overflowing output shape returns `Error::Shape`.
  Nonfinite inputs, linear scores or normalized probabilities return
  `Error::NonFinite`. A wrong feature width returns `Error::FeatureMismatch`,
  including for an empty batch. See [the worked example](docs/README.md#fit-one-logistic-model-per-class).
- `OneVsRestModel::from_parts(classes, models)` accepts at least two
  strictly increasing labels and one `LogisticModel` per label. Every
  component must use `[0, 1]` labels and the same feature width.
  Inconsistent parts return `Error::InvalidModel`. Keep the class list
  alongside the individual [binary snapshots](#persistence).

#### One logistic model for all classes

On `main`, `learning::linear::MultinomialLogistic::new(alpha)` fits all
classes together. It minimizes summed softmax log loss plus
`alpha / 2 * sum(weight²)`, with no penalty on the intercepts. This is
scikit-learn's `LogisticRegression` with `C = 1 / alpha`. One-vs-rest fits
separate binary models instead, so the two give different probabilities.

- `fit(&x, &y)` works in every fold and search, like the other classifiers.
  `fit_sparse(&rows, &y)` takes [sparse rows](#fit-sparse-rows). It needs two or
  more distinct labels. Otherwise it returns `Error::InvalidLabel`.
- `fit_weighted(&x, &y, &sample)` and `fit_sparse_weighted` multiply each
  row's loss by its weight. A weight of two counts a row twice, and zero
  leaves it out. Weights must be finite and nonnegative.
- `with_class_weights(vec![..])` takes one positive weight per class, in
  label order. `with_balanced_class_weights()` gives a class whose rows
  weigh `s` the weight `total / (classes * s)`. Both multiply the row
  weights. If a class has no weight at all, or a list has the wrong length,
  the fit returns `Error::InvalidParameter`.
- `with_solver(max_iter, tolerance)` limits the Newton steps and the largest
  absolute gradient component. Defaults are 100 and `1e-8`. Read
  `converged()` and `iterations()` afterwards.
- `classes()` gives ascending labels. `intercepts()` has one number per
  class. `coefficients()` has one row per feature and one column per class.
  Each of those rows adds up to about zero.
- `predict(&x)` and `predict_sparse(&rows)` choose the largest score. Ties go
  to the smallest label. `predict_proba` and `predict_proba_sparse` return
  one row per input and one column per class. A score that isn't finite
  returns `Error::NonFinite`.
- `MultinomialLogisticModel::from_parts(classes, intercepts, coefficients)`
  rebuilds a model from those parts. There is no snapshot for it yet.

It's proved that a fit returns the exact result of the solver's steps in
binary64, that a model reported as converged has every gradient component
within the tolerance, and which error each input gives. The proof doesn't
bound rounding error or promise that a fit converges.

#### Lasso and elastic net

On `main`, `learning::linear::ElasticNet` fits a line and sets the slopes of
columns that don't help to exactly zero.

```rust
let model = ElasticNet::lasso(0.5).fit(&x, &y)?;
let used: Vec<usize> = (0..x.cols()).filter(|j| model.coefficients()[*j] != 0.0).collect();
```

- `ElasticNet::new(alpha, share)` minimizes `sum(miss²) / (2 * rows) +
  alpha * share * sum(|slope|) + alpha * (1 - share) / 2 * sum(slope²)`, like
  scikit-learn with `l1_ratio = share`. The intercept has no penalty.
  `ElasticNet::lasso(alpha)` has a share of one.
- Alpha must be above zero and the share above zero and at most one. For the
  squares alone, use [`Ridge`](#linear-models), which solves them directly.
- Columns that move together share a slope with a share below one. The lasso
  tends to keep one of them. Bring columns to
  [a common scale](#features) first, since the penalty treats all slopes alike.
- `with_solver(max_iter, tolerance)` limits how often the fit goes over the
  columns. The usual values are 1000 and 1e-4.
- The model has `coefficients()`, `intercept()`, `rounds()`, `gap()` and
  `settled()`. Without rounding, no other line could lower the sum of the
  objective over the rows by more than `gap()`. A model is settled when that is
  within `tolerance` times the squared distance of `y` from its mean.
- `line()` is a `RidgeModel`, which can be [saved](#persistence).

The contract names each step of the fit in 64-bit arithmetic, and it is proved
that the code takes those steps and which error each input gives. It doesn't
bound the rounding error or promise that a fit settles. The gap comes from the
final slopes alone, not from what the steps kept track of.
On 15 tables the zeros and the values were the same as scikit-learn's, to 12 digits.

#### Linear support vector machine

On `main`, `learning::linear::LinearSvm::new(alpha)` looks for a line with a
wide margin between one class and the rest. It minimizes the summed squared
hinge loss plus `alpha / 2 * sum(weight²)`, with no penalty on the
intercept. A row that is past its margin has no effect on the line. See the
[example](examples/linear_svm.rt).

- `fit`, `fit_sparse`, `fit_weighted`, `fit_sparse_weighted`,
  `with_class_weights`, `with_balanced_class_weights` and `with_solver` work
  as in [the logistic model above](#one-logistic-model-for-all-classes).
- Two classes share one line, with the larger label above it. Three or more
  classes get one line each, in `classes()` order. `lines()` says how many
  there are. `training()` gives the Newton steps of each line and whether its
  gradient came within the tolerance.
- `decision_scores(&x)` and `decision_scores_sparse(&rows)` return one row
  per input and one column per line. These scores aren't probabilities.
- `predict` and `predict_sparse` compare one score with zero, or choose the
  largest of several. Ties go to the smallest label.
- `LinearSvmModel::from_parts(classes, intercepts, coefficients)` rebuilds a
  model. There is no snapshot for it yet.

scikit-learn's `LinearSVC` with `C = 1 / alpha` has the same loss but also
penalizes the intercept. The two agree when its `intercept_scaling` is large.
The proofs cover the same points as for the logistic model, for every line.

### Probability calibration

On `main`, `learning::calibration::SigmoidCalibration` turns the scores of
any two-class model into probabilities. Fit it on rows that the model
didn't train on. The [example](examples/calibration.rt) uses four separate
sets of rows: for the model, the curve, the cutoff and the report.

- `new()` stops when both parts of the gradient are within `1e-8`, or after
  100 Newton steps. `with_solver(max_iter, tolerance)` changes that.
- `fit(actual, scores)` returns a `Sigmoid`. The larger of the two labels is
  positive. It refuses unequal lengths, no rows, scores that aren't finite
  and any number of labels other than two. `training()` gives the steps
  and whether the fit settled.
- `Sigmoid::probabilities(scores)` is `1 / (1 + exp(-(intercept + slope *
  score)))`. `predict(scores)` gives the positive label where that is at
  least the cutoff, which starts at one half.
- `with_cutoff(cutoff)` sets a cutoff between zero and one. Find one with
  [`best_cutoff`](#metrics).
- `Sigmoid::from_parts(negative, positive, intercept, slope, cutoff)`
  rebuilds a curve. `to_bytes()` keeps both labels and the cutoff.

Positives aim at `(p + 1) / (p + 2)` and negatives at `1 / (n + 2)`, for `p`
positives and `n` negatives. That is Platt's rule, so scores that separate
the labels still give a finite curve. The curve matches a separate Newton
solve to `1e-9` and scikit-learn 1.8's to `1e-6`.

It's proved that the curve comes from the
[logistic fit](#one-logistic-model-for-all-classes) on those targets, what
each probability, label and refusal is, and that a saved curve loads again.

### One row at a time

On `main`, `learning::linear::Sgd` fits a line, or a logistic model of two
labels, one row after another. Use it when rows keep arriving or when
they don't fit in memory. The [delivery example](examples/online.rt)
learns from each day's orders.

- `Sgd::new(rate, alpha)` takes steps of size `rate`. `alpha` pulls the
  slopes towards zero and can be `0.0`. `fading()` divides step number `t`
  by the square root of `t`. `with_seed(seed)` sets the order of epochs.
- `regressor(features)` starts an `SgdRegressor`, `classifier([low, high],
  features)` an `SgdClassifier` for two ascending labels. All weights start at zero.
  `rate * alpha` has to be below one.
- `update(&x, &y)` takes one step per row, in the order given.
  `epoch(&x, &y)` does the same in a shuffled order, and the next epoch
  draws another one.
- `model()` returns a `RidgeModel` or `LogisticModel` for predictions.
  `coefficients()`, `intercept()` and `steps()` show the state.
- `to_bytes()` and `from_bytes()` keep the settings, the weights, the step
  number and the draws, so a loaded model goes on exactly as before.

For a row with score `z = b + x · w` the error is `e = z - y` for a line and
`e = sigmoid(z) - y` for the classifier, where `y` is 1 for the higher label and 0 for
the lower one.
A step of size `r` gives `w = w * (1 - r * alpha) - r * e * x` and
`b = b - r * e`. **After any error nothing has changed**, also when the
last row of a large batch overflows. Scale the features first. With steps
that are too large the weights grow until `Error::NonFinite`.

It's proved that the state is what these steps give for all the rows in the
order they came, however they were split. The [tests](tests/online_linear.rt)
match scikit-learn 1.8's `SGDRegressor` and `SGDClassifier` within `1e-13`.

### Multinomial naive Bayes

On `main`, use `learning::linear::MultinomialNB::new(alpha)` for counts
such as occurrences of words in a document. Keep the same feature
order at training and scoring time. Fit with the `Classifier` trait
and predict with `ClassifierModel`. See the [ticket routing example](examples/naive_bayes.rt).

- Choose a positive finite `alpha`. Use `1.0` for Laplace smoothing.
  For each class, add `alpha` once per feature and sum that class's
  observed counts. Divide each smoothed count by the sum of all the
  smoothed counts for that class.
- The prior is the fraction of training rows with that label. An
  all-zero query uses only these priors. An all-zero training class
  has equal feature probabilities.
- `classes()` lists the observed IDs in increasing order.
  `joint_log_scores(&row)` returns one natural log score per class in
  that order. The score is the log prior plus the sum of each feature
  count times its log probability. Scores omit the class-independent
  multinomial coefficient. `predict` chooses the highest score and
  breaks exact ties in favor of the lowest ID.

Finite nonnegative fractional counts are accepted. Negative counts
and invalid smoothing return `Error::InvalidParameter`. Supply at least
two observed labels or fitting returns `Error::InvalidLabel`.
Nonfinite inputs, parameters or scores return `Error::NonFinite`.
The model takes dense rows. Save its counts instead, as below.

#### Count in batches

When rows arrive over time, count them as they come.
`start(&classes, features)` returns a `MultinomialNBCounts` with no rows.
List every class at the start, in ascending order. After that the classes
and the number of features don't change.

- `update(&x, &y)` counts one more batch. A label that isn't in the list
  gives `Error::InvalidLabel`, and a sum that's too large
  `Error::NonFinite`. **After any error nothing has changed**, even if
  earlier rows of the batch were fine.
- `model()` returns the `MultinomialNBModel` for every row so far. Until
  each class has a row it returns `Error::InvalidLabel`.
- `rows()`, `class_rows()` and `feature_counts()` show what was counted.
- `to_bytes()` and `from_bytes()` save the counts and load them again, so
  that a later process can carry on. The file holds no training rows.

It's proved that `model()` meets the contract of `MultinomialNB::fit` for
all the rows in the order they came, however they were split. The
[tests](tests/class_counts.rt) compare the two bit for bit.

### Gaussian naive Bayes

On `main`, use `learning::linear::GaussianNB::new(variance_floor)` for
continuous measurements. Fit with `Classifier` and predict with
`ClassifierModel`. The [parts example](examples/gaussian.rt) uses
a minimum standard deviation of 0.1 mm, so it passes a variance floor
of 0.01 mm².

Each class gets the fraction of training rows with its label as its prior.
For each feature in that class, fitting computes the mean and then the sum
of squared deviations from the mean divided by the **class row count**.
The stored variance is the larger of this population variance and the
specified floor. The floor is absolute, in squared feature units. A constant
feature or a class with just one observation uses the floor.

`classes()` lists the observed IDs in increasing order.
`joint_log_scores(&row)` returns one score in that order per class.
Each score starts with the natural log of the prior and adds the Gaussian
log density of each measurement using that class's mean and variance.
`predict` picks the largest score. Exact ties go to the lowest ID.

- A zero, negative or nonfinite floor returns `Error::InvalidParameter`.
- Fewer than two labels in a nonempty training set returns `Error::InvalidLabel`.
- A wrong row width returns `Error::FeatureMismatch`. Nonfinite inputs,
  overflow in the fitted moments and nonfinite scores return `Error::NonFinite`.

The model uses dense inputs and has no snapshot format.

### Discriminant analysis

On `main`, `Discriminant` fits a normal distribution to each class and
predicts the class under which a row is most likely, given how common each
class is. Unlike [Gaussian naive Bayes](#gaussian-naive-bayes), it learns how
columns move together.

```rust
let model = Discriminant::quadratic().shrink(0.1).fit(&x, &labels)?;
let chances = model.predict_proba(&new_rows)?;
```

- `Discriminant::linear()` gives all classes one covariance, so the borders
  between them are flat. It divides by the rows less the number of classes.
- `Discriminant::quadratic()` gives each class its own, so the borders can
  bend. It divides by the rows of the class less one, so each class needs at
  least two rows, and more rows than columns unless you shrink.
- `shrink(share)` replaces a share from 0 to 1 of each covariance by the same
  variance in every direction, namely the mean variance of the columns. Use it
  with few rows or related columns. It isn't scikit-learn's `reg_param`, which
  adds a variance of one whatever the scale.
- `joint_log_scores(row)` returns one score per class in `classes()` order, without
  the constant that all classes share. `predict_proba(x)` turns the scores
  into probabilities.
- A column that is constant or that others add up to returns
  `Error::Singular` instead of a guess. [Drop it](#choose-columns) or shrink.
- Models can't be saved yet.

The proof covers the means, every cell of each covariance's triangle, the
scores, the probabilities, the labels and which error each input gives, all as
named steps in 64-bit arithmetic. It doesn't bound the rounding error. On
four tables the labels were the same as scikit-learn's. The probabilities
were within 4e-15 of its own, or 4e-10 for a table around one million.

### Decision trees

[learning::tree](tree_models/src/lib.rt) exports `DecisionTreeClassifier::new(max_depth)`
and `DecisionTreeRegressor::new(max_depth)`. Both accept
`with_min_samples_leaf(n)` with a default of one. Depth zero produces a
single leaf. Classification uses Gini impurity. Regression uses squared error.

`ClassificationTree` and `RegressionTree` expose `depth()`, `leaf_count()`
and `feature_importances()`. Importances are normalized impurity decreases
or all zeros for a constant tree. Classifier probabilities from
`predict_proba(x)` follow the sorted `classes()` order.

### Random forests

[learning::forest](tree_models/src/forest.rt) exports `RandomForestClassifier::new(n)`
and `RandomForestRegressor::new(n)`. Use a positive tree count. Each tree
uses a separate stream of random draws derived from its index and the seed.

| Option | Default |
| --- | --- |
| `with_seed(seed)` | 0 |
| `with_max_depth(depth)` | Unlimited. Depth 0 gives a single leaf. |
| `with_min_samples_leaf(n)` | 1. Counts bootstrap occurrences. |
| `with_bootstrap(enabled)` | True. Draw as many rows as the training set contains, with replacement. False uses all rows once. |
| `with_max_features(n)` | Floor of the square root of the width for classification, all features for regression. Choose 1 through the input width. |

Each node samples features without replacement. If none of the selected
features can split the node, the search continues until it finds a legal
cut or exhausts the features. Both `ClassificationForest` and
`RegressionForest` expose `trees()` and `feature_importances()`. The
forest sums tree importances and normalizes the result when nonzero.
Regression averages tree predictions. Classification averages leaf
probabilities in sorted `classes()` order, including zero for a class
absent from a bootstrap sample. `predict_proba(x)` returns the full matrix.
Ties select the lowest class ID.

A batch `fit` can reuse the order of each feature across trees. It caches
up to 64 MiB of ranks for the duration of that fit. The limit covers the
rank arrays alone. Temporary sorting buffers and the trees use additional
memory. Equal values keep their order within the current node, including
repeated bootstrap rows. The [training comparison](benches/forests.md)
checks saved models against the earlier implementation.

For [parallel fitting](examples/integrations/train.rt), map `fit_tree(x, y, i)` over
`0..estimator.n_trees()` and pass the resulting vector of `Result<IndexedTree<_>, Error>`
to `assemble(jobs)`. Use the same training rows and targets for every job.
Assembly checks options, indices, feature widths and class alignment, then
combines trees in index order. It cannot verify that the data were identical.
Individual `fit_tree` calls do not share the batch rank cache.

#### Out-of-bag votes

On `main`, `RandomForestRegressor::fit_tree_oob(x, y, i)` returns
`Result<(IndexedTree<RegressionTree>, Vec<Option<f64>>), Error>`.
The job goes to `assemble` like a regular `fit_tree` result. The vector
has one entry per training row in input order. Each sampled row gets
`None`, even if the bootstrap sample includes it several times. Every
omitted row gets `Some(value)` from the leaf it reaches in that tree.
With `with_bootstrap(false)`, all entries are `None`.

`RandomForestClassifier::fit_tree_oob(x, y, i)` returns
`Vec<Option<usize>>` instead: the label that tree predicts for each
omitted row. Count the labels per row to estimate accuracy. The classes
of a job cover all of `y`, even where its sample misses one.

Both methods validate the same inputs as `fit_tree`, including a finite
target per training row and an index below `n_trees()`. They retain the
draws while fitting, predict the training batch and clear the sampled
positions. Allow extra memory proportional to the row count per active
tree. Snapshots omit both draws and votes.

The [example](examples/out_of_bag.rt) averages available votes in tree
index order and keeps a count for each row. Zero votes leave the estimate
missing. When measuring error, report coverage and score only covered
rows. Use a separate evaluation split for decisions that require unseen
groups or future periods.

### Gradient boosting

[learning::boosting](tree_models/src/boosting.rt) is available on `main`
after 0.6.0. Use `GradientBoostingRegressor::new(n_estimators, max_depth,
learning_rate)` for squared-error regression. Fit a positive number of
trees with a finite positive rate. Rates above one are allowed. Depth zero
gives every tree a single leaf.

The fitted `GradientBoostingModel` starts at the running mean of the targets.
Each tree fits the residuals on all training rows, considering all features
and allowing one row per leaf. The leaf value is a correction. Training
and prediction add `learning_rate * correction` to the previous prediction
in tree order. Read the starting value, rate and unscaled trees with
`initial_prediction()`, `learning_rate()` and `trees()`.
[Follow two rounds by hand](docs/README.md#fit-the-error-left-by-a-tree).

`fit` checks for an empty training set, a length mismatch and nonfinite
features in that order. Invalid counts or rates then give
`Error::InvalidParameter`. Nonfinite targets, a nonfinite mean, residuals
or updated predictions give `Error::NonFinite` at the first failed step.

`predict` checks the feature count before the feature values. A correctly
shaped empty batch returns an empty vector. A new combination of features
can cause overflow even when all training predictions were finite.
The first nonfinite update returns `Error::NonFinite`. `predict_after(x,
count)` gives the predictions after the first `count` trees.

### Boosting for two classes

`boosting::GradientBoostingClassifier::new(n_estimators, max_depth,
learning_rate)` is available on `main` after 0.6.0. It takes any two labels.
The first score is the log odds of the larger label. Each tree fits the
label minus the current probability, and each leaf takes one Newton step on
the log loss: the sum of its residuals over the sum of `p * (1 - p)`. A leaf
whose rows are all but certain takes no step.

| Call on `BoostedClassifier` | Result |
| --- | --- |
| `predict(x)` | The larger label where its log odds are at least zero |
| `predict_proba(x)` | The probability of the larger label |
| `decision_function(x)` | Its log odds |
| `decision_after(x, count)` | Its log odds after the first `count` trees |
| `losses()` | The watched log loss after each round |
| `classes()`, `scores()` | Both labels, and the trees behind the scores |

There are two ways to stop early. `fit_watched(x, y, watched, labels,
patience)` takes the rows to watch from you. After each round it measures the
log loss of those rows, and it stops once `patience` rounds in a row had no
smaller loss. The model keeps the trees up to the first of the smallest
losses. `losses()` also lists the rounds after it.

`EarlyStopping::new(boosting, parts, patience, seed)` is a classifier that
picks the watched rows itself. It deals the rows given to `fit` into `parts`
parts by class, watches the first and trains on the others. In
cross-validation or a search, those are training rows of the fold, so held-out
rows never decide when to stop. Grouped rows and forecasts need a split of
your own with `fit_watched`.

Scores of any size give probabilities between zero and one, and finite
losses. Training rows with one label or three give `Error::InvalidLabel`, as
do watched labels that training never saw. Zero patience gives
`Error::InvalidParameter`. Features are compared as 64-bit numbers.

### Inputs in 32 bits

scikit-learn rounds the features of its trees, forests and boosting to 32 bits,
so a value next to a split can fall on the other side there. To get its
predictions, wrap the estimator on `main`:

```rust
use learning::tree::{DecisionTreeClassifier, SingleInputs};

let model = SingleInputs::new(DecisionTreeClassifier::new(3)).fit(&x, &labels)?;
let classes = model.predict(&other)?;
```

The model rounds the rows of every prediction too, so you can't forget one side.
`SingleInputs` takes any classifier or regressor, works in a search or as the last
step of a `Pipeline`, and saves as `RMF1`. A missing cell, or a number too large
for 32 bits, gives `Error::NonFinite`. `inner()` is the model without rounding.
Call `tree::single(&x)` on the rows before you use its other methods, such as
`predict_proba`. [400 rows next to splits](tests/single_inputs.rt) get the same
classes as in scikit-learn 1.8.0. One rule is still different: scikit-learn never splits
between two values of a feature that are at most `1e-7` apart, and these trees do.

### Nearest neighbors

[learning::neighbors](neighbor_models/src/lib.rt) uses exact Euclidean search.
`NearestNeighbors::fit(x, k)` stores the training rows.
`kneighbors(x)` returns one list of `Neighbor { index, distance }` per
query. Distance ties favor earlier training rows. Choose `1 <= k <= rows`.

`KNeighborsClassifier::new(k)` and `KNeighborsRegressor::new(k)` default to
`Weights::Uniform`. With `with_weights(Weights::Distance)`, exact matches
share all the weight when present. Otherwise each vote is proportional to
inverse distance. Both models expose `kneighbors(x)`. The classifier exposes
`classes()` and `predict_proba(x)`. Tied votes select the smallest label.

#### Search with an index

Without an index, each query reads every training row. `indexed()` sorts the
rows of a fitted search, classifier or regressor into nested boxes, and a
query then skips each box that is too far away to hold one of its `k` rows.

```rust
let model = KNeighborsRegressor::new(5).fit(&past, &minutes)?.indexed();
let estimates = model.predict(&today)?;
```

| Before | After `indexed()` | Get it back |
| --- | --- | --- |
| `NearestNeighbors` | `IndexedNeighbors` | `into_search()` |
| `KNeighborsClassifierModel` | `IndexedClassifier` | `into_model()` |
| `KNeighborsRegressorModel` | `IndexedRegressor` | `into_model()` |

**The results are the same**, including the order of equal distances, the
weights of exact matches and every error. This is proved, rounding included:
both forms meet the same contract. A query so far away that a square could
overflow reads every row instead.

The index helps with few columns. With 50,000 rows and 300 queries, one run
each under translated Linux x86-64 took:

| Columns | Every row | Index |
| ---: | ---: | ---: |
| 2 | 64 ms | 0.6 ms |
| 5 | 76 ms | 2.5 ms |
| 8 | 87 ms | 11–13 ms |
| 10 | 92 ms | 50 ms |
| 12 | 103 ms | 107 ms |
| 20 | 138 ms | 163 ms |
| 50 | 313–340 ms | 374 ms |

Building it took 11 to 187 ms. A query that can't skip enough soon goes back
to reading every row, which limits the loss.

Files hold the training rows and no index. Save `into_model()`, and call
`indexed()` again after loading. See
[indexed_neighbors.rt](examples/indexed_neighbors.rt).

### Clustering

[learning::cluster](cluster_models/src/lib.rt) exports `KMeans::new(k)`.
`fit(x)` uses one greedy k-means++ start with seed 0. This is equivalent to
`with_kmeans_plus_plus(0, 1)`. Identical inputs and settings reproduce the
same fitted model.
`with_max_iter(n)` defaults to 300. `with_tol(t)` defaults to `1e-4` and
compares absolute Euclidean movement of each center with the threshold.

- `with_kmeans_plus_plus(seed, starts)` runs Lloyd's algorithm from `starts`
  greedy seedings and keeps the lowest inertia. Ties favor the earlier
  start. Use at least one start. Each additional start adds fitting work.
- `with_farthest_first()` restores the earlier deterministic rule. Start
  at row zero, then choose the point farthest from its nearest center.
  Distance ties favor earlier rows. Outliers can attract centers.
- The last initialization setting wins. `fit_from(x, initial)` always runs
  once from the supplied matrix of `k` centers, ignoring both settings.

Cluster numbers follow the seeding order and can change with the seed
or initialization method. Loading an existing snapshot preserves its
fitted centers and labels.

When two candidate costs overflow, the initializer compares the sums
again after scaling the individual squared distances. The fitted model
still needs finite center movements and inertia. If a start fails, the
fit can use another successful start. At extreme scales, rescale features
to keep individual squared distances representable.

`KMeansModel` exposes `centers()`, `labels()`, `inertia()`, `iterations()`,
`converged()` and `predict(x)`. Ties select the lowest center index.
Duplicates can leave fewer than `k` distinct occupied clusters.
`silhouette_score(x, labels)` measures Euclidean separation and needs
between two and `rows - 1` occupied clusters. It takes quadratic time in
the number of rows.

#### Move the centers with each batch

On `main`, `KMeansBatches` keeps centers and how many rows each one is the
mean of. Start with `KMeansBatches::new(&centers)`, or carry on from a fit
with `model.batches()`.

- `update(&x)` assigns each row to the nearest center, then folds it into
  that center's mean. Centers stay put while the batch is assigned. It
  returns the assignments. After an error nothing has changed.
- `predict(&x)` assigns rows without moving anything. `centers()`,
  `counts()` and `rows()` show the state, and it saves and loads.
- A center made with `new` counts as no rows, so its first row replaces it.
- A center that gets no rows stays where it is. scikit-learn moves such
  centers unless `reassignment_ratio` is zero. With zero, `partial_fit`
  gives the same labels, counts and centers within `1e-13`.

What each update does to every center and count is proved. How the rows are
split matters here, since the centers move between batches.

#### Clusters of any shape

On `main`, `Dbscan` finds clusters without a count to aim for, and leaves
outliers without a label.

```rust
let model = Dbscan::new(0.4, 5).fit(&x)?;
```

- A core point has at least five points within `0.4`, itself included. Core
  points within `0.4` of each other are in one cluster, and so on along any
  chain.
- Another point within `0.4` of a core point joins its cluster. If there are
  several, it joins the one with the lowest number.
- `labels()` gives each row's cluster, or `None`. `cores()` marks the core
  points and `clusters()` counts the clusters. They are numbered in the order
  of their first core points.

These rules leave one answer for each row, and the proof covers all of them.
The answers match `sklearn.cluster.DBSCAN` in
[forty cases](tests/density.rt), with `None` for its `-1`. The library compares
squared distances with the squared radius, which must be at least `2.3e-308` and
finite. A fit takes quadratic time and little memory. It doesn't label new
rows.

## Selection

Wrap an estimator with [`Pipeline::new(estimator)`](pipelines/src/lib.rt).
`impute()` and `standardize()` are opt-in. Imputation runs first regardless
of call order. A `FittedPipeline` provides `predict(x)`, `transform(x)`,
`estimator()`, `imputer()` and `scaler()`. To inspect probabilities, pass
the transformed matrix to the underlying estimator's `predict_proba`.

The [learning::selection](model_selection/src/lib.rt) functions operate on the original
row order. A seed determines the permutation for reproducible comparisons.

| Call | Behavior |
| --- | --- |
| `train_test_split(rows, test_rows, seed)` | Create a shuffled `Split` with nonempty `train()` and `test()` index slices. |
| `FoldPlan::k_fold(rows, k)` | Form consecutive validation blocks, with the first blocks receiving any extra row. Requires two or more folds and at least one row per fold. |
| `FoldPlan::shuffled(rows, k, seed)` | Permute the row order before splitting. |
| `FoldPlan::stratified(labels, k, seed)` | Distribute each class as evenly as possible. Rare classes can be absent in a fold. |
| `FoldPlan::grouped(groups, k)` | Keep each `usize` group ID in a single validation fold. Requires at least `k` distinct IDs. Place the largest groups first in the least populated fold. Ties favor smaller group IDs, then smaller fold indices. |
| `plan.assignments()` | Return each original row's zero-based validation fold in a `Vec<usize>`. |
| `plan.rows()`, `plan.len()`, `plan.fold(i)` | Read the row count, fold count and zero-based split. |
| `cross_validate_classifier(estimator, x, y, plan)` | Fit once per fold. Record accuracy and out-of-fold class IDs. |
| `cross_validate_regressor(estimator, x, y, plan)` | Fit once per fold. Record mean squared error and out-of-fold predictions. |
| `search_classifier(candidates, x, y, plan)` | Choose the highest mean accuracy. |
| `search_regressor(candidates, x, y, plan)` | Choose the lowest mean squared error. |

`Validation` contains `scores` and `predictions`. `mean_score()` weights
folds equally. `SearchResult` contains `best_index`, `mean_scores` and the
refitted `model`. Search stops on error and resolves ties by input order.

### Mix kinds and nest searches

On `main`, a search can hold two kinds of estimator, and a whole search
can be scored on rows that it never saw. Both types are in
`learning::selection`.

| Type | Use |
| --- | --- |
| `OneOf::First(a)`, `OneOf::Second(b)` | One candidate list for two kinds. Nest it for a third, as in `OneOf<A, OneOf<B, C>>`. The fitted model is a `OneOf` too and [saves its kind](#persistence). |
| `Tuned::<S, _>::new(candidates, folds, seed)` | An estimator that searches by the score or loss `S` on its own training rows, then refits the winner on them. Its model is a `SearchResult`. |

`Tuned` deals its inner folds itself. They are stratified for classes and
shuffled for numbers. Cross-validating a `Tuned` estimator is nested
cross-validation: each outer fold runs its own search, and its test rows
take no part in it. So the outer score covers the choice as well as the fit.

Both work on a `Matrix` with the functions above and on a named table with
the ones in [`learning::mixed`](#mixed-columns). See the
[sales example](examples/choose_family.rt).

To search with your own estimator on another kind of table, implement
[`Refit`](model_selection/src/search.rt). `refit` fits and `answer`
predicts. Every `Classifier` and `Regressor` has it for matrices.

### Classifier scores

On `main` after 0.6.0, pass a score type from `learning::selection`.
The existing functions use `Accuracy`. `BalancedAccuracy` averages recall
over labels present in the actual rows of each fold or window. A label
that appears only in the predictions adds no term.

`MacroF1` averages F1 over the union of actual and predicted labels in
each fold or window. Every distinct `usize` label gets equal weight. Its
F1 is twice the number of correct predictions for that label divided by
the sum of its actual and predicted counts. A label seen on just one
side contributes zero. The result equals `macro_f1` from that split's
[`classification_report`](#metrics).

| Call with score type `S` | Result |
| --- | --- |
| `cross_validate_classifier_with::<S, _>(estimator, x, y, plan)` | Per-fold scores and predictions in original row order. |
| `search_classifier_with::<S, _>(candidates, x, y, plan)` | Maximize the mean fold score. |
| `backtest_classifier_with::<S, _>(estimator, x, y, plan)` | Per-window scores, held-out indices and their predictions. |
| `search_time_classifier_with::<S, _>(candidates, x, y, plan)` | Maximize the mean window score. |

Each fold or window has equal weight. Search rejects a nonfinite mean
with `Error::NonFinite` and refits the first winner on all supplied rows.
See the [worked example](docs/README.md#choose-a-classifier-score).

To supply a label score, implement [`ClassifierScore`](model_selection/src/scoring.rt).
`measure(actual, predicted)` receives only held-out labels and predictions.
Return `Error::LengthMismatch` for unequal lengths and `Error::Empty` for
two empty slices. All other pairs must produce a score. Define the
`ghost scored` relation that a successful result must satisfy. See the
[caller test](tests/validation.rt) for a complete implementation.

### Regression losses

On `main`, pass a loss type from `learning::selection`. `SquaredError`
gives the default mean squared error. `AbsoluteError` gives mean absolute
error in the target's units. See the [delivery example](docs/README.md#choose-a-regression-loss).

| Call with loss type `L` | Result |
| --- | --- |
| `cross_validate_regressor_with::<L, _>(estimator, x, y, plan)` | One loss per fold and predictions in original row order. |
| `search_regressor_with::<L, _>(candidates, x, y, plan)` | Minimize mean fold loss. |
| `backtest_regressor_with::<L, _>(estimator, x, y, plan)` | One loss per window, held-out indices and their predictions. |
| `search_time_regressor_with::<L, _>(candidates, x, y, plan)` | Minimize mean window loss. |

Each split has equal weight. Search stops on the first error, rejects
a nonfinite mean with `Error::NonFinite` and refits the first minimum
on all rows. For [named tables](#mixed-columns), import the two searches
from `learning::mixed` and call the validation methods on `MixedPipeline`.

To supply a loss, implement [`RegressorLoss`](model_selection/src/scoring.rt).
`measure(actual, predicted)` receives two `&[f64]` slices for one held-out
split and returns `Result<f64, Error>`. Success requires equal lengths.
Define `ghost scored` for the returned value and `ghost unscored` for the
error, using `None` on success. The [caller test](tests/regression_loss.rt)
uses root mean squared error to rank candidates by the mean of the
window RMSEs.

### Which columns matter

On `main`, `selection::classifier_importance` and
`selection::regressor_importance` shuffle one column at a time and see how
much worse a fitted model scores. They work with every model here, and with
your own that implement `ClassifierModel` or `RegressorModel`.

```rust
let found = regressor_importance::<SquaredError, _>(&model, &x, &y, 10, seed)?;
println!("{:?}", found.worse);
```

| Field of `Importance` | Meaning |
| --- | --- |
| `intact` | The score on the table as it is. |
| `shuffled` | For each column, the score after each of its shuffles. |
| `worse` | For each column, `intact` less the mean shuffled score. For a loss, the mean shuffled loss less `intact`. |

Pass rows that the model wasn't fitted on, or the numbers say what it
memorized. A value near zero means that the model does as well without the
column's order. Two columns that carry the same information can both look
unimportant, since the model reads the other one. Every column gets the same
shuffles, and the same seed gives the same result. No repeats returns
`Error::InvalidParameter`. The model is run once, and then once per column
and repeat.

The proof covers every table that the model sees, which score belongs to
which shuffle, the means, the differences and which error comes first. The
shuffles are not scikit-learn's, so single scores differ from its
`permutation_importance`. A [test](tests/importance.rt) compares 2,000
shuffles with the exact expected loss of a linear model.

### Time windows

`TimePlan::new(timestamps, k, horizon, gap, max_train)` accepts a
nondecreasing slice of ordered timestamps. It reserves the last
`k * horizon` distinct timestamps for consecutive validation windows.
Use at least two windows, a positive horizon and enough earlier timestamps
for the gap and at least one training observation.

All lengths count **distinct timestamps**. Ties stay together. `gap` skips
the most recent timestamps before each test window. `None` uses expanding
history and `Some(n)` caps it at the last `n > 0` eligible timestamps.
Inspect `rows()`, `len()` and `fold(i)` as for a fold plan.

On `main`, call [`plan.with_groups(&ids)`](examples/grouped_time.rt) with
one `usize` ID per input row. It returns the same `TimePlan` if each ID
stays on one side of every training and test endpoint in every window.
This includes both edges of the gap and the start of rolling history.
IDs can repeat on nonadjacent rows. A wrong length or a split group
returns `Error::InvalidSplit`. The check never moves timestamps or drops
rows. A whole test group can enter training in a later window once its
labels are available.

On `main`, [`TimePlan::grouped(&times, &ids, k, horizon, gap, max_train, max_shift)`](examples/grouped_time.rt)
tries the fixed schedule first. If it splits a group, the planner moves
all windows together to the latest feasible prefix. `max_shift` limits
how many **rows** may be left at the end. The horizon, gap and training
cap still count distinct timestamps. The prefix boundary must also keep
each timestamp and group intact, even for IDs repeated far apart.

Pass exactly the first `plan.rows()` rows of features and targets to
backtesting or search. The remainder can be empty. To require a separate
holdout and plan the inner windows together, use `grouped_evaluation` below.
A zero shift gives the same schedule or error as `new` followed by
`with_groups`. A length mismatch, unsorted timestamps anywhere in the
input, invalid window settings or no feasible prefix returns
`Error::InvalidSplit`. Use a narrow shift limit on large tables because
each candidate prefix can require a new plan and group checks.

On `main`, reserve a final holdout before search with
[`TimePlan::grouped_holdout(&times, &ids, earliest, latest)`](examples/grouped_time.rt).
It returns the largest **row index** `cut` in the inclusive range such that
no timestamp or ID occurs on both sides. Supply nondecreasing timestamps,
one `usize` ID per row and `0 < earliest <= latest < times.len()`.
Invalid inputs and ranges with no legal cut return `Error::InvalidSplit`.
The search checks candidate timestamp boundaries backwards, rebuilding
the set of earlier IDs at each one. Keep the range narrow on large tables.

Use only rows `[..cut]` for validation, model selection and refitting.
Reserve `[cut..]` for final scoring. Check the development windows
separately with `with_groups`. A legal holdout does not guarantee that
the requested inner windows fit.

On `main`, [`TimePlan::grouped_evaluation(&times, &ids, k, horizon, gap, max_train, earliest, latest)`](examples/grouped_time.rt)
returns `(plan, outer)` for the latest cut that satisfies **both** the
holdout and inner window constraints. The inclusive bounds are row
indices with `0 < earliest <= latest < times.len()`. The horizon, gap and
training cap apply to inner windows only. Invalid inputs and ranges
without a compatible schedule return `Error::InvalidSplit`.

- `outer.train()` contains rows `0..plan.rows()` in order. Select these
  rows from your matrix or table and pass only `&y[..plan.rows()]` to
  search. Search refits the winner on this entire development set.
- `outer.test()` contains every remaining row in order. Select these
  rows for prediction and compare with `&y[plan.rows()..]` after refitting.
  There is always at least one outer test row.

The [mixed classification test](tests/grouped_evaluation.rt) checks that
changing only the outer labels leaves the selected candidate, validation
scores and saved model bytes unchanged.

| Call in `learning::selection` | Behavior |
| --- | --- |
| `backtest_classifier(estimator, x, y, plan)` | Fit on the past and score accuracy per window. |
| `backtest_regressor(estimator, x, y, plan)` | Fit on the past and score mean squared error per window. |
| `search_time_classifier(candidates, x, y, plan)` | Maximize mean window accuracy and refit on all supplied rows. |
| `search_time_regressor(candidates, x, y, plan)` | Minimize mean window squared error and refit on all supplied rows. |

`TimeValidation` contains `scores`, `indices` and `predictions`. Pair
`indices[i]` with `predictions[i]`. Only validation rows appear.
`mean_score()` gives each window equal weight. Search functions
return `SearchResult`. On `main`, import the search functions from
[`learning::mixed`](#mixed-columns) to use a named table with the same
plan. See the [forecast example](examples/forecast.rt).

## Metrics

[learning::metrics](scores/src/lib.rt) takes observed values first, then
predictions or scores. Both inputs must have the same nonzero length.

- `accuracy`, `confusion_matrix` and `classification_report` accept class IDs.
  The matrix uses sorted labels and `counts[actual][predicted]`. The report
  provides per-class support and scores plus unweighted macro averages.
- `balanced_accuracy(actual, predicted)` averages recall over the labels in
  `actual`. A label that appears only in `predicted` still counts as a wrong
  prediction but adds no class to this average. The report's `macro_recall`
  includes that extra class with zero recall. For four rows of class 7
  and one of class 9, guessing 7 every time gives 80% accuracy and 50%
  balanced accuracy.
- `precision`, `recall` and `f1_score` take the positive label as the third
  argument. Undefined ratios return zero.
- `roc_auc_score` and `log_loss` require two actual classes. The larger label
  is positive. Equal scores receive half credit for AUC. Log loss validates
  probabilities in `[0, 1]` and clips the endpoints at machine epsilon.
- On `main`, `brier_score(actual, probabilities)` is the mean squared distance
  from one for the larger label and from zero for the smaller.
- On `main`, `best_cutoff(actual, probabilities, goal)` tries every probability
  as the cutoff for `Goal::Accuracy`, `Goal::BalancedAccuracy` or `Goal::F1`.
  Rows at or above the cutoff count as positive. It's proved that no other
  probability scores higher and that every larger one scores lower.
- On `main`, `reliability(actual, probabilities, bins)` counts the rows and
  positives in equal ranges of probability and gives each range's mean
  probability. A range includes its lower edge, and the last includes one.
- On `main`, `two_labels(actual, scores)` checks both inputs and returns the
  two labels, the smaller first.
- `mean_absolute_error`, `mean_squared_error`, `root_mean_squared_error`
  and `r2_score` accept numeric targets. R² requires at least two rows.
  Constant targets score 1 for exact predictions and 0 otherwise.

## Persistence

Import [learning::persistence::Snapshot](wire/src/lib.rt). Use
`model.to_bytes()` for a `Vec<u8>` and `ModelType::from_bytes(&bytes)`
to restore the same fitted type. `input_width()` counts original input
columns. For a mixed pipeline, use `schema().width()` for the number of
features after encoding.

| Fitted type | Tag | Contents |
| --- | --- | --- |
| `RidgeModel`, `LogisticModel` | `RML1` | Coefficients, intercept and logistic class IDs. Solver history is omitted. |
| [`MultinomialNBCounts`](#count-in-batches) | `RNC1` | Classes, how many rows each has, and smoothed feature counts. Carries on where it stopped. |
| [`SgdRegressor`, `SgdClassifier`](#one-row-at-a-time) | `RSR1`, `RSL1` | Settings, weights, step number and draws. Carries on where it stopped. |
| [`KMeansBatches`](#move-the-centers-with-each-batch) | `RKB1` | Centers and counts. Carries on where it stopped. |
| `FittedPipeline<M>` | `RMP1` | Numeric transforms and a nested snapshot of `M`. |
| [`FittedMixed<M>`](mixed_tables/src/saved.rt) | `RMC1` | Names, column order, string vocabularies, unknown handling, numeric transforms and estimator. |
| [`OneOf<A, B>`](pipelines/src/families.rt) | `RMO1` | Which kind it is, then a nested snapshot of that model. |
| [`SingleInputs<M>`](pipelines/src/single.rt) | `RMF1` | A nested snapshot of `M`. |
| [`ClassificationTree`, `RegressionTree`](tree_models/src/saved.rt) | `RMT1` | Breadth-first nodes, feature importances, split thresholds and leaf values or class probabilities. |
| [`ClassificationForest`, `RegressionForest`](tree_models/src/saved.rt) | `RFC1`, `RFR1` | Trees in prediction order. Importances are recomputed on load. |
| [`GradientBoostingModel`](tree_models/src/saved_boosting.rt) | `RGB1` | First score, rate and trees. |
| [`BoostedClassifier`](tree_models/src/saved_boosting.rt) | `RBC1` | Both labels, then the `RGB1` bytes. Watched losses are left out. |
| [`Pca`](reductions/src/saved.rt) | `RPC1` | Column means, directions, the variance along each and the total variance. |
| [`FittedProjection<M>`](projections/src/lib.rt) | `RMR1` | A `Pca`, then a nested snapshot of `M`. |
| [`Sigmoid`](calibration/src/saved.rt) | `RSC1` | Both labels, the intercept, the slope and the cutoff. Solver history is omitted. |
| [`KMeansModel`](cluster_models/src/saved.rt) | `RKM1` | Centers, training assignments, inertia, iteration count and convergence. |
| [`NearestNeighbors`, `KNeighborsClassifierModel`, `KNeighborsRegressorModel`](neighbor_models/src/saved.rt) | `RNS1`, `RNC1`, `RNR1` | **Training rows in order**, neighbor count, weights and any supervised targets. |

The original `save_ridge`, `load_ridge`, `save_logistic` and `load_logistic`
functions still write and read `RML1` linear pipelines including fitted
steps. Use those loaders for those files. A bare linear estimator rejects
files that require preprocessing. Use the typed `FittedPipeline` loader for
new `RMP1` files. All readers check type, format version, shapes, lengths
and finite parameters. See [mixed model file I/O](examples/forest.rt).

`Snapshot` states when `from_bytes` is sure to accept what `to_bytes`
wrote and give the same model back:

| Fitted type | Loads again |
| --- | --- |
| Linear, clustering and neighbor models, `Pca`, calibration curves | Always. Solver history isn't stored. |
| `FittedPipeline<M>` | When `M` does and each step has as many columns as the estimator. |
| `FittedMixed<M>` | When `M` does and the estimator takes the width that the schema lays out. |
| `FittedProjection<M>` | When `M` does and takes one column per direction. |
| `OneOf<A, B>`, `SingleInputs<M>` | When the model it holds does. |
| Trees and forests | When each tree passes the loader's own checks: rising classes, finite numbers, shares that sum to one within rounding, and splits that leave every leaf reachable. |

It isn't proved that every fit meets the conditions for pipelines, trees
and forests. [Reload tests](tests/tree_snapshots.rt) cover fitted ones.

`StandardScaler::from_parts` and `MeanImputer::from_parts` refuse missing
and infinite numbers with `InvalidModel`.

On `main`, `keeps_rows()` is true for a file that holds training rows, so
handing it out hands out the data. Neighbor models say so inside a pipeline
too. A clustering file holds the cluster of each training row but not the
row. A type of yours that doesn't define it counts as true.

Files that 0.6.0 wrote [load on `main`](tests/releases.rt), predict the same
bits and save the same bytes. The test covers each model kind.

### Record how a model was trained

On `main`, `learning::manifest::Manifest` is a second file beside the model.
The [example](examples/manifest.rt) checks later that the data is the same
and that a rerun gives the very same model file.

| Call | Meaning |
| --- | --- |
| `Manifest::new(&model, train, test)` | Record the SHA-256 of the model's file, whether that file keeps training rows, and the row numbers. |
| `note(name, value)` | Add one text, such as a seed, a setting, a data digest or a version. An empty or repeated name is `InvalidParameter`. |
| `get(name)`, `names()`, `train()`, `test()`, `model()`, `keeps_rows()` | Read it back. |
| `describes(&file)` | Whether this is the model file that the manifest was made for. |
| `to_bytes()`, `from_bytes(&bytes)` | Save and load, tag `RTM1`. A file that isn't whole is `InvalidModel`. |
| `matrix_digest(&x)`, `labels_digest(&y)`, `numbers_digest(&values)` | SHA-256 of the numbers as eight bytes each, lowest first. A matrix starts with its rows and columns. |
| `sha256(&bytes)`, `Sha256::new()`, `update`, `finish` | SHA-256 of any bytes, whole or in parts. |
| `hex(&digest)` | The digest as `sha256sum` prints it. |

The manifest doesn't look up versions or settings for you, and it isn't
signed. Whoever can change both files can make them agree.

It's proved that the digest is SHA-256 as FIPS 180-4 defines it, however the
bytes are split, and that a saved manifest loads as the same manifest. The
standard ends at 2^61 bytes.

### Score a batch from linear model bytes

On `main`, use the [linear reload example](examples/linear_reload.rt)
when you have one batch and a bare `RML1` file. Import the model types
from `learning::linear`. Both calls return `Result<Vec<f64>, Error>`
with one value per input row in order.

| Call | Output |
| --- | --- |
| `RidgeModel::predict_from_bytes(&bytes, &x)` | Linear predictions using the stored intercept and coefficients. |
| `LogisticModel::predict_proba_from_bytes(&bytes, &x)` | Probability of the larger stored class ID. |

Each call decodes the whole model before checking the matrix.
Wrong model types, invalid lengths, nonfinite parameters, trailing bytes
and files requiring transforms return `InvalidModel`. A wrong feature
count returns `FeatureMismatch`. Nonfinite inputs or linear scores
return `NonFinite`. A matching zero-row batch returns an empty vector.
For repeated batches, use `from_bytes` once and keep the loaded model.

### Query saved clusters and neighbors

On `main`, use the [delivery example](examples/distance_reload.rt) to
score a single batch without fitting again. Supply snapshot bytes and
a matrix of query rows with the original feature order and units.

| Call | Snapshot | Result per query row |
| --- | --- | --- |
| `cluster::KMeansModel::predict_from_bytes(&bytes, &x)` | `RKM1` | Zero-based nearest center ID. The first center wins a tie. |
| `neighbors::NearestNeighbors::kneighbors_from_bytes(&bytes, &x)` | `RNS1` | The saved number of nearest rows with indices and distances. Earlier training rows win ties. |
| `neighbors::KNeighborsRegressorModel::predict_from_bytes(&bytes, &x)` | `RNR1` | The neighbor estimate using the saved training targets and weighting policy. |

The model is decoded before checking feature width or values. Malformed
or wrong-type files give `InvalidModel`, a wrong width gives
`FeatureMismatch` and nonfinite query values give `NonFinite`. Valid
zero-row batches return empty vectors. For repeated batches, call
`from_bytes` once and reuse the model. **Neighbor files contain the
training rows.** Regression files also contain the original targets.

## Errors

Fallible operations return `Result<_, learning::Error>`. Matrix and data
errors include `Shape`, `Empty`, `NonFinite`, `LengthMismatch`,
`FeatureMismatch`, `MissingColumn` and `UnknownCategory`. Training and
evaluation can return `InvalidParameter`, `InvalidLabel`, `Singular` or
`InvalidSplit`. If the eigensolver reaches its iteration limit, PCA returns
`NoConvergence`. Invalid model snapshots return `InvalidModel`.
