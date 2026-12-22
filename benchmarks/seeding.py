"""Check fit latency and clustering quality on four grids and four outliers."""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

from compare import summarize
from timing import environment, finish

WORKER = Path(".work/bench/seeding")
MODES = ("farthest", "1", "10")


def sample(x, ns, inertia, iterations, centers, labels):
    import numpy as np

    if ns <= 0 or not 1 <= iterations <= 300 or len(labels) != len(x):
        raise ValueError("missing fit or invalid dimensions")
    if set(labels) != set(range(4)) or not np.isfinite(centers).all():
        raise ValueError("expected four occupied, finite centers")
    distances = np.square(x[:, None, :] - centers).sum(axis=2)
    chosen = distances[np.arange(len(x)), labels]
    if not np.allclose(chosen, distances.min(axis=1), atol=1e-10, rtol=1e-12):
        raise ValueError("assignment is not to a nearest center")
    if not math.isclose(float(chosen.sum()), inertia, rel_tol=1e-10):
        raise ValueError("inertia disagrees with assignments")
    grids = len(set(labels[:4])) == 4 and all(labels[i] == labels[i % 4] for i in range(400))
    return ns, inertia, iterations, grids, labels


def rattle_pair(x, mode, seed):
    import numpy as np

    lines = subprocess.check_output([WORKER, mode, str(seed)], text=True, timeout=60).splitlines()
    pair = []
    if len(lines) != 2:
        raise ValueError("expected warmup and measured fit")
    for line in lines:
        ns, loss, steps, *data = line.split()
        centers = np.array(data[:8], dtype=float).reshape(4, 2)
        pair.append(sample(x, int(ns), float(loss), int(steps), centers, list(map(int, data[8:]))))
    return pair


def farthest(x):
    """Reproduce Rattle's default starting rule with NumPy inside the timer."""
    import numpy as np

    ids = [0]
    best = np.full(len(x), np.inf)
    for _ in range(3):
        best = np.minimum(best, np.square(x - x[ids[-1]]).sum(axis=1))
        ids.append(int(best.argmax()))
    return x[ids]


def sklearn_fit(x, mode, seed):
    from sklearn.cluster import KMeans

    start = time.perf_counter_ns()
    init = farthest(x) if mode == "farthest" else "k-means++"
    starts = 1 if mode == "farthest" else int(mode)
    model = KMeans(n_clusters=4, init=init, n_init=starts, max_iter=300, tol=0.0,
                   algorithm="lloyd", random_state=seed).fit(x)
    ns = time.perf_counter_ns() - start
    return sample(x, ns, float(model.inertia_), int(model.n_iter_),
                  model.cluster_centers_, model.labels_.tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    report = environment(WORKER)
    import numpy as np

    x = np.array([[(i // 4 % 10) * 0.2 + (i % 2) * 20.0,
                   (i // 40) * 0.2 + (i % 4 // 2) * 20.0] for i in range(400)] +
                 [[-45, -45], [65, -45], [-45, 65], [65, 65]], dtype=np.float64)
    seeds = 2 if args.smoke else 20
    rounds = 1 if args.smoke else 7
    report.update(rows=len(x), seeds=seeds, rounds=rounds, timed_seed=0, results=[])
    previous = {}
    for mode in MODES:
        result = {"mode": mode}
        for engine in ("rattle", "sklearn"):
            result[engine] = {"inertia": [], "iterations": [], "grid_recoveries": 0}
        times = {"rattle": [], "sklearn": []}
        for seed in range(1 if mode == "farthest" else seeds):
            for r in range(rounds if seed == 0 else 1):
                order = ("rattle", "sklearn") if r % 2 == 0 else ("sklearn", "rattle")
                for engine in order:
                    if engine == "rattle":
                        pair = rattle_pair(x, mode, seed)
                    else:
                        pair = [sklearn_fit(x, mode, seed) for _ in range(2)]
                    for trial in pair:
                        key = (engine, mode, seed)
                        if previous.setdefault(key, trial[1:]) != trial[1:]:
                            raise ValueError(f"non-reproducible result for {key}")
                    ns, loss, steps, recovered, _ = pair[1]
                    if seed == 0:
                        times[engine].append(ns)
                    if r == 0:
                        result[engine]["inertia"].append(loss)
                        result[engine]["iterations"].append(steps)
                        result[engine]["grid_recoveries"] += int(recovered)
                    if mode == "10" and loss > previous[engine, "1", seed][0] + 1e-8:
                        raise ValueError(f"{engine} lost its first solution")
        for engine in times:
            result[engine]["fit"] = summarize(times[engine])
        if mode == "farthest" and not math.isclose(*[result[e]["inertia"][0] for e in times], rel_tol=1e-10):
            raise ValueError("farthest-first fits disagree")
        report["results"].append(result)
    finish(report)
    if args.smoke:
        print("farthest-first and greedy k-means++ checks passed")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
