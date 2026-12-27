# Reusing validation across Ridge fits

[Latest comparison · Standardizing Ridge inputs one row at a time](workload-rows.md)

An immutable matrix now records whether every cell is finite. Validation
reads that flag each time a pipeline stage needs a complete matrix.
Selecting rows from a finite matrix preserves the flag. If the original
matrix contains missing values, selection checks the rows it kept.

The flag costs one boolean per matrix plus any alignment padding. When
construction finds a nonfinite cell, a second pass distinguishes missing
values, which are allowed, from infinity, which is rejected. These
forecasts use complete data.

## Office demand

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-machine-learning/tree/3b0811e0a7c4817aa117c9624250e579b5b35281).

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 9.859 (9.674–10.004) | 9.040 (8.953–9.069) | 8.688 (8.605–9.000) | 8.3% |
| Repeat | 9.705 (9.617–9.814) | 8.978 (8.845–9.175) | 8.755 (8.530–8.997) | 7.5% |

The new build took less time in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-finiteness.json) · [Driver](revisions.py)

The eight-feature forecast trains on 64,512 rows. Both Rattle builds
returned identical predictions for all 10,752 held-out rows. Their largest
difference from scikit-learn 1.8.0 was below 8 × 10⁻¹² kW. The office
forecast still took longer than scikit-learn in both runs.

## Taxi backtest

The [taxi model](taxi.md) trains on 936 hours and predicts 336 more.
Mean absolute error stayed at 10.05 pickups per hour. Both builds
returned identical predictions.

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 0.196 (0.190–0.205) | 0.172 (0.167–0.183) | 1.100 (1.030–1.209) | 12.0% |
| Repeat | 0.199 (0.182–0.209) | 0.170 (0.162–0.176) | 1.052 (1.020–1.108) | 14.5% |

[Taxi samples, checks and binary hashes](taxi-finiteness.json)

Both workloads use the same [streaming QR solver](https://github.com/alexvresearch/rattle-linear-algebra/commit/1e594681bcc3403b2f99b8396d303d40179c842b)
before and after the change. The reference uses Cholesky. A separate
comparison at 8, 9 and 10 features found identical coefficient, intercept
and prediction bits and identical serialized Ridge models.

## Reproduction

Follow the [build and replay instructions](workload-optimization.md#how-to-repeat-the-run).
Use `git archive 3b0811e0a7c4817aa117c9624250e579b5b35281` for the earlier version and
build the second binary from this checkout.

We ran translated x86-64 Linux containers on an Apple M4 Pro with eight
virtual CPUs on 27 December 2026. The driver rotates the three programs
in fresh processes, warms up each one and discards a preliminary round.
Each round checks the Rattle outputs for equality and validates them
against the same reference. Proof checks ran separately from the
`-O3 --unproved` builds used for timing. These measurements apply to
this workload and machine.

Leave `LINEAR_ALGEBRA_SOURCE` unset. For the taxi backtest, use
`build-taxi` for both builds and pass `--taxi` to the driver.
