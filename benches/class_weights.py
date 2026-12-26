"""Check weighted classification against scikit-learn without timing.

Install benches/requirements.txt, then run
    ./run benches/class_weights.rt | python3 benches/class_weights.py
"""

import sys
import warnings

import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.utils.class_weight import compute_sample_weight

X = np.array([[2.5, 0.5], [-3, 0], [-2, -1], [0, 2], [-2, 1], [0.5, 3],
              [-1, 0], [-3, 1], [1, 0], [-1, -1], [0, 2.5]])
Y = np.array([91, 4, 4, 7, 4, 7, 4, 4, 91, 4, 7])
BINARY = np.where(Y == 91, 91, 4)
QUERY = np.array([[-2, 1], [0, 2], [2, 0], [0.25, 0.5], [1, 2], [-1, -1], [0, 0]])
ALPHA = 0.5
TOLERANCE = 1e-9


def classifier(mode, y):
    classes = np.unique(y)
    weights = "balanced" if mode == "balanced" else dict(zip(classes, [0.6, 2.25], strict=True))
    total = compute_sample_weight(weights, y).sum()
    # scikit-learn divides loss and gradient by the sum of sample weights.
    # Its Newton solver additionally checks the Newton decrement.
    return LogisticRegression(C=1 / ALPHA, fit_intercept=True, solver="newton-cholesky",
                              class_weight=weights, tol=TOLERANCE / total, max_iter=100)


def check(mode, name, classes, labels, expected):
    np.testing.assert_array_equal(sys.stdin.readline().split(), [mode, name, *map(str, classes)])
    observed = np.loadtxt(sys.stdin, ndmin=2, max_rows=len(QUERY))
    np.testing.assert_equal(observed.shape, (len(QUERY), 1 + expected.shape[1]))
    np.testing.assert_array_equal(observed[:, 0], labels)
    np.testing.assert_allclose(observed[:, 1:], expected, atol=1e-8, rtol=0)
    delta = np.abs(observed[:, 1:] - expected).max()
    print(f"{mode} {name}, {len(QUERY)} labels match, "
          f"maximum absolute probability difference {delta:.3g}")


def compare(mode):
    binary = classifier(mode, BINARY).fit(X, BINARY)
    check(mode, "binary", binary.classes_, binary.predict(QUERY), binary.predict_proba(QUERY)[:, 1:])
    if mode == "balanced":
        # All binary tasks have the same total weight, one per training row.
        ovr = OneVsRestClassifier(classifier(mode, BINARY)).fit(X, Y)
        check(mode, "ovr", ovr.classes_, ovr.predict(QUERY), ovr.predict_proba(QUERY))
    else:
        # Each fixed-weight task has its own total and thus its own tolerance.
        classes = np.unique(Y)
        models = []
        for label in classes:
            target = (Y == label).astype(int)
            models.append(classifier(mode, target).fit(X, target))
        scores = np.column_stack([model.decision_function(QUERY) for model in models])
        probs = np.column_stack([model.predict_proba(QUERY)[:, 1] for model in models])
        check(mode, "ovr", classes, classes[scores.argmax(axis=1)],
              probs / probs.sum(axis=1, keepdims=True))


if __name__ == "__main__":
    print(f"scikit-learn {sklearn.__version__}")
    warnings.simplefilter("error", ConvergenceWarning)
    for mode in ["fixed", "balanced"]:
        compare(mode)
    if sys.stdin.read().strip():
        raise ValueError("Unexpected extra rows")
