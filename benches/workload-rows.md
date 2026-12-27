# Standardizing Ridge inputs one row at a time

The scaler now walks a whole row before returning to the first mean
and scale. It keeps the subtraction and division in their original order.
The [numeric tests](../numeric/tests/main.rt) cover a partial last row,
empty input, signed zero, nonfinite results and a subnormal value.

## Office demand

Each row reports the median and range of seven rounds of the
[same workload](workload.md). The reduction is relative to the
[previous revision](https://github.com/alexvresearch/rattle-machine-learning/tree/985beb6c3098fe2622ceb8dd698233f6ef9bfd5c).

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 9.182 (9.173–9.357) | 8.993 (8.760–9.301) | 9.171 (8.991–9.755) | 2.1% |
| Repeat | 9.192 (8.932–9.261) | 9.090 (8.830–9.196) | 9.117 (8.822–9.545) | 1.1% |
| Confirmation | 9.476 (9.253–9.615) | 9.142 (8.940–9.460) | 9.335 (8.881–9.850) | 3.5% |

The new build took less time in 17 of 21 paired rounds.

[Samples, checks and binary hashes](workload-rows.json) · [Driver](revisions.py)

Each fit uses 64,512 rows with eight features. All 10,752 predictions
were identical between Rattle builds. The largest difference from
scikit-learn 1.8.0 was below 8 × 10⁻¹² kW.
Rattle had the lower median in all three runs. The ranges overlap in each run,
so the measurements do not establish a consistent lead over scikit-learn.

## Taxi backtest

The [taxi forecast](taxi.md) trains on 936 hours and predicts the
next 336. Both Rattle versions returned the same predictions.

| Run | Before (ms) | After (ms) | scikit-learn (ms) | Reduction |
| --- | ---: | ---: | ---: | ---: |
| First | 0.187 (0.183–0.194) | 0.183 (0.177–0.206) | 1.206 (1.085–1.311) | 2.6% |
| Repeat | 0.184 (0.166–0.218) | 0.185 (0.163–0.241) | 1.187 (1.123–1.540) | -0.4% |
| Confirmation | 0.186 (0.168–0.210) | 0.183 (0.166–0.191) | 1.180 (1.099–1.656) | 1.7% |

The taxi medians moved in both directions, by less than 0.005 ms.

[Taxi samples, checks and binary hashes](taxi-rows.json)

Both Rattle versions use the same [QR solver](https://github.com/alexvresearch/rattle-linear-algebra/commit/1e594681bcc3403b2f99b8396d303d40179c842b).
The reference uses Cholesky. A separate comparison with 8, 9 and 10
features found identical coefficient, intercept and prediction bits
and identical serialized Ridge models between revisions.

## Reproduction

Follow the [build and replay instructions](workload-optimization.md#how-to-repeat-the-run).
Use `git archive 985beb6c3098fe2622ceb8dd698233f6ef9bfd5c` for the earlier version and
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
