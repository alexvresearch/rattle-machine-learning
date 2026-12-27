# Hourly office demand on a two-week holdout

[Latest comparison · Standardizing Ridge inputs one row at a time](workload-rows.md)

[Previous comparison · Reusing validation across Ridge fits](workload-finiteness.md)

[Previous comparison · Ridge regression with the updated QR solver](workload-tuning.md)

[Earlier results for validation and scaling](workload-optimization.md)
The measurements below describe the [earlier implementation](https://github.com/alexvresearch/rattle-machine-learning/tree/0ba8aa5c80b80b2bd8cc8c6cbdb659700eeabe0e).

Estimate electrical demand in kilowatts for 32 offices from the same fleet.
Each implementation generates the same synthetic hourly records in day,
hour and site order. Days 1–84 supply 64,512 training rows. The following
14 days supply 10,752 held-out rows. All offices share the same cutoff.

The eight features are floor area, server count, scheduled opening status,
scheduled headcount, heating and cooling degrees, and each degree count
multiplied by area. A deterministic temperature cycle drives heating below
17 °C and cooling above 22 °C. Demand also includes a headcount–cooling
interaction and deterministic meter variation. The scenario assumes known
weather and schedules. It tests generalization to later dates under simulated
conditions and says little about new buildings or weather forecast errors.

Each timed job fits a population standardizer to the training rows, transforms
them, fits ridge regression, transforms the holdout with the same scaler and
materializes every prediction. Both sides use dense float64 data, an
unpenalized intercept and a penalty of 10 times the sum of squared weights.
The scikit-learn comparison uses StandardScaler and Ridge with Cholesky,
a direct solver suited to this small dense feature set. Neither side tunes
parameters or uses holdout targets during fitting.

Each process runs the full job once to warm up, then times one job in
nanoseconds. Input construction, splitting, imports, startup, output and
validation are excluded. The checker compares every finite prediction in
order within 0.00000001 kW absolute error. This leaves room for differences
in floating-point reductions and linear solves while keeping the tolerance
well below the fixture's one-watt resolution. It also reports each model's
root mean squared error in kW against the simulated holdout readings.

## Local measurements

| Implementation | Median (ms) | Min–max (ms) |
| --- | ---: | ---: |
| Rattle | 13.290 | 12.927–13.752 |
| scikit-learn 1.8.0 | 8.815 | 8.488–9.057 |

The largest difference across 10,752 predictions was below 8 × 10⁻¹² kW.

[All seven pairs and source hashes](workload.json) · [Rattle program](workload.rt) · [Reference and checks](workload.py) · [Timing driver](measure.py)

Measured on 27 December 2026 using [library revision 1934f18](https://github.com/alexvresearch/rattle-machine-learning/tree/1934f189056d0e51b312c526abff6913b9888bc5).
An Apple M4 Pro ran Linux x86-64 containers under translation in an eight-vCPU
ARM Linux VM. These timings describe this workload and environment. Native
hardware, other inputs and different compiler settings can change the result.

The driver checks a preliminary pair and rejects missing, extra and malformed
output. It then runs seven pairs in fresh processes with one warm-up per side,
alternating which side goes first. Every pair must pass the output checks.
The library proof build ran separately. The timed program uses `-O3` and
`--unproved`. The timing harness and comparison are runtime checks.

## Reproduce the comparison

Use a Linux x86-64 environment with Python 3.12 and the repository’s usual build prerequisites. From the repository root run

```sh
set -e
mkdir -p .work/bench
python3.12 -m venv .work/bench/venv
.work/bench/venv/bin/python -m pip install scikit-learn==1.8.0 scipy==1.18.1 numpy==2.5.5
./run build-workload > .work/bench/workload
chmod +x .work/bench/workload
.work/bench/venv/bin/python -B benches/measure.py .work/bench/workload
```

Append `--smoke` to the last command for a single correctness check.
