# K-means initialization on data with outliers

Four distant points pulled the default farthest-first fit away from the
four dense groups. Greedy k-means++ with ten starts recovered all four
groups for every seed tested in both libraries. With one start, Rattle
missed one of the 20 cases. Ten starts took more time in both libraries.

[Raw samples and inertia by seed](seeding.json) · [Tested revision c1c36ec](https://github.com/alexvresearch/rattle-machine-learning/tree/c1c36ec649fc7b7b52a69f1f4a4369531794bc3c) · [Rattle worker](seeding.rt) · [Python driver](seeding.py)

| Engine | Initialization | Fit, ms | All groups recovered | Inertia range |
| --- | --- | ---: | ---: | ---: |
| Rattle | Farthest first | 0.0305 (0.0290–0.0342) | 0/1 | 86498.03 |
| scikit-learn | Farthest first | 0.6364 (0.4525–1.0292) | 0/1 | 86498.03 |
| Rattle | Greedy, one start | 0.0587 (0.0477–0.0741) | 19/20 | 16310.02–34178.22 |
| scikit-learn | Greedy, one start | 0.7485 (0.6634–0.9639) | 20/20 | 16310.02 |
| Rattle | Greedy, ten starts | 0.5255 (0.4863–0.5572) | 20/20 | 16310.02 |
| scikit-learn | Greedy, ten starts | 3.3841 (3.3094–5.7434) | 20/20 | 16310.02 |

Fit times show the median and range of seven rounds at seed 0. Quality
checks use seeds 0 through 19. Farthest first uses no random draws, so
its quality check has one result. Rattle's single-start miss was at seed
10. Equal seed values do not synchronize draws between libraries.

## What the check measures

The data consist of four 10-by-10 grids. Points are 0.2 units apart and
the grid origins are 20 units apart. Four outliers occupy the corners
of a square spanning −45 to 65 on both axes. A fit recovers all four groups
if each grid maps to a different cluster and every point on that grid
has the same label. This test ignores the cluster numbering and counts
only the 400 grid points. Inertia sums the squared distances from **all
404 points** to their assigned centers. Lower inertia is better.

Both implementations use Lloyd's algorithm, four centers, zero tolerance
and a 300-iteration limit. Rattle's default picks the first row and then
the farthest remaining rows. The Python driver includes an equivalent
NumPy initializer inside the timer for that case. For the other cases
the driver uses [scikit-learn KMeans](https://scikit-learn.org/1.8/modules/generated/sklearn.cluster.KMeans.html)
with `init="k-means++"` and explicit `n_init` values of 1 and 10.
The [greedy initializer](https://scikit-learn.org/1.8/modules/generated/sklearn.cluster.kmeans_plusplus.html)
tries three candidates for each new center after the first.

Each engine gets a warmup before each timed fit. The order alternates.
Times include estimator construction, initialization, iterations and best
start selection. Process startup, data creation, output and validation
are outside the timer. The driver checks assignments against the centers,
recomputes inertia, requires repeatable fits and verifies that ten starts
retain at least the quality of the first. The [original clustering
benchmark](protocol.md) uses fixed starting centers and skips seeding.

The host was an Apple M4 Pro running Linux x86-64 Docker under Rosetta.
Both engines used guest CPU 7 with one thread per native pool. Rattle
used `-O3 --unproved`. Python 3.12.16 used scikit-learn 1.8.0,
NumPy 2.5.5 and SciPy 1.18.1. On a dataset this small, setup and
validation inside the APIs can account for much of the wall time.
These results cover this synthetic case on this machine.

```sh
./run benchmark --seeding --smoke
./run benchmark --seeding > /tmp/seeding.json
```
