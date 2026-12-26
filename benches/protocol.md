# Fit and prediction benchmark

Run these commands at the repository root with Docker available. Leave other
CPU-intensive jobs idle while measuring.

```sh
./run benchmark --smoke
./run benchmark > results.json
./run benchmark --size 8192 --rounds 9 --cases ridge scale > larger.json
```

The smoke check uses 512 training rows and one round. A full run defaults to
4,096 training rows and seven rounds. Choose 5 to 1,000,000 training rows
and at least five rounds. Both engines process a separate set of 256 rows
after each fit.

## Data

The [Python driver](compare.py) and the Rattle executable independently
generate the same six dense features in double precision. Training rows
have indices 0 through `N - 1`. The next 256 rows are held out. For row
`i` and zero-based column `j`, the formulas are

```text
x[j] = ((i * (37 + 13*j) + 17*j*j + ((i*i) % 101) * (j + 3)) % 997) / 997.0
target = 1.5 + 3*x[0] - 2*x[1] + 0.5*x[2] + x[3]*x[4]
label = 1 if x[0] + 0.5*x[1] > x[2] else 0
```

## Workloads

| Case | Operation on both sides | Values checked per fit |
| --- | --- | --- |
| `ridge` | Fit [ridge regression](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.Ridge.html) with alpha 1 and an intercept. Predict the held-out targets. | 256 regression predictions |
| `neighbors` | Fit [five-neighbor classification](https://scikit-learn.org/1.8/modules/generated/sklearn.neighbors.KNeighborsClassifier.html) with brute-force Euclidean search and uniform votes. Predict held-out classes. | 256 class labels |
| `scale` | Fit [standard scaling](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.StandardScaler.html) and transform all six held-out columns. | The 256 values in the first transformed column |
| `cluster` | Fit [Lloyd’s k-means](https://scikit-learn.org/1.8/modules/generated/sklearn.cluster.KMeans.html) once with the first three training rows as centers, zero tolerance and at most 300 iterations. Predict held-out assignments. | 256 cluster indices in the original center order |

## Timing and checks

The driver pins itself and the child process to the same available Linux
CPU. It requests one thread from the BLAS and OpenMP runtimes before
importing NumPy, then checks the reported native thread counts. The
report records the CPU mask, CPU quota when available, host and guest,
package versions, image identifiers, source revision and Rattle binary hash.
With [`RATTLE_SOURCE`](../docs/install.md#use-a-compiler-that-you-built), `rattle_image`
is `null` and `rattle_compiler_sha256` has the digest of your compiler.

Each round runs the two engines in sequence, reversing the order every
round. Python stays loaded. Each Rattle invocation starts a new process.
Both engines perform one warmup, then fit a fresh model and predict on
the entire held-out batch. Each engine times its own fit and prediction
together. Startup, input generation, initial-center preparation, output
formatting and validation stay outside the measured interval.

The worker command is `.work/bench/learn CASE N`. It prints two lines,
warmup first. Each line contains positive elapsed nanoseconds and 256
space-separated values in held-out row order. The driver compares each
value with its scikit-learn counterpart in both lines. Labels and cluster
indices must match exactly. The allowed absolute error for numeric results
is `1e-9 + 1e-9 * abs(reference)`. A different training size may introduce
distance ties or change convergence. A mismatch still fails the run.

Any failed process, timeout, malformed data, non-finite value or comparison
failure stops the run with a nonzero exit status. A successful full run
reports raw sample times in nanoseconds, the median and range for each
engine, the number of values compared and the largest absolute discrepancy.
Warmup times are excluded. These measurements cover one fit and a fixed
batch of predictions. They do not measure model quality or file I/O.
