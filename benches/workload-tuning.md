# Ridge regression with the updated QR solver

[Latest comparison · Standardizing Ridge inputs one row at a time](workload-rows.md)

[Previous comparison · Reusing validation across Ridge fits](workload-finiteness.md)

Ridge training uses streaming QR. The [solver change](https://github.com/alexvresearch/rattle-linear-algebra/commit/1e594681bcc3403b2f99b8396d303d40179c842b)
passes the first updated entry straight to the next Givens rotation.
That saves a read from the scratch row. Rotation order, zero handling
and the model are unchanged. The scikit-learn 1.8.0 reference still uses
Cholesky.

## Office demand

Both runs use the [same workload](workload.md). Each row gives the median
and range of seven rounds. The last column shows the change in the Rattle
median from the [previous revision](https://github.com/alexvresearch/rattle-machine-learning/tree/d0e8e9df8237d93809e553d8b65db865ff4659d3).

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 12.797 (12.450–12.955) | 9.920 (9.771–10.208) | 8.771 (8.546–9.104) | 22.5% |
| Repeat | 12.805 (12.528–13.336) | 9.570 (9.444–10.258) | 8.540 (8.454–9.085) | 25.3% |

The revised build was faster than the previous one in 14 of 14 paired rounds.

[Samples, checks and binary hashes](workload-tuning.json) · [Driver](revisions.py)

Both builds returned the same 10,752 predictions. The largest difference
from scikit-learn was below 8 × 10⁻¹² kW. The revised office forecast
still takes longer than scikit-learn.

## Taxi backtest

The [smaller model](taxi.md) trains on 936 hours and predicts 336 more.
The Rattle predictions were identical before and after the change.
Mean absolute error stayed at 10.05 pickups per hour.

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 0.246 (0.230–0.252) | 0.194 (0.183–0.202) | 1.108 (1.032–1.290) | 21.3% |
| Repeat | 0.230 (0.229–0.235) | 0.186 (0.182–0.200) | 1.144 (0.965–1.326) | 18.9% |

The revised build was faster than the previous one in 14 of 14 paired rounds.

[Samples, checks and binary hashes](taxi-tuning.json) · [Driver](revisions.py)

## Isolating the solver

The tables above compare the [Linear Algebra v0.2.1 pin](https://github.com/alexvresearch/rattle-linear-algebra/tree/0667bb891d44a280c71ae41c54eb0dd2bc57a916)
with [the new development pin](https://github.com/alexvresearch/rattle-linear-algebra/tree/1e594681bcc3403b2f99b8396d303d40179c842b).
To isolate the QR update from other changes since v0.2.1, we also built
the same Machine Learning revision with [the solver's parent](https://github.com/alexvresearch/rattle-linear-algebra/tree/d084ba49322802e74c2c5e35c68aee0a1c889866)
and then with only the QR source change. Each resulting updated binary
matched its counterpart above by SHA-256.

| Forecast | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Office | 12.927 (12.459–13.272) | 9.746 (9.574–9.913) | 9.016 (8.373–9.546) | 24.6% |
| Taxi | 0.234 (0.227–0.245) | 0.184 (0.181–0.213) | 1.042 (0.995–1.346) | 21.4% |

The corresponding JSON files include these seven additional rounds per
forecast under `solver_control`.

## Reproduction

Follow the [build and replay instructions](workload-optimization.md#how-to-repeat-the-run)
in this checkout. Substitute `git archive d0e8e9df8237d93809e553d8b65db865ff4659d3`
for the original archive command and build the second binary from this checkout.

On 27 December 2026 we ran translated x86-64 Linux containers on an Apple
M4 Pro with eight virtual CPUs. The driver rotates all three programs in
fresh processes, warms them up and excludes one preliminary round per run.
Each round checks both Rattle outputs for equality and checks the reference
result. The proofs ran separately from the `-O3 --unproved` timing builds.
These measurements describe this machine and workload.

Leave `LINEAR_ALGEBRA_SOURCE` unset for the first two tables. To repeat
the solver comparison, check out d084ba49322802e74c2c5e35c68aee0a1c889866
in a separate Linear Algebra clone and set `LINEAR_ALGEBRA_SOURCE` to its
absolute path only for the two before builds. Build the after binaries
with the default pin. The driver accepts `--taxi` for the second forecast.
