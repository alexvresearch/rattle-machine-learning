"""Check the multiclass example against scikit-learn, without timing it.

Install benches/requirements.txt, then run
    ./run examples/multiclass.rt | python3 benches/multiclass.py
"""

import sys
import warnings

import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

X = np.array([[3, 0], [2, 1], [2, -1], [-2, 0], [-3, 1], [-2, -1],
              [0, 3], [0, 4], [1, 3]], dtype=float)
Y = np.array([91, 91, 91, 4, 4, 4, 17, 17, 17])
QUERY = np.array([[-1, 1], [0, 2], [1, 0], [0, 0], [2, 3]], dtype=float)
ALPHA = 0.5
TOLERANCE = 1e-9


def main():
    # The Rattle tolerance bounds the summed gradient. The reference solver
    # works with a mean loss, so scale the gradient threshold by sample count.
    binary = LogisticRegression(C=1 / ALPHA, fit_intercept=True, solver="newton-cholesky",
                                tol=TOLERANCE / len(Y), max_iter=100)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        model = OneVsRestClassifier(binary).fit(X, Y)
    expected_header = ["prediction"] + [f"p({label})" for label in model.classes_]
    np.testing.assert_array_equal(sys.stdin.readline().split(), expected_header)
    observed = np.loadtxt(sys.stdin, ndmin=2)
    np.testing.assert_equal(observed.shape, (len(QUERY), len(model.classes_) + 1))
    np.testing.assert_array_equal(observed[:, 0], model.predict(QUERY))
    expected = model.predict_proba(QUERY)
    np.testing.assert_allclose(observed[:, 1:], expected, atol=1e-8, rtol=0)
    error = np.abs(observed[:, 1:] - expected).max()
    print(f"scikit-learn {sklearn.__version__}, {len(QUERY)} labels match, "
          f"maximum absolute probability difference {error:.3g}")


if __name__ == "__main__":
    main()
