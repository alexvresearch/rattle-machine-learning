# NYC green taxi pickups one hour ahead

[Taxi results with row-wise scaling](workload-rows.md#taxi-backtest)

[Taxi results with cached matrix validation](workload-finiteness.md#taxi-backtest)

[Taxi results with the QR update](workload-tuning.md#taxi-backtest)

[The scaling and validation comparison](workload-optimization.md#taxi-backtest) also reruns this backtest.

How many green taxi pickups will NYC record in the next hour, given counts
through the last completed hour? This backtest uses 1,440 hourly totals
from January and February 2024 in New York local time. Recorded trips
measure served demand. They omit people who could not get a taxi.

## Results

| Method | Mean absolute error (pickups per hour) | Median (µs) | Min–max (µs) |
| --- | ---: | ---: | ---: |
| Rattle ridge | 10.049 | 236.3 | 233.7–265.8 |
| scikit-learn ridge | 10.049 | 992.0 | 937.1–1241.4 |
| Same hour a week earlier | 14.747 | — | — |

Both ridge models reduced the mean absolute error by 31.9% on this
holdout. The two prediction vectors differed by at most 1.4 × 10⁻¹² pickups.
This is one two-week test across all pickup locations. It cannot tell us
whether performance transfers to another season or individual zones.

[All seven pairs](taxi.json) · [Rattle model](taxi.rt) · [scikit-learn reference](taxi.py) · [Hourly counts](data/hourly.txt)

## Forecast design

| Local dates, inclusive | Hours | Use |
| --- | ---: | --- |
| January 1–7 | 168 | Initial history for lagged counts |
| January 8–February 15 | 936 | Fit the scaler and ridge model once |
| February 16–29 | 336 | Score one forecast per hour |

For target hour *t*, both implementations use pickup counts from 1, 2, 3,
23, 24, 25, 48, 167 and 168 hours earlier, plus a weekend indicator.
The first prediction uses observations through February 15 at 23:00.
Each subsequent prediction assumes the prior hour's actual total has
become available. Batching these rows reproduces a rolling one-hour
forecast with fixed coefficients. A two-week forecast made on February 15
would lack those updates.

Both sides construct dense float64 features, standardize with training
means and population deviations, and minimize summed squared errors plus
10 times the sum of squared coefficients, excluding the intercept.
Scikit-learn uses StandardScaler and Ridge with Cholesky, a direct solver
for the small dense system. The model returns unrounded estimates and can
predict negative counts. No clipping or tuning uses the holdout.

The report gives mean absolute error in pickups per hour for each model
and for copying the actual count from exactly one week earlier. Lower is
better. Every prediction must be finite and agree with scikit-learn within
0.00000001 pickups, allowing for floating-point summation and solver
differences far below one trip.

Each process warms up once and then times feature construction, scaling,
fitting and batch prediction together in nanoseconds. Data preparation,
file reads, startup, printing, baseline calculation and scoring are outside
the timer. With only 936 training examples, API overhead can account for
a meaningful share of the measured time.

## Run the backtest

The [driver](measure.py) alternates which implementation goes first for seven
pairs in fresh processes and compares every prediction. On 27 December 2026
the run used [library base 56dfd68](https://github.com/alexvresearch/rattle-machine-learning/tree/56dfd68066e022c2d564d0cae07af8191f007983),
one BLAS thread and Linux x86-64 Docker containers under translation on an
Apple M4 Pro. The library proof build ran separately. The timed caller
uses `-O3` and `--unproved`. Run from the repository root on Linux x86-64
with Python 3.12 and the usual build prerequisites.

```sh
set -e
mkdir -p .work/bench
python3.12 -m venv .work/bench/venv
.work/bench/venv/bin/python -m pip install numpy==2.5.5 scipy==1.18.1 scikit-learn==1.8.0
./run build-taxi > .work/bench/taxi
chmod +x .work/bench/taxi
.work/bench/venv/bin/python -B benches/measure.py .work/bench/taxi --taxi
```

## Check the counts and forecast timing

The source is the [New York City Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
green taxi records for January and February 2024. The two files contain
110,128 rows. Two pickup timestamps lie outside the interval and none
are missing. Every in-window pickup counts, including zero-distance trips.
Only hourly totals are included here.

[DataFrame e2a79d7](https://github.com/alexvresearch/rattle-dataframe/tree/e2a79d72ca3600a851271c7285c7ef576e17c441/examples/fieldwork)
projects the pickup timestamps. [Query 5fd07a6](https://github.com/alexvresearch/rattle-query/tree/5fd07a6d35588c33bfc48c19962a5449fb9b9459)
groups the 110,126 events by hour and fills gaps with zero. The [independent
checker](check_taxi.py) verifies the file hashes, replays the projection in
PyArrow and counts trips with SQLite. It then changes an observed count at
the start, middle and end of the holdout to check that the forecast through
that hour stays unchanged.

To reproduce that check with Docker and the two repositories in sibling
folders, run the following after the backtest. The DataFrame preparation
script downloads the pinned public files and verifies their checksums.

```sh
set -e
(cd ../rattle-dataframe && sh examples/fieldwork/prepare.sh)
(cd ../rattle-dataframe && ./run --data .work/fieldwork examples/fieldwork/pickups.rt) > .work/bench/pickups
../rattle-query/run hourly < .work/bench/pickups > .work/bench/counts
.work/bench/venv/bin/python -m pip install pyarrow==27.0.0
.work/bench/venv/bin/python -B benches/check_taxi.py ../rattle-dataframe/.work/fieldwork \
    --pickups .work/bench/pickups --counts .work/bench/counts --binary .work/bench/taxi
```
