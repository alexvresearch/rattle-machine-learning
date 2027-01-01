# Contributing

Build with a Docker engine that supports Linux x86-64 with AVX2.
The [runner](run) streams sources to a pinned compiler container and
does not require a shared host directory.

To check with your own build of the compiler instead of the pinned image,
set [`RATTLE_SOURCE`](docs/install.md#use-a-compiler-that-you-built).

| Command | Check |
| --- | --- |
| `./run tests/validation.rt` | Run a single suite |
| `./run test` | Run every test program |
| `./run test-optimized` | The same programs built with `-O3`. On Apple silicon `tests/calls_0_6.rt` fails, because Rosetta compares wrongly after a square root |
| `./run prove` | Build the library and check the AnTT proofs |
| `./run check` | Run the suites, all standalone examples and the proof build |
| `./run workflow` | Run the optional CSV, parallel fitting and file round trip |
| `sh examples/integrations/run.sh forecast` | Check time splits, shuffled counts and scoring in a fresh process |
| `sh examples/integrations/run.sh scoring` | Check that CSV and in-memory DataFrame batches give the same predictions |
| `./run benchmark --smoke` | Check the original four workloads against scikit-learn |
| `./run benchmark --workflows --smoke` | Check both forests, a mixed pipeline, rolling predictions and a tree snapshot |
| `./run benchmark --workflows --smoke --skewed` | Repeat with tied features and a frequent category |
| `./run benchmark --forests --smoke` | Compare forest snapshots and predictions with the [baseline revision](benches/forests.md) and score against scikit-learn |
| `./run benchmark --seeding --smoke` | Check initialization, assignments and inertia against scikit-learn |

## Change a model

1. Add a small failing case under [tests](tests) that exercises the public
   estimator. Include an independent calculation or an explicit expected result.
2. Cover invalid dimensions, missing or non-finite inputs and deterministic
   tie handling where applicable. Check empty prediction batches.
3. Keep fitted state separate from the estimator configuration. When a
   transform learns data-dependent parameters, change held-out values in
   a test and verify the training state stays fixed.
4. Update [the API reference](API.md) and run `./run check`. Include the
   command and its result in a pull request. For performance changes,
   choose the relevant [benchmark](benches/README.md) and compare both
   revisions with other CPU-intensive work idle.

## Proof coverage

The library is plain Rattle, and `./run prove` checks every crate, [a small consumer](tests/consumer/src/lib.rt) and the
public [learning target](BUILD.bazel). When a call meets the function's
requirements, the library is proved to stay inside its slices, not to overflow
an integer and not to panic. `Matrix::row(i)` requires `i < rows()`. Functions
that fit or predict with your own estimator can panic if it does.

`holdout`, `counting`, `numeric`, `tables`, `scaling`, `column_stats`, `newton_steps`,
`wire`, `digests`, `manifests`, `scores`, `column_choice`, `joint_models`,
`calibration`, `discriminants`, `cluster_models`, `neighbor_models`, `reductions`, `projections`, `draws`,
`linear_models`, `pipelines`, `elastic_net`, `model_selection`, `early_stopping`, `tree_models`
and `mixed_tables` use `#![total]` to check termination. The [holdout crate](holdout/src/lib.rt) covers fold positions.

| Function | What its contract covers |
| --- | --- |
| `train_index` | Map a training position past the excluded interval. Check bounds, exclusion and the invalid-input sentinel. |
| `fold_bounds` | Specify the endpoints of each balanced validation block, including the first and last boundaries, nonempty valid blocks and invalid requests. |
| `fold_for_row` | Map a valid position to a fold whose endpoints contain it, and use a sentinel for invalid inputs. |
| `split_rows` | Return exactly the rows of the interval, and exactly the others in order. |

The [tree models](tree_models/src/lib.rt) check termination for prediction,
forest assembly and snapshot loading. While checking a saved tree, visiting a
split puts more work on the stack. The [measure](tree_models/proofs/Invariants.antt)
counts each pending visit according to how far its node is from the end.
Both children come later, so the total drops even after adding the steps
that restore the path.

The training proof covers sampling, feature selection, tree growth,
forests and boosting. For each unprocessed range of n rows, the
[proof](tree_models/proofs/Lib.antt) allows at most 2n − 1 more nodes.
A leaf removes the range. A split replaces it with two nonempty ranges
whose combined allowance is one smaller. This also covers unbalanced
trees. Generic target methods must terminate.

The [counting crate](counting/src/lib.rt) covers labels and row plans.

| Function | What its contract covers |
| --- | --- |
| `agreements`, `class_counts` | Equal the counts defined over the two label columns. |
| `distinct`, `encode` | Return the labels in strictly ascending order. Each code leads back to its value. |
| `confusion` | Every cell equals the number of rows with its actual and predicted label. |
| `in_order`, `shuffle`, `holdout_rows` | Shuffle by one exact sequence of swaps. Put each row on exactly one side. |
| `members` | Return exactly the rows of a group fold, and exactly the others. |
| `gather` | Copy exactly the requested rows of a table. |

The [numeric crate](numeric/src/lib.rt) covers prediction and transforms.

| Function | What its contract covers |
| --- | --- |
| `lookup` | Return the leaf at the end of the path that the thresholds select. |
| `largest`, `nearest` | Return the first best position. |
| `squared`, `linear` | Equal a left-to-right sum of squared differences or products. |
| `fill`, `standardize`, `restore` | Give each cell from its value and its column's statistics. |

The [tables crate](tables/src/lib.rt) keeps exactly height times width cells
in a matrix. `row`, `select` and `hstack` return the right cells. `validate`
accepts only finite cells. [Sparse rows](tables/src/sparse.rt) store finite
values in strictly increasing feature order. Each [loop measure](tables/proofs/Invariants.antt)
counts the cells, rows or indices left to visit.

The [scaling crate](scaling/src/lib.rt) specifies the learned means, scales
and categories and every cell of a transform. Means and scales are finite
and scales are positive. Sparse one-hot rows preserve input length and
identify the fitted column or an unseen label. Dense transforms and `expand`
put a one in the selected column and zeros elsewhere. A `None` row is all
zeros. For [polynomial features](scaling/src/products.rt), the
[loop measures](scaling/proofs/Invariants.antt) count remaining degrees,
terms, candidate columns and factors. The number of terms can grow as
the number of remaining degrees falls.

The [column scans](column_stats/proofs/Invariants.antt) and [Newton vector
operations](newton_steps/proofs/Invariants.antt) count the elements left.
Conjugate gradients, line search and Newton descent count remaining steps.
The termination proof for `descend` assumes that all six `Objective` methods
terminate. The [built-in objectives](joint_models/proofs/Invariants.antt)
prove termination for softmax and margin training, including the six
methods on each implementation. Custom objectives need their own guarantees.
Exhausting the step budget can leave the gradient outside the requested
tolerance.

The [wire format](wire/proofs/Invariants.antt), [digests](digests/proofs/Invariants.antt)
and [manifests](manifests/proofs/Invariants.antt) cover in-memory model
data. `Manifest::new` calls `to_bytes` and `keeps_rows`. Its generic proof
assumes all four `Snapshot` methods terminate, including `input_width`
and `from_bytes`. Concrete model implementations need separate termination proofs.

The [scores crate](scores/proofs/Invariants.antt) proves termination for
classification, regression and ranking metrics, including ties.
[Column selection](column_choice/proofs/Invariants.antt) terminates when
it ranks columns and when it copies the selected values into a new table.

The [neighbor index](neighbor_models/proofs/Invariants.antt) can split one
pending range into two. A range of `n` rows accounts for `2n − 1` units
of remaining work. Splitting it reduces the total by one even as the stack
grows. Finishing a leaf removes its whole contribution.

The [mixed table crate](mixed_tables/src/lib.rt) checks termination for
tables, schema fitting, dense and sparse encoding, snapshots, prediction,
cross-validation, backtesting and search. Its [loop
measures](mixed_tables/proofs/Invariants.antt) count the columns, rows,
labels or fields left. Sparse ridge and logistic pipelines need no further
assumption. The generic proofs assume that every method on each trait
bound terminates. This includes methods on estimators, models, candidates,
`ClassifierScore` and `RegressorLoss`. Dense ridge, logistic regression and
one-vs-rest fitting also have termination proofs with the development
[Linear Algebra dependency](docs/install.md#add-the-library-to-a-rattle-project).

[Model selection](model_selection/src/lib.rt) checks termination for row
splits, label selection, shuffled, stratified and grouped folds, time windows,
scoring, cross-validation, backtesting, search, refitting, `Tuned` and
permutation importance. The [loop measures](model_selection/proofs/Invariants.antt)
count down the remaining work. For example, each successful search step
adds one score to the list of candidates already evaluated. Permutation
importance uses `Draws::next` and a bounded shuffle for each repeat.

The generic proofs assume that all methods on each trait bound terminate.
This includes timestamp comparisons, sample selection, estimation,
prediction, scoring and refitting. A concrete estimator or callback needs
its own termination proof.

[Early stopping](early_stopping/src/lib.rt) checks termination for
construction, split preparation and fitting. Watched boosting has a
finite round limit even if its validation loss keeps improving.

[Elastic net](elastic_net/src/lib.rt) counts down the steps left in
coordinate descent. Termination does not guarantee convergence before the
iteration limit. For a [pipeline](pipelines/src/lib.rt), the methods on its
estimator and model bounds must terminate.

[Draws](draws/src/lib.rt) proves termination for initialization, the next
number and index sampling for every nonzero bound. The [proof](draws/proofs/Lib.antt)
counts the steps to state zero modulo 2⁶⁴. From zero the next output is
16,294,208,416,658,607,535, above every rejection threshold. An index draw
therefore finishes within 2⁶⁴ draws. This bound says little about typical cost.

The [clustering crate](cluster_models/src/lib.rt) checks termination for
`KMeans::fit_from`, farthest-first seeding, Lloyd iterations, prediction,
batch updates, snapshots, silhouette scoring and DBSCAN. Each DBSCAN stack
push labels a previously unlabelled row. Each pop therefore reduces the
sum of pending and unlabelled rows over a full loop iteration.
`KMeans::fit` proves termination with both default k-means++ and
farthest-first seeding. The proof bounds the number of starts, centers
and candidate trials. Each weighted selection scans finite slices and
every index draw terminates. The iteration limit still allows a fit
to finish before convergence.

The [linear models](linear_models/src/lib.rt) prove termination for
dense and sparse fitting, prediction, snapshots, naive Bayes and online
updates. Ridge and logistic regression use the triangular solver in the
[pinned revision](https://github.com/alexvresearch/rattle-linear-algebra/commit/eb08d564bb985d5bd4e84614e75591936527bed7).
Logistic regression bounds the remaining Newton steps. A fit can still
reach the iteration limit before convergence. One-vs-rest fitting also
counts down the classes remaining.

The [PCA crate](reductions/src/lib.rt) proves termination for fitting,
transforms, inverse transforms and snapshots. This covers building the
scatter matrix, extracting the principal axes and choosing their signs.
For [projected estimators](projections/src/lib.rt), the methods on the
underlying estimator and model bounds must also terminate.

Every public function of the other crates has a contract too. Some get theirs
from the trait that they implement.

| Crate | What its contracts cover |
| --- | --- |
| [draws](draws/src/lib.rt) | Each number is the one that SplitMix64 gives for the seed. |
| [scores](scores/src/lib.rt) | Every metric equals its formula. Balanced accuracy includes only labels observed in the actual rows. ROC AUC is the share of pairs that the positives win, where a tie counts half. |
| [linear_models](linear_models/src/lib.rt) | Ridge coefficients are what the stated Givens rotations and back substitution give. Logistic loss and its gradient use the stated fixed or fold-specific weights. Convergence means every gradient component is within the tolerance. Predictions and probabilities follow from the coefficients. |
| [Sparse fits](linear_models/src/iterative.rt) | Ridge and logistic weights are what the stated Newton steps, conjugate gradients and line search give on the stored cells. A fit that reports it settled has every gradient component within its limit. Predictions sum the stored cells of each row. Every row of a mixed table has the fields that the schema states, without zeros. Runtime tests compare the fits with the dense solvers. |
| [Gaussian naive Bayes](linear_models/src/gaussian.rt) | Each class uses its observed frequency, feature means and centered population variances with an absolute floor. Successful joint log scores are finite. Predictions take the first maximum in ascending label order. |
| [Multinomial naive Bayes](linear_models/src/bayes.rt) | Each class uses its observed training frequency and smoothed feature counts. Joint log scores use those fitted parameters. Predictions take the first maximum in ascending label order. |
| [One-vs-rest logistic regression](linear_models/src/multiclass.rt) | Each distinct label gets a binary fit with the training width. Predictions use the first largest linear score in ascending label order. The probability matrix uses that same order and the stated normalization. Reloading checks the label order, the component labels and the common width. |
| [reductions](reductions/src/lib.rt) | Directions are the eigenvectors that the stated rotations give for the centered table, largest variance first, with their signs fixed. Transforms are the stated sums. How near a direction is to the exact one only has runtime tests. |
| [neighbor_models](neighbor_models/src/lib.rt) | The neighbors are the k nearest rows, and ties go to the earlier row. Classes, probabilities and means follow from their weights. |
| [cluster_models](cluster_models/src/lib.rt) | The centers come from the reported number of Lloyd steps. The starting rows are the ones that greedy k-means++ or farthest-first picks. Each row has the first of its nearest centers. Inertia is the sum of the squared distances. The silhouette score equals its formula. |
| [tree_models](tree_models/src/lib.rt) | Each split is the best one among the columns that were tried. Leaves hold the class shares or the mean of their rows. Forests combine their trees as stated. Each out-of-bag vote gives the value or label of the reached leaf exactly for rows absent from that tree’s draws. |
| [Gradient boosting](tree_models/src/boosting.rt) | Every tree fits the residuals from earlier rounds. Training and prediction update the running value in tree order with binary64 arithmetic. Errors identify a failed input check or a nonfinite step after successful earlier rounds. The contract makes no claim about loss reduction, convergence or prediction quality. |
| [model_selection](model_selection/src/lib.rt) | Each row is tested once over all folds. Stratified folds differ by at most one row per class. Groups stay whole. The largest is placed first, and each goes to the smallest fold so far. Time windows train only on earlier periods. `with_groups` accepts exactly the matching-length ID columns that keep every group intact at all training and test endpoints. `grouped_holdout` finds the latest allowed row that starts a timestamp without cutting any group. It rejects invalid inputs and infeasible ranges. `grouped` finds the longest permitted prefix with a group-safe schedule and an intact final boundary, or rejects every candidate. Its windows follow the same horizon, gap and history rules as `new`. `grouped_evaluation` requires a nonempty holdout. Its two index lists cover the exact prefix and suffix in order, and every development index precedes every holdout index. Predictions use training rows from the corresponding split. Classifier scores and regression losses satisfy the chosen relation on held-out targets and predictions. Search returns the first best candidate and refits it on all supplied rows. |
| [pipelines](pipelines/src/lib.rt), [mixed_tables](mixed_tables/src/lib.rt) | Each fold or time window learns numeric statistics and category vocabularies from its training rows alone. Search scores each such fit on the held-out rows and refits the winning schema and estimator on all rows. Every cell of a transformed table is stated. Sparse export specifies each field’s absolute feature position, value or absence and checks that indices fit the schema. Sparse linear scoring specifies accumulation from the intercept in input order, with positive scores selecting the higher binary class. Column names are all different. `check_target_absent` rejects exactly a listed name. `check_input` accepts exactly the training names in order with matching numeric and categorical kinds. |
| [Cluster snapshots](cluster_models/src/saved.rt) and [neighbor snapshots](neighbor_models/src/saved.rt) | A loaded k-means model has the parsed centers, assignments, iteration count, convergence flag and inertia. Loaded neighbor search and regression models preserve the parsed training rows in order and the neighbor count. Regression also preserves the targets and weights. Batch results follow these decoded states. Model errors precede query errors. |
| [Bare linear snapshots](linear_models/src/saved.rt) | Successful loads match the parsed intercept and ordered coefficients. A binary classifier also has exactly the parsed class IDs and no solver history. The batch helpers give the linear score or its sigmoid for each row. Snapshot errors precede matrix and scoring errors. |
| [wire](wire/src/lib.rt) and saved models | The exact bytes that are written. A file that loads is a model that saves as the same bytes. `Snapshot::whole` names the models whose bytes are sure to load as the same model. It holds for every linear, clustering and neighbor model. A pipeline also needs its steps and estimator to agree on the number of columns. For trees and forests it lists what the loader checks. |

The contracts name the exact 64-bit floating-point operations and their
order. They make no claim about the distance to a real-number result.

Contracts also say when a call fails. A function that returns a `Result`
states the first error that its checks meet, in order, and returns `Ok` only
when none of them do. For a saved model, that is what each byte has to be.
Functions that take your own estimator pass on the errors that its `refuses`
clause allows. If your type doesn't define one, any error is allowed.

These have runtime tests only:

- That a logistic fit converges on ordinary data, and how close a rounded
  solution is to the exact one.
- How good a clustering is. The contracts say which rows k-means starts from
  and that it keeps the first start with the lowest inertia, not that no
  better clustering exists.
- That every fitted tree, forest or pipeline meets the
  [conditions for loading again](API.md#persistence). The contracts prove
  that a model which meets them does load as the same model.
- That every fit, transform or load finishes. The termination proofs above
  cover only the named crates.

Example, test and benchmark programs compile with `--unproved`. See
the [split tests](tests/split.rt), [time and group tests](tests/time.rt),
[mixed backtests](tests/mixed_time.rt), named table searches over
[folds](tests/mixed_search.rt) and [time windows](tests/mixed_time_search.rt),
[caller-defined scores](tests/validation.rt), [regression losses](tests/regression_loss.rt)
and the
[worker-count checks](examples/integrations/train.rt).

