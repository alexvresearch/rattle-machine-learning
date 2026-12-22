# Changelog

[Installation](docs/install.md) · [User guide](docs/README.md) · [Roadmap](ROADMAP.md) · [Project history](docs/history.md)

## Unreleased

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
