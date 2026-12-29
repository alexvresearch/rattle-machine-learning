"""The data and fits of sparse_fit.rt with scikit-learn."""
import time
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression, Ridge

rows, field, mask = 200_000, 5_000, 2**64 - 1
seed = 88172645463325252


def draw():
    global seed
    seed ^= (seed << 13) & mask
    seed ^= seed >> 7
    seed ^= (seed << 17) & mask
    return seed


columns, values, y = [], [], []
for _ in range(rows):
    total = 0.0
    for f in range(4):
        s = draw()
        level = min((s >> 20) % field, (s >> 40) % field)
        columns.append(f * field + level)
        values.append(1.0)
        total += (level * 37 + f * 11) % 100 / 50.0 - 1.0
    s = draw()
    hours = (s >> 20) % 1000 / 500.0
    columns.append(4 * field)
    values.append(hours)
    y.append(total + (hours + (s >> 40) % 1000 / 500.0 - 2.0))
x = csr_matrix((values, columns, np.arange(rows + 1) * 5), shape=(rows, 4 * field + 1))
y = np.array(y)
start = time.perf_counter()
m = Ridge(alpha=1.0, solver="sparse_cg", tol=1e-8, max_iter=5000).fit(x, y)
print(f"ridge {1000 * (time.perf_counter() - start):.0f} ms, {m.intercept_:.10f} {m.coef_[-1]:.10f}")
for solver in ["newton-cg", "lbfgs"]:
    start = time.perf_counter()
    m = LogisticRegression(C=1.0, solver=solver, tol=1e-8, max_iter=1000).fit(x, y > 0)
    print(f"logistic {solver} {1000 * (time.perf_counter() - start):.0f} ms, {m.intercept_[0]:.10f} {m.coef_[0, -1]:.10f}")
