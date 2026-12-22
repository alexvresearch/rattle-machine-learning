# Training, prediction and model snapshots

[Protocol](workflows.md) · [Rattle program](workflows.rt) · [Python driver](workflows.py) · [Other benchmarks](README.md)

These measurements used [1030351](https://github.com/alexvresearch/rattle-machine-learning/tree/10303516675a7ddc4d79d63a6f591c9f1642303b).
See the [updated forest comparison](forests.md) for the newer batch fit.

Rattle had lower median batch prediction times in all four prediction
workloads at both sizes. The fit results depended on the input. On the
larger, skewed data, scikit-learn trained both forests and the four rolling
ridge models faster. Rattle fitted the mixed pipeline faster at both sizes.

These runs used one logical CPU in x86-64 Linux Docker on an Apple M4 Pro
with Rosetta. Translation can affect the engines differently. The times
describe this setup. Native x86-64 results remain unmeasured.

## Reading the tables

- Times are **median milliseconds (minimum–maximum)** over seven alternating
  rounds. Each round used one warmup and one measured sample per engine.
  Lower is faster. Neither timing run overlapped another Docker build.
- Training uses six features for the forests and rolling fits. The mixed
  pipeline takes two numeric columns and one string column. Prediction
  covers 256 held-out rows. Rolling ridge uses four fits on windows half
  the stated input size and four predictions of 64 rows each.
- Each engine uses its public API. The Rattle worker used `-O3 --unproved`.
  Python 3.12.16 used scikit-learn 1.8.0, NumPy 2.5.5 and SciPy 1.18.1.
  Both engines ran on guest CPU 7. BLAS and OpenMP reported one thread.
  The JSON files include all samples, image digests and CPU settings.
- The [input formulas and timing boundaries](workflows.md) are the same
  for both engines. The second run changes both the row count and the
  feature distribution. The tables cannot isolate the cost of either change.
- Accuracy and root mean squared error (RMSE) are computed on the 256
  distinct test rows. The final column counts label disagreements or lists
  the maximum absolute prediction difference. Checks across warmups and
  timed repeats cover 17,920 prediction pairs per input.

## 4,096 rows before the test period

[Raw samples](workflows.json) · [Revision 1030351](https://github.com/alexvresearch/rattle-machine-learning/tree/10303516675a7ddc4d79d63a6f591c9f1642303b)

| Operation | Rattle, ms | scikit-learn, ms |
| --- | ---: | ---: |
| Forest classification · fit | 21.6082 (21.4435–22.4480) | 27.5691 (27.1853–33.8296) |
| Forest regression · fit | 37.5901 (37.4820–38.3370) | 37.5261 (37.3834–38.6803) |
| Mixed columns and ridge · fit | 1.0318 (1.0163–1.0903) | 2.6663 (2.5519–2.8609) |
| Rolling ridge, four windows · fit | 1.1395 (1.1196–1.1675) | 1.5279 (1.4780–1.5716) |
| Forest classification · predict | 0.0823 (0.0778–0.0893) | 0.7640 (0.7178–0.9223) |
| Forest regression · predict | 0.1039 (0.0918–0.1233) | 0.8793 (0.8022–0.9353) |
| Mixed columns and ridge · predict | 0.0262 (0.0255–0.0316) | 0.7168 (0.6728–0.9129) |
| Rolling ridge, four windows · predict | 0.0028 (0.0027–0.0031) | 0.1665 (0.1523–0.1728) |
| Tree snapshot · save | 0.0024 (0.0019–0.0034) | 0.0732 (0.0544–0.1300) |
| Tree snapshot · load | 0.0039 (0.0034–0.0062) | 0.0653 (0.0453–0.1300) |

| Held-out check | Rattle | scikit-learn | Difference between engines |
| --- | ---: | ---: | ---: |
| Forest classification accuracy | 100.00% | 100.00% | 0 of 256 labels |
| Forest regression RMSE | 0.10406 | 0.08268 | max 0.43 |
| Mixed columns and ridge RMSE | 0.27398 | 0.27398 | max 1.84e-14 |
| Rolling ridge, four windows RMSE | 0.08896 | 0.08896 | max 1.42e-14 |
| Tree snapshot accuracy | 99.22% | 99.22% | 0 of 256 labels |
| Stored bytes per tree | 2,845 | 11,446 | 8,601 bytes |

## 16,384 rows with skewed features

[Raw samples](skewed.json) · [Revision 1030351](https://github.com/alexvresearch/rattle-machine-learning/tree/10303516675a7ddc4d79d63a6f591c9f1642303b)

| Operation | Rattle, ms | scikit-learn, ms |
| --- | ---: | ---: |
| Forest classification · fit | 83.2411 (83.0195–84.0782) | 75.6843 (74.7011–78.0499) |
| Forest regression · fit | 132.8188 (132.4367–133.7067) | 104.5595 (104.2750–106.8579) |
| Mixed columns and ridge · fit | 4.1071 (4.0441–4.3003) | 5.8173 (5.7310–7.0765) |
| Rolling ridge, four windows · fit | 4.6916 (4.6443–4.7744) | 2.3112 (2.2604–2.4889) |
| Forest classification · predict | 0.1006 (0.0956–0.1062) | 0.8847 (0.7882–1.0289) |
| Forest regression · predict | 0.1038 (0.0964–0.1063) | 0.9448 (0.8531–1.0988) |
| Mixed columns and ridge · predict | 0.0295 (0.0270–0.0301) | 0.7203 (0.6973–1.0320) |
| Rolling ridge, four windows · predict | 0.0030 (0.0028–0.0033) | 0.1770 (0.1645–0.2952) |
| Tree snapshot · save | 0.0040 (0.0023–0.0048) | 0.1210 (0.0757–0.1555) |
| Tree snapshot · load | 0.0076 (0.0044–0.0089) | 0.0979 (0.0609–0.1361) |

| Held-out check | Rattle | scikit-learn | Difference between engines |
| --- | ---: | ---: | ---: |
| Forest classification accuracy | 100.00% | 98.44% | 4 of 256 labels |
| Forest regression RMSE | 0.10365 | 0.10544 | max 0.241 |
| Mixed columns and ridge RMSE | 0.19539 | 0.19539 | max 5.33e-14 |
| Rolling ridge, four windows RMSE | 0.05561 | 0.05561 | max 1.42e-14 |
| Tree snapshot accuracy | 99.61% | 99.61% | 0 of 256 labels |
| Stored bytes per tree | 4,099 | 15,126 | 11,027 bytes |

## Interpreting the results

The mixed and rolling ridge predictions agreed within `5.34e-14` on both
inputs. The two forest classifiers agreed on the smaller input and differed on
four labels on the larger input. Forest regression had higher RMSE in
Rattle on the smaller input and slightly lower RMSE on the larger one.
The seeds fix each engine's draws separately. With only one seed and
synthetic data, these scores cannot establish which model generalizes better.

The classification tree retained every prediction across a save and reload
in each engine. Rattle saved a typed tree snapshot and scikit-learn used
Python pickle protocol 5. Each engine trained its own tree. The formats
include different metadata, and the trees can contain different numbers
of nodes. Snapshot times cover in-memory conversion only.

## Reproduce

Run with Docker available and other CPU-intensive work idle. Redirect the
reports outside the tracked benchmark directory to keep the revision clean.

```sh
./run benchmark --workflows --smoke
./run benchmark --workflows > /tmp/workflows.json
./run benchmark --workflows --size 16384 --skewed > /tmp/skewed.json
```
