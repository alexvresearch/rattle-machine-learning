"""Compare a single-CPU Rattle fit and prediction with scikit-learn."""

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

WORKER = Path(".work/bench/learn")
CASES = ("ridge", "neighbors", "scale", "cluster")
HELD_OUT = 256
TOLERANCE = 1e-9


def parse_worker(stdout):
    lines = stdout.splitlines()
    if len(lines) != 2:
        raise ValueError(f"expected warmup and sample, got {len(lines)} lines")
    result = []
    for line in lines:
        fields = line.split()
        if len(fields) != HELD_OUT + 1:
            raise ValueError(f"expected time and {HELD_OUT} predictions")
        elapsed = int(fields[0])
        predictions = [float(x) for x in fields[1:]]
        if elapsed <= 0 or not all(map(math.isfinite, predictions)):
            raise ValueError("invalid worker time or non-finite output")
        result.append((elapsed, predictions))
    return result


def check_predictions(case, expected, actual):
    if len(expected) != HELD_OUT or len(actual) != HELD_OUT:
        raise ValueError(f"{case} requires {HELD_OUT} values from both engines")
    max_error = 0.0
    for i, (a, b) in enumerate(zip(expected, actual)):
        if not math.isfinite(a) or not math.isfinite(b):
            raise ValueError(f"{case} non-finite prediction at row {i}")
        error = abs(a - b)
        limit = 0.0 if case in ("neighbors", "cluster") else TOLERANCE * (1 + abs(a))
        if error > limit:
            raise ValueError(f"{case} row {i} gave {b}, expected {a} within {limit}")
        max_error = max(max_error, error)
    return max_error


def summarize(times):
    return {
        "ns": times,
        "median_ns": statistics.median(times),
        "min_ns": min(times),
        "max_ns": max(times),
    }


def dataset(n):
    import numpy as np

    i = np.arange(n + HELD_OUT, dtype=np.int64)[:, None]
    j = np.arange(6, dtype=np.int64)
    x = ((i * (37 + 13 * j) + 17 * j * j + (i * i % 101) * (j + 3)) % 997) / 997.0
    train, test = x[:n], x[n:]
    a, b, c, d, e = train[:, :5].T
    target = 1.5 + 3 * a - 2 * b + 0.5 * c + d * e
    labels = (a + 0.5 * b > c).astype(np.int64)
    return train, test, target, labels


def sklearn_sample(case, data):
    from sklearn.cluster import KMeans
    from sklearn.linear_model import Ridge
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler

    train, test, target, labels = data
    y = None
    if case == "ridge":
        model = Ridge(alpha=1.0, fit_intercept=True)
        y = target
    elif case == "neighbors":
        model = KNeighborsClassifier(n_neighbors=5, algorithm="brute", weights="uniform", n_jobs=1)
        y = labels
    elif case == "scale":
        model = StandardScaler()
    elif case == "cluster":
        model = KMeans(
            n_clusters=3, init=train[:3].copy(), n_init=1, max_iter=300,
            tol=0.0, algorithm="lloyd", random_state=0,
        )
    else:
        raise ValueError(f"unknown case {case}")

    predict = model.transform if case == "scale" else model.predict
    start = time.perf_counter_ns()
    model.fit(train, y)
    output = predict(test)
    elapsed = time.perf_counter_ns() - start
    if elapsed <= 0:
        raise ValueError("invalid reference time")
    if case == "scale":
        output = output[:, 0]
    return elapsed, output.tolist()


def compare(case, data, rounds):
    times = {"rattle": [], "sklearn": []}
    max_error = 0.0
    for index in range(rounds):
        order = ("rattle", "sklearn") if index % 2 == 0 else ("sklearn", "rattle")
        samples = {}
        for engine in order:
            if engine == "rattle":
                run = subprocess.run(
                    [WORKER, case, str(len(data[0]))], text=True, stdout=subprocess.PIPE,
                    check=True, timeout=180,
                )
                samples[engine] = parse_worker(run.stdout)
            else:
                samples[engine] = [sklearn_sample(case, data) for _ in range(2)]
            times[engine].append(samples[engine][1][0])
        for trial in (0, 1):
            error = check_predictions(
                case, samples["sklearn"][trial][1], samples["rattle"][trial][1],
            )
            max_error = max(max_error, error)
    return {
        "case": case,
        "max_abs_error": max_error,
        "values_compared": rounds * 2 * HELD_OUT,
        **{name: summarize(values) for name, values in times.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=4096)
    parser.add_argument("--rounds", type=int, default=7)
    parser.add_argument("--cases", choices=CASES, nargs="+", default=CASES)
    parser.add_argument("--smoke", action="store_true", help="check 512 training rows in one round")
    args = parser.parse_args()
    if args.smoke:
        args.size, args.rounds = 512, 1
    if not 5 <= args.size <= 1_000_000:
        parser.error("choose --size between 5 and 1000000")
    if not args.smoke and args.rounds < 5:
        parser.error("choose at least five rounds or use --smoke")
    if len(set(args.cases)) != len(args.cases):
        parser.error("choose each case only once")

    # Set affinity and thread limits before NumPy or scikit-learn loads native code.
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
        "rattle_image": os.environ["RATTLE_IMAGE"] or None,
        "rattle_compiler_sha256": os.environ["RATTLE_COMPILER_SHA256"] or None,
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
    data = dataset(args.size)
    results = []
    for case in args.cases:
        row = compare(case, data, args.rounds)
        results.append(row)
        print(f"{case} checked {row['values_compared']} values, max error {row['max_abs_error']:.3g}",
              file=sys.stderr)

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
