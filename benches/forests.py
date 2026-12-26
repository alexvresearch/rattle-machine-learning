"""Interleave two Rattle revisions and scikit-learn on identical forest tasks."""
import argparse
import ast
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from compare import HELD_OUT, summarize
from timing import environment, finish
from workflows import (
    WORKER, check_sample, parse_worker, prepare, sklearn_sample, validate, workflow_data,
)

BASE = Path(".work/bench/baseline")
PROFILES = [("standard", 4096), ("skewed", 16384), ("distinct", 16384)]


def dataset(n, profile):
    if profile != "distinct":
        return workflow_data(n, profile == "skewed")
    import numpy as np

    rows, _, _ = workflow_data(n, False)
    i = np.arange(len(rows))[:, None]
    j = np.arange(6)
    rows += ((i * 7907 + 23 * j) % 1048576) / (1048576.0 * 997.0)
    if any(len(np.unique(column)) != len(rows) for column in rows.T):
        raise ValueError("expected distinct feature values")
    a, b, c, d, e = rows[:, :5].T
    return rows, 1.5 + 3 * a - 2 * b + 0.5 * c + d * e, (a + 0.5 * b > c).astype(np.int64)


def compare(case, profile, n, rounds, data):
    batches, truth = prepare(case, n, *data, profile == "skewed")
    args = [case, str(n)]
    if profile != "standard":
        args.append("--" + profile)
    workers = {"baseline": BASE, "rattle": WORKER}
    # Check full snapshots in separate invocations outside timed samples.
    snapshots = [subprocess.check_output([path, *args, "--bytes"], timeout=180) for path in workers.values()]
    if snapshots[0] != snapshots[1]:
        raise ValueError(f"{case} {profile} changed the fitted forest")
    encoded = bytes(ast.literal_eval(snapshots[0].decode("ascii")))
    if not encoded.startswith(b"RFC1" if case == "forest" else b"RFR1"):
        raise ValueError("missing model snapshot")
    engines = ["baseline", "rattle", "sklearn"]
    samples = {engine: [] for engine in engines}
    outputs = {}
    for r in range(rounds):
        first = r % 3
        for engine in engines[first:] + engines[:first]:
            if engine == "sklearn":
                pair = [sklearn_sample(case, batches) for _ in range(2)]
            else:
                stdout = subprocess.check_output([workers[engine], *args], timeout=180, text=True)
                pair = parse_worker(stdout)
            for sample in pair:
                check_sample(case, sample)
                if sample.predictions != outputs.setdefault(engine, sample.predictions):
                    raise ValueError(f"{case} {profile} changed across runs of {engine}")
            samples[engine].append(pair[1])
    if outputs["baseline"] != outputs["rattle"]:
        raise ValueError("held-out predictions changed from the baseline")
    result = {
        "case": case, "profile": profile, "size": n,
        "snapshot_bytes": len(encoded), "snapshot_sha256": hashlib.sha256(encoded).hexdigest(),
        **validate(case, truth, outputs["rattle"], outputs["sklearn"]),
    }
    for name, trials in samples.items():
        result[name] = {
            "fit": summarize([s.first_ns for s in trials]),
            "predict": summarize([s.second_ns for s in trials]),
            "combined": summarize([s.first_ns + s.second_ns for s in trials]),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    report = environment(WORKER)
    rounds = 1 if args.smoke else 9
    report.update(baseline=os.environ["BASELINE"], baseline_rattle_image=os.environ["BASELINE_RATTLE_IMAGE"],
                  baseline_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
                  rounds=rounds, held_out=HELD_OUT, results=[])
    for profile, size in PROFILES:
        n = 512 if args.smoke else size
        data = dataset(n, profile)
        for case in ["forest", "regression"]:
            report["results"].append(compare(case, profile, n, rounds, data))
            print(f"{case} {profile} {n} rows matched baseline snapshots and predictions", file=sys.stderr)
    finish(report)
    if args.smoke:
        print("forest checks passed")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
