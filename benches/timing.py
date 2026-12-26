"""Pin all benchmark engines to the same CPU and record the runtime."""
import hashlib
import os
import platform
from pathlib import Path


def environment(worker):
    cpus = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpus[-1]})
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
        os.environ[variable] = "1"
    import numpy
    import scipy
    import sklearn

    quota = Path("/sys/fs/cgroup/cpu.max")
    return {
        "revision": os.environ["REVISION"],
        "host": os.environ["HOST_CPU"],
        "guest": f"{platform.machine()} Linux {platform.release()}",
        "rattle_image": os.environ["RATTLE_IMAGE"] or None,
        "rattle_compiler_sha256": os.environ["RATTLE_COMPILER_SHA256"] or None,
        "python_image": os.environ["PYTHON_IMAGE"],
        "worker_sha256": hashlib.sha256(worker.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "available_cpus": cpus,
        "cpus": sorted(os.sched_getaffinity(0)),
        "cpu_max": quota.read_text().strip() if quota.is_file() else None,
        "load_before": os.getloadavg(),
    }


def finish(report):
    from threadpoolctl import threadpool_info
    pools = threadpool_info()
    if any(pool["num_threads"] != 1 for pool in pools):
        raise RuntimeError(f"unexpected thread allocation {pools}")
    report["thread_pools"] = [
        {k: pool[k] for k in ("internal_api", "version", "num_threads")} for pool in pools
    ]
    report["load_after"] = os.getloadavg()
