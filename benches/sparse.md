# Fits on sparse one-hot rows

200,000 rows with four categories of 5,000 values each and one number.
That is 20,001 columns and five stored cells per row. A dense table of
64-bit floats would take 32 GB.

| Fit | Rattle | scikit-learn 1.8.0 |
| --- | ---: | ---: |
| Ridge | 67 ms | 120 ms with `sparse_cg` |
| Binary logistic | 244 ms | 274 ms with `newton-cg`, 3,490 ms with `lbfgs` |

The two libraries agree to about 1e-8. Both ran on one thread in x86-64
Linux Docker through Rosetta on an Apple M4 Pro. The data is synthetic,
and the timers cover the fit alone. Rattle used `-O3 --unproved`.

Build [the Rattle side](sparse_fit.rt) with `./run build-sparse > sparse_fit`
and run it on Linux. Run [the scikit-learn side](sparse_fit.py) with
`python3 benches/sparse_fit.py`.
