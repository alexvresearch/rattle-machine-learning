"""Measure fitting and prediction separately, or serializing and reloading a tree."""

import argparse
import hashlib
import json
import math
import os
import pickle
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

from compare import HELD_OUT, dataset, summarize

WORKER = Path(".work/bench/workflows")
CASES = ("forest", "regression", "mixed", "time", "snapshot")
TOLERANCE = 1e-8


class Sample(NamedTuple):
    first_ns: int
    second_ns: int
    size: int
    predictions: list


def parse_worker(stdout):
    lines = stdout.splitlines()
    if len(lines) != 2:
        raise ValueError(f"expected warmup and sample, got {len(lines)} lines")
    samples = []
    for line in lines:
        fields = line.split()
        if len(fields) != HELD_OUT + 3:
            raise ValueError(f"expected two times, byte count and {HELD_OUT} predictions")
        samples.append(Sample(*map(int, fields[:3]), list(map(float, fields[3:]))))
    return samples


def check_sample(case, sample):
    if min(sample.first_ns, sample.second_ns) <= 0:
        raise ValueError(f"{case} has a nonpositive time")
    if sample.size < 0 or (sample.size > 0) != (case == "snapshot"):
        raise ValueError(f"{case} has an invalid byte count")
    values = sample.predictions
    if len(values) != HELD_OUT or not all(map(math.isfinite, values)):
        raise ValueError(f"{case} needs {HELD_OUT} finite outputs")
    if len(set(values)) < 2:
        raise ValueError(f"{case} returned constant predictions")
    if case in ("forest", "snapshot") and set(values) != {0, 1}:
        raise ValueError(f"{case} predicted labels outside the training classes")


def workflow_data(n, skewed):
    rows, _, target, labels = dataset(n + HELD_OUT)
    if skewed:
        import numpy as np
        rows[:, 0] *= rows[:, 0]
        rows[:, 1] = np.floor(8 * rows[:, 1]) / 8
        rows[np.arange(len(rows)) % 5 != 0, 3] = 0.25
        a, b, c, d, e = rows[:, :5].T
        target = 1.5 + 3 * a - 2 * b + 0.5 * c + d * e
        labels = (a + 0.5 * b > c).astype(np.int64)
    return rows, target, labels


def prepare(case, n, rows, target, labels, skewed):
    """Materialize each split once, outside the measured operations."""
    import numpy as np
    from sklearn.model_selection import TimeSeriesSplit

    if case == "time":
        plan = TimeSeriesSplit(n_splits=4, test_size=64, gap=3, max_train_size=n // 2)
        batches = []
        for train, test in plan.split(rows):
            batches.append((rows[train], target[train], rows[test]))
        return batches, target[n:].tolist()

    if case == "mixed":
        table = np.empty((len(rows), 3), dtype=object)
        table[:, :2] = rows[:, :2]
        table[:, 2] = [f"g{i % 7}" for i in range(len(rows))]
        if skewed:
            table[np.arange(len(rows)) % 5 != 0, 2] = "g0"
        table[n::11, 2] = "unknown"
        rows = table
    y = labels if case in ("forest", "snapshot") else target
    return [(rows[:n], y[:n], rows[n:])], y[n:].tolist()


def estimator(case):
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    if case == "mixed":
        encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        transform = ColumnTransformer([
            ("numbers", StandardScaler(), [0, 1]),
            ("group", encoder, [2]),
        ])
        return make_pipeline(transform, Ridge(alpha=1.0))
    if case == "time":
        return Ridge(alpha=1.0)
    if case == "snapshot":
        return DecisionTreeClassifier(max_depth=7, random_state=42)
    if case == "forest":
        return RandomForestClassifier(n_estimators=11, max_depth=7, max_features=2,
                                      bootstrap=True, random_state=42, n_jobs=1)
    if case == "regression":
        return RandomForestRegressor(n_estimators=11, max_depth=7, max_features=3,
                                     bootstrap=True, random_state=42, n_jobs=1)
    raise ValueError(f"unknown case {case}")


def snapshot(train, target, test):
    tree = estimator("snapshot").fit(train, target)
    expected = tree.predict(test).tolist()
    start = time.perf_counter_ns()
    data = pickle.dumps(tree, protocol=5)
    saved = time.perf_counter_ns()
    restored = pickle.loads(data)
    loaded = time.perf_counter_ns()
    actual = restored.predict(test).tolist()
    if expected != actual:
        raise ValueError("tree predictions changed after a pickle round trip")
    return Sample(saved - start, loaded - saved, len(data), actual)


def sklearn_sample(case, batches):
    if case == "snapshot":
        return snapshot(*batches[0])
    fit_ns = predict_ns = 0
    predictions = []
    for train, target, test in batches:
        model = estimator(case)
        start = time.perf_counter_ns()
        model.fit(train, target)
        fitted = time.perf_counter_ns()
        output = model.predict(test)
        done = time.perf_counter_ns()
        fit_ns += fitted - start
        predict_ns += done - fitted
        predictions.extend(output.tolist())
    return Sample(fit_ns, predict_ns, 0, predictions)


def validate(case, truth, rattle, sklearn):
    """Check exact tasks to tolerance and score stochastic tasks on the same rows."""
    if len(truth) != HELD_OUT:
        raise ValueError(f"{case} received the wrong test set")
    errors = [abs(a - b) for a, b in zip(rattle, sklearn)]
    if case in ("mixed", "time"):
        for i, (error, reference) in enumerate(zip(errors, sklearn)):
            if error > TOLERANCE * (1.0 + abs(reference)):
                raise ValueError(f"{case} row {i}: got {rattle[i]}, expected {reference}")
    if case in ("forest", "snapshot"):
        return {
            "rattle_accuracy": sum(a == y for a, y in zip(rattle, truth)) / HELD_OUT,
            "sklearn_accuracy": sum(b == y for b, y in zip(sklearn, truth)) / HELD_OUT,
            "disagreements": sum(a != b for a, b in zip(rattle, sklearn)),
            "disagreement_rate": sum(errors) / HELD_OUT,
        }

    def rmse(values):
        return math.hypot(*(v - y for v, y in zip(values, truth))) / math.sqrt(HELD_OUT)

    return {
        "rattle_rmse": rmse(rattle),
        "sklearn_rmse": rmse(sklearn),
        "mean_abs_difference": math.fsum(errors) / HELD_OUT,
        "max_abs_difference": max(errors),
    }


def compare(case, n, rounds, rows, target, labels, skewed):
    batches, truth = prepare(case, n, rows, target, labels, skewed)
    cmd = [WORKER, case, str(n)]
    if skewed:
        cmd.append("--skewed")
    timed = {"rattle": [], "sklearn": []}
    baseline = {}
    for index in range(rounds):
        order = ("rattle", "sklearn") if index % 2 == 0 else ("sklearn", "rattle")
        for engine in order:
            if engine == "rattle":
                run = subprocess.run(
                    cmd, text=True, stdout=subprocess.PIPE,
                    check=True, timeout=180,
                )
                pair = parse_worker(run.stdout)
            else:
                pair = [sklearn_sample(case, batches) for _ in range(2)]

            for sample in pair:
                check_sample(case, sample)
                # Every fit uses the same inputs and seed. Score the first vector
                # once and require identical output in every warmup and repeat.
                first = baseline.setdefault(engine, sample)
                if first.predictions != sample.predictions or first.size != sample.size:
                    raise ValueError(f"{case} {engine} output changed in round {index + 1}")
            timed[engine].append(pair[1])

    quality = validate(case, truth, baseline["rattle"].predictions, baseline["sklearn"].predictions)
    result = {"case": case, "values_compared": 2 * HELD_OUT * rounds, **quality}
    first, second = ("save", "load") if case == "snapshot" else ("fit", "predict")
    for engine, trials in timed.items():
        result[engine] = {
            first: summarize([sample.first_ns for sample in trials]),
            second: summarize([sample.second_ns for sample in trials]),
        }
        if case == "snapshot":
            result[engine]["bytes"] = trials[0].size
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skewed", action="store_true", help="add feature ties and uneven category frequencies")
    parser.add_argument("--size", type=int, default=4096)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--cases", choices=CASES, nargs="+", default=CASES)
    parser.add_argument("--smoke", action="store_true", help="check 512 training rows in one round")
    args = parser.parse_args()
    if args.smoke:
        args.size, args.rounds = 512, 1
    if not 512 <= args.size <= 1_000_000:
        parser.error("choose --size between 512 and 1000000")
    if not args.smoke and args.rounds < 5:
        parser.error("choose at least five rounds or use --smoke")
    if len(set(args.cases)) != len(args.cases):
        parser.error("choose each case only once")

    cpus = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpus[-1]})
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
        os.environ[variable] = "1"
    import numpy
    import scipy
    import sklearn
    from threadpoolctl import threadpool_info

    quota = Path("/sys/fs/cgroup/cpu.max")
    report = {
        **vars(args),
        "held_out": HELD_OUT,
        "revision": os.environ["REVISION"],
        "host": os.environ["HOST_CPU"],
        "guest": f"{platform.machine()} Linux {platform.release()}",
        "rattle_image": os.environ["RATTLE_IMAGE"],
        "python_image": os.environ["PYTHON_IMAGE"],
        "worker_sha256": hashlib.sha256(WORKER.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "available_cpus": cpus,
        "cpus": sorted(os.sched_getaffinity(0)),
        "cpu_max": quota.read_text().strip() if quota.is_file() else None,
        "load_before": os.getloadavg(),
    }
    rows, target, labels = workflow_data(args.size, args.skewed)
    results = []
    for case in args.cases:
        row = compare(case, args.size, args.rounds, rows, target, labels, args.skewed)
        results.append(row)
        print(f"{case} checked {row['values_compared']} values", file=sys.stderr)

    pools = threadpool_info()
    if any(pool["num_threads"] != 1 for pool in pools):
        raise RuntimeError(f"unexpected thread allocation {pools}")
    report["thread_pools"] = [
        {k: pool[k] for k in ("internal_api", "version", "num_threads")} for pool in pools
    ]
    report["load_after"] = os.getloadavg()
    report["results"] = results
    report["values_compared"] = sum(row["values_compared"] for row in results)
    if args.smoke:
        print(f"{report['values_compared']} held-out values passed")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
