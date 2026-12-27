# Forecasting office demand

[Latest comparison · Standardizing Ridge inputs one row at a time](workload-rows.md)

[Previous comparison · Reusing validation across Ridge fits](workload-finiteness.md)

[Previous comparison · Ridge regression with the updated QR solver](workload-tuning.md)

Changing validation and scaling cut median fit-and-predict time by **3.3%** in this run.
The [workload](workload.md) and reference use the same inputs, timing boundaries
and accuracy checks as the [previous comparison](https://github.com/alexvresearch/rattle-machine-learning/tree/0ba8aa5c80b80b2bd8cc8c6cbdb659700eeabe0e/benches/workload.md).

| Implementation | Median (ms) | Range (ms) |
| --- | ---: | ---: |
| Rattle before | 12.726 | 12.585–13.458 |
| Rattle after | 12.305 | 12.038–12.584 |
| scikit-learn | 8.488 | 8.438–8.988 |

[Seven rounds and binary hashes](workload-optimization.json) · [Timing driver](revisions.py)

## What changed

Standardization wraps a running column index. Validation combines finite
checks across a matrix so the compiler can check adjacent entries together.
A missing value near the beginning now costs a full scan. The error and
precedence of shape checks are unchanged. All 17 library proof targets
passed. The [column tests](../numeric/tests/main.rt) check individual bits
on a partial last row, and the [matrix tests](../tables/tests/main.rt)
cover nonfinite values at the beginning, middle and end.

The office forecast produced identical output across both Rattle versions.
All 10,752 predictions matched scikit-learn within 8 × 10⁻¹² kW. Both
Rattle builds use the same streaming QR solver in Linear Algebra 0.2.1.
The reference uses Cholesky. Fitting the ridge model still takes most of
the time. This is a small saving on the full workflow.

## Taxi backtest

The [NYC taxi backtest](taxi.md) fits a much smaller model. The two Rattle
versions printed identical predictions for all 336 hours. Mean absolute
error stayed at 10.05 pickups per hour.

| Implementation | Median (ms) | Range (ms) |
| --- | ---: | ---: |
| Rattle before | 0.234 | 0.234–0.315 |
| Rattle after | 0.242 | 0.229–0.316 |
| scikit-learn | 1.092 | 1.035–1.353 |

[Taxi rounds and binary hashes](taxi-optimization.json)

## Repeatability

A second set of seven rounds gave office medians of 12.551 ms before,
12.406 ms after and 8.570 ms for scikit-learn. The Rattle ranges overlapped
in that set. For taxi the medians were 0.235, 0.233 and 0.989 ms. The small
taxi difference changed direction and its ranges overlapped in both runs.
There is no clear speed change for taxi.

[Repeat samples for both workloads](workload-repeat.json)

## How to repeat the run

Measured on 27 December 2026 on an Apple M4 Pro with eight virtual CPUs
in an ARM Linux VM running translated Linux x86-64 containers. Native
results may differ. The harness checks one preliminary round, then runs
seven rounds in fresh processes with a warm-up per program. It rotates
the order and reverses direction after each cycle. Each round must pass
the original peer checks and produce identical output across revisions,
excluding the timer. Only the application work inside each timer counts.
The Rattle programs use `-O3 --unproved`. Proof checks run separately.

From a checkout of this revision with the [usual prerequisites](workload.md#reproduce-the-comparison),
build [the previous version](https://github.com/alexvresearch/rattle-machine-learning/tree/0ba8aa5c80b80b2bd8cc8c6cbdb659700eeabe0e) in a temporary folder. The first
binary must match the previous benchmark's SHA-256 to reproduce this exact
build. Different compilers or build environments can change that hash.

```sh
set -e
mkdir -p .work/bench
python3.12 -m venv .work/bench/venv
.work/bench/venv/bin/python -m pip install scikit-learn==1.8.0 scipy==1.18.1 numpy==2.5.5
before=$(mktemp -d)
git archive 0ba8aa5c80b80b2bd8cc8c6cbdb659700eeabe0e | tar -xf - -C "$before"
(cd "$before" && ./run build-workload) > .work/bench/before
./run build-workload > .work/bench/after
chmod +x .work/bench/before .work/bench/after
.work/bench/venv/bin/python -B benches/revisions.py .work/bench/before .work/bench/after
(cd "$before" && ./run build-taxi) > .work/bench/taxi-before
./run build-taxi > .work/bench/taxi-after
chmod +x .work/bench/taxi-before .work/bench/taxi-after
.work/bench/venv/bin/python -B benches/revisions.py .work/bench/taxi-before .work/bench/taxi-after --taxi
```
