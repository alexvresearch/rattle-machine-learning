"""Backtest hourly NYC green taxi pickups with a fixed ridge model."""

from pathlib import Path
import hashlib
import re
import shutil
from time import perf_counter_ns

import numpy as np
import sklearn
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

WEEK = 7 * 24
CUTOFF = 46 * 24
HOURS = 60 * 24
LAGS = (1, 2, 3, 23, 24, 25, 48, 167, WEEK)


def describe():
    return {
        "peer": "scikit-learn", "version": sklearn.__version__, "numpy": np.__version__,
        "train_rows": CUTOFF - WEEK, "test_rows": HOURS - CUTOFF,
        "lag_hours": list(LAGS), "weekend_indicator": True,
        "model": "StandardScaler + Ridge", "alpha": 10.0,
        "solver": "cholesky", "fit_intercept": True, "units": "pickups per hour",
    }


def setup():
    source = Path(__file__).resolve().parent / "data" / "hourly.txt"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "b54f73bb417ef99a52ef98435140af7873922cab1b3829b30a3e714de6c18201":
        raise ValueError("Unexpected taxi counts. Check the pinned input and hour ordering.")
    shutil.copyfile(source, "hourly.txt")


def features(counts, start, end):
    columns = [counts[start - lag:end - lag] for lag in LAGS]
    columns.append(np.arange(start, end) // 24 % 7 >= 5)
    return np.column_stack(columns)


def forecast(counts):
    train = features(counts, WEEK, CUTOFF)
    scaler = StandardScaler().fit(train)
    scaled = scaler.transform(train)
    model = Ridge(alpha=10.0, fit_intercept=True, solver="cholesky").fit(scaled, counts[WEEK:CUTOFF])
    test = features(counts, CUTOFF, HOURS)
    return model.predict(scaler.transform(test))


def peer():
    rows = Path("hourly.txt").read_text(encoding="ascii").splitlines()
    if len(rows) != HOURS or not all(row.isdecimal() for row in rows):
        raise ValueError(f"expected {HOURS} hourly pickup counts")
    counts = np.array(rows, dtype=np.float64)
    if not np.isfinite(forecast(counts)).all():
        raise ValueError("non-finite warmup")
    start = perf_counter_ns()
    prediction = forecast(counts)
    elapsed = perf_counter_ns() - start
    return elapsed, (prediction, counts[CUTOFF:], counts[CUTOFF - WEEK:HOURS - WEEK])


def check(lines, expected):
    prediction, observed, last_week = expected
    n = HOURS - CUTOFF
    if len(lines) != n or any(a.shape != (n,) for a in expected):
        raise ValueError(f"expected {n} holdout hours")
    if any(re.fullmatch(r"-?[0-9]+\.[0-9]{17}", line) is None for line in lines):
        raise ValueError("expected one fixed-point prediction per hour")
    actual = np.array(lines, dtype=np.float64)
    if not all(np.isfinite(a).all() for a in (*expected, actual)):
        raise ValueError("non-finite pickup forecast or observation")
    delta = np.abs(actual - prediction)
    worst = int(delta.argmax())
    if delta[worst] > 1e-8:
        raise ValueError(f"holdout hour {worst}: {actual[worst]} vs {prediction[worst]}")

    def mae(values):
        return float(np.mean(np.abs(values - observed)))

    return {
        "predictions": n, "max_abs_difference": float(delta[worst]),
        "rattle_mae": mae(actual), "peer_mae": mae(prediction),
        "last_week_mae": mae(last_week),
    }
