# Roadmap

The library focuses on classical machine learning over dense data. The
[scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
is a reference for coverage. The Rattle interface uses typed configurations
and separately fitted models.

## Available

| Workflow | What works today | Current limit |
| --- | --- | --- |
| [Features](API.md#mixed-columns) | Numeric imputation and scaling, named columns and one-hot vocabularies learned inside each split | A dense indicator matrix can be expensive for high-cardinality data. |
| [Classification and regression](API.md#estimators) | Ridge, binary logistic regression, exact neighbors, decision trees and seeded random forests | Logistic regression requires two labels. Forests, trees and neighbors support multiple classes. |
| [Clustering](API.md#clustering) | K-means with farthest-first, explicit or repeated greedy k-means++ starts, inertia and silhouette scoring | Dense Euclidean data only. |
| [Validation](API.md#selection) | Ordered, shuffled, stratified and grouped folds, forward-only evaluation with expanding or rolling windows | Groups and time are separate constraints. |
| [Model selection](API.md#time-windows) | Accuracy or mean squared error, predictions with row indices and candidate refitting | Automated search uses numeric matrices and same-type candidates. |
| [Persistence](API.md#persistence) | Linear, tree, forest, neighbor and clustering models, fitted numeric and mixed pipelines | Inference snapshots omit training recipes. Neighbor files include training data. |
| [Integration](docs/README.md#use-all-three-libraries) | Optional CSV input, parallel evaluation and per-tree parallel training | Core fits run sequentially. Use the optional Parallel workflow for multiple workers. |

## Next

1. Add sparse feature storage and support high-cardinality one-hot inputs
   without allocating a dense matrix for every training fold.
2. Extend candidate search to named tables and caller-provided scores.
   Support combining group boundaries with chronological windows.
3. Add multiclass linear classification and metrics for class imbalance.
4. Measure forest fitting and batch prediction on native x86-64 hardware
   and real datasets. Compare parallel fits under matched CPU budgets.
   The [serial comparison](benches/forests.md) uses synthetic data and
   translated Linux x86-64.

## Later

- Probability calibration, class weights and out-of-bag estimates for forests.
- Dimensionality reduction, indexed neighbor search and incremental training.
- Prove more of what still has [runtime tests only](CONTRIBUTING.md#proof-coverage),
  starting with the starting rows of k-means and loading saved models.

See [project history](docs/history.md) for completed work.
