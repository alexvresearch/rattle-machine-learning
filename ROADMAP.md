# Roadmap

The library focuses on classical machine learning over dense data. The
[scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
is a reference for coverage. The Rattle interface uses typed configurations
and separately fitted models.

## Available

| Workflow | What works today | Current limit |
| --- | --- | --- |
| [Features](API.md#mixed-columns) | Numeric imputation and scaling, named columns and one-hot vocabularies learned inside each split. On `main`, a fitted encoder also returns [sparse one-hot rows](API.md#sparse-one-hot-rows) and expands them on demand. | Mixed pipelines still expand each string column into a dense matrix. |
| [Classification and regression](API.md#estimators) | Ridge, binary and [one-vs-rest logistic regression](docs/README.md#fit-one-logistic-model-per-class), exact neighbors, decision trees, seeded random forests and [squared-error boosting](API.md#gradient-boosting) | Logistic regression supports [class weights and balanced accuracy](docs/README.md#when-one-class-is-rare). Multinomial regression is unavailable. |
| [Fewer columns](API.md#fewer-columns) | Principal component analysis with variances, ratios and the way back | Dense data only. Not a pipeline step yet. |
| [Clustering](API.md#clustering) | K-means with farthest-first, explicit or repeated greedy k-means++ starts, inertia and silhouette scoring | Dense Euclidean data only. |
| [Validation](API.md#selection) | Ordered, shuffled, stratified and grouped folds, forward-only evaluation with expanding or rolling windows | Groups and time are separate constraints. |
| [Model selection](API.md#time-windows) | Accuracy, [balanced accuracy or custom classifier scores](API.md#classifier-scores), mean squared error for regression and candidate refitting | Search uses same-type candidates. [Named tables](docs/README.md#search-a-named-table) support fold search on `main`. Time-window search takes matrices. |
| [Persistence](API.md#persistence) | Linear, tree, forest, neighbor and clustering models, fitted numeric and mixed pipelines | Inference snapshots omit training recipes. Neighbor files include training data. |
| [Integration](docs/README.md#use-all-three-libraries) | Optional CSV input, parallel evaluation and per-tree parallel training | Core fits run sequentially. Use the optional Parallel workflow for multiple workers. |

## Next

1. Carry sparse one-hot rows through mixed pipelines and estimator fits
   without allocating a dense matrix for every training fold.
2. Extend time-window search to named tables and add caller-provided regression scores.
   Support combining group boundaries with chronological windows.
3. Measure forest fitting and batch prediction on native x86-64 hardware
   and real datasets. Compare parallel fits under matched CPU budgets.
   The [serial comparison](benches/forests.md) uses synthetic data and
   translated Linux x86-64.

## Later

- Probability calibration and out-of-bag estimates for forests.
- Indexed neighbor search and incremental training.
- Prove that files from fitted models load again. That has
  [runtime tests only](CONTRIBUTING.md#proof-coverage).

See [project history](docs/history.md) for completed work.
