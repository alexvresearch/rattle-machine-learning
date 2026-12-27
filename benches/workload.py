"""Forecast hourly office demand in kW using a chronological holdout."""

import re
from time import perf_counter_ns

import numpy as np
import sklearn
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

TRAIN = 84 * 24 * 32
TEST = 14 * 24 * 32


def describe():
    return {
        "peer": "scikit-learn", "version": sklearn.__version__, "numpy": np.__version__,
        "train_rows": TRAIN, "test_rows": TEST, "features": 8,
        "model": "StandardScaler + Ridge", "alpha": 10.0,
        "solver": "cholesky", "fit_intercept": True, "units": "kW",
    }


def setup():
    pass


def offices():
    index = np.arange(TRAIN + TEST, dtype=np.int64)
    hours, site = divmod(index, 32)
    day, hour = divmod(hours, 24)
    phase = (hour + 9) % 24
    temp = 4 + day // 6 + day * 37 % 11 + np.minimum(phase, 24 - phase)
    heat = np.maximum(17 - temp, 0)
    cool = np.maximum(temp - 22, 0)
    area = 900 + site * 7919 % 6400
    opening = 7 + site % 3
    active = (day % 7 < 5) & (hour >= opening) & (hour < opening + 10)
    people = active * (area // (10 + site % 7))
    servers = 2 + site * 13 % 23
    x = np.column_stack((area, servers, active, people, heat, cool, area * heat, area * cool))
    noise = (index * 7919 + index * index * 13) % 8001
    watts = (5 * area + 450 * servers + people * (85 + cool)
             + area * heat + 2 * area * cool + noise)
    return x.astype(np.float64), watts / 1000.0


def forecast(train, load, test):
    scaler = StandardScaler().fit(train)
    scaled = scaler.transform(train)
    model = Ridge(alpha=10.0, fit_intercept=True, solver="cholesky").fit(scaled, load)
    return model.predict(scaler.transform(test))


def peer():
    x, y = offices()
    args = x[:TRAIN], y[:TRAIN], x[TRAIN:]
    if not np.isfinite(forecast(*args)).all():
        raise ValueError("non-finite warmup")
    start = perf_counter_ns()
    prediction = forecast(*args)
    elapsed = perf_counter_ns() - start
    return elapsed, (prediction, y[TRAIN:])


def check(lines, expected):
    prediction, observed = expected
    if len(lines) != TEST or prediction.shape != (TEST,) or observed.shape != (TEST,):
        raise ValueError(f"expected {TEST} hourly predictions and observations")
    if any(re.fullmatch(r"-?[0-9]+\.[0-9]{17}", line) is None for line in lines):
        raise ValueError("expected one fixed-point prediction per line")
    actual = np.array([float(line) for line in lines])
    if not all(np.isfinite(a).all() for a in (prediction, actual, observed)):
        raise ValueError("non-finite demand")
    delta = np.abs(actual - prediction)
    worst = int(delta.argmax())
    if delta[worst] > 1e-8:
        raise ValueError(f"row {worst}: {actual[worst]} vs {prediction[worst]} kW")
    return {
        "predictions": TEST, "max_abs_difference_kw": float(delta[worst]),
        "peer_rmse_kw": float(np.sqrt(np.mean((prediction - observed)**2))),
        "rattle_rmse_kw": float(np.sqrt(np.mean((actual - observed)**2))),
    }
