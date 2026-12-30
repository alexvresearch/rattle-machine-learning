# Predict one value with a Gaussian process

Use this research target on main if you already have covariances for
1 to 256 observations and need a **mean and a latent variance** at one
new point. The model has a zero prior mean. For a known nonzero mean,
subtract it from the observations and add the query mean back afterwards.
The target is separate from the released `learning` crate.

## A two-observation calculation

```rust
use gp::posterior;

let training = [4.0, 2.0,
                2.0, 5.0];
let targets = [6.0, -2.0];
let cross = [2.0, 1.0];
let (mean, variance) = posterior(&training, &targets, &cross, 2.0).unwrap();
assert!((mean - 3.0).abs() < 1e-12);
assert!((variance - 1.0).abs() < 1e-12);
```

Here the cross covariance is half the first column of the training
matrix. Solving for it gives weights `[0.5, 0]`. The weighted observation
is 3 and the prior variance drops by 1. The [test program](tests.rt)
checks this calculation and the numerical cases below.

## Supply the covariance

Choose a kernel and keep the training rows, observations and cross
covariances in the same order. For example, the [reference](reference.py)
uses a unit-amplitude squared exponential kernel with length scale
`ell > 0` on scalar inputs.

```text
k(x,z) = exp(-0.5 * ((x-z)/ell)^2)
A[i,j] = k(x[i], x[j]) + (noise_variance if i == j else 0)
c[i]   = k(x[i], query)
prior  = k(query, query)
```

Pass the full row-major matrix `A`, the observations `y`, the vector
`c` and the scalar `prior`. Include observation noise **once** on the
training diagonal. The function does no kernel fitting or regularization.
For a new noisy observation add its independent noise variance to a valid
latent variance after the call.

The lower triangle of `A` defines the symmetric matrix. No symmetry check
compares it with the upper triangle. One Cholesky factorization supports
two solves, first for `A u = y`, then for `A v = c`. The result is
`(dot(c, u), prior - dot(c, v))`. Each dot product accumulates in order.

## Handle failures and uncertain results

| Result | Interpretation |
| --- | --- |
| `Error::Shape` | The count is outside 1–256, the cross vector has a different length or the matrix has a different number of cells from `n * n`. These checks precede the matrix copy. |
| `Error::NotPositive` | The factorization found a nonpositive or nonfinite pivot. Identical observations with zero noise can make the covariance singular. Revisit the noise model or the duplicated inputs. |
| `Error::NonFinite` | The computed mean or variance is nonfinite. Inspect the scales and conditioning. |
| Finite negative variance | The function returns the raw difference. Check that the query and training covariances form a valid joint model and examine roundoff before taking a square root. |

The input bound permits at most 65,536 doubles in a dense matrix,
512 KiB of values at the limit. The caller owns the original inputs.
The matrix copy, factor, transposed workspace and solve vectors also
require memory. The limit is per matrix. A fresh prediction costs cubic
time for the factorization and quadratic space.

## Reproduce the checks

From the Machine Learning checkout, run the two commands with the
[repository toolchain](../../toolchain.sh) and Python 3.

```sh
sh research/gp/run.sh test
sh research/gp/run.sh prove
```

The test first regenerates the expected program in memory and compares
it to the checked-in file. The independent Python solver uses pivoted
Gaussian elimination on the same rounded binary64 inputs, with 90 and
130 decimal digits. Its eight cases cover a hand calculation, a changed
upper triangle, an inconsistent prior, ordinary and repeated inputs,
noise variance 1e-10 at a repeat and length scales 1e-3 and 1e6. The
tolerances use first-order sensitivity. The Rattle caller also checks
singular and indefinite matrices, the 256 and 257 boundaries, length
errors and nonfinite results.

The proof target is `//research/gp:gp`. Its [contract](src/lib.rt)
and [arithmetic specification](specs/Lib.antt) describe the finite
returned pair and the reasons for refusal, using the pinned Linear Algebra
factor and solve contracts. The proof describes rounded operations.
The numerical comparisons check accuracy only for these inputs. Neither
establishes a general bound on rounding error or validates a caller’s
choice of kernel.
