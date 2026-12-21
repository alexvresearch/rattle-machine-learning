# Roadmap

The library focuses on classical machine learning over dense data. The
[scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
is a reference for coverage. The Rattle interface uses typed configurations
and separately fitted models.

## Available

| Workflow | What works today | Current limit |
| --- | --- | --- |
| [Features](API.md#features) | Dense matrices, mean imputation, one-hot encoding, standard scaling | Category fitting is a manual step. |
| [Classification and regression](API.md#estimators) | Linear and logistic models, decision trees, exact nearest neighbors | Logistic regression requires two labels. Trees and neighbors support multiple classes. |
| [Unsupervised learning](API.md#clustering) | K-means, inertia, silhouette scoring | Dense Euclidean data only. |
| [Model selection](API.md#selection) | Reusable folds, out-of-fold predictions and candidate refitting | Built-in search scores are accuracy and mean squared error. |
| [Persistence](API.md#persistence) | Fitted ridge and logistic pipelines | Feature names and external encoders stay with the caller. |
| [Integration](docs/README.md#use-all-three-libraries) | Optional CSV and parallel evaluation with two sibling libraries | The core fit methods are sequential. |

## Next

1. Fit mixed numeric and categorical columns inside each fold. Save feature
   names, order and category vocabularies alongside the trained model.
2. Add group-aware and forward-only splits. Test repeated entities and
   timestamps explicitly. Extend the [holdout proof](CONTRIBUTING.md#proof-coverage)
   to cover how a plan assigns each row to validation.
3. Assemble trees into random forests. Check seeded bootstrap samples,
   feature subsampling and prediction agreement across worker counts.
4. Add fitted tree snapshots and benchmark batch prediction separately
   from training. Include native x86-64 and larger, less uniform datasets.

## Later

- Sparse inputs, dimensionality reduction and multiclass linear models.
- User-selected metrics, class weights and probability calibration.
- Indexed neighbor search and incremental training on batches.

See [project history](docs/history.md) for completed work.
