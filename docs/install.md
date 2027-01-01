# Install and run

## Try an example with Docker

Use Git, tar and Docker with Linux x86-64 and AVX2 support. On Apple silicon
the Linux container runs under translation. The community macOS port is untested.

```sh
git clone --branch v0.6.0 https://github.com/alexvresearch/rattle-machine-learning.git
cd rattle-machine-learning
./run
```

The first run pulls the pinned compiler image. The [example](../examples/quickstart.rt)
prints `[0, 1]`. To try new code, put a Rattle file with a `main` function
in `examples/` and pass its path to `./run`. The example runner compiles
with `--unproved` and runs offline in a disposable container.

## Use a compiler that you built

By default `./run` uses a [container image](https://github.com/rattle-tools/rattle-toolchain)
that the Rattle community built from
[anthropics/rattle at 3237c14](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
You don't have to trust that build. Bootstrap the compiler from the same
revision and point `RATTLE_SOURCE` at the checkout. Programs, tests and proofs
then run without Docker. The [benchmarks](../benches/protocol.md) still need it for Python.

This needs x86-64 Linux with AVX2. The [bootstrap](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source)
takes four to six hours on 12 cores and needs 32 GiB of memory, rustup, gcc
and Bazelisk installed as `bazel`.

```sh
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)
export RATTLE_SOURCE=$PWD/rattle
```

This path was tested with the official source at that revision and the compiler
binary from the image. The full bootstrap has not been run for this library.

From this repository, run a program and check the proofs.

```sh
./run
./run prove
```

`RATTLE_SOURCE` needs 0.4.0 or later. The first run also compiles the
standard library, and the first proof check covers the logic and the
standard library too.

## Add the library to a Rattle project

Use a [working Rattle Bazel toolchain](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source).
The tested compiler revision is [3237c14](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Keep your application, this checkout and a checkout of the
[linear algebra library](https://github.com/alexvresearch/rattle-linear-algebra)
in sibling directories. To match the default build of the development
version, use the commit pinned in [toolchain.sh](../toolchain.sh).

```sh
git clone https://github.com/alexvresearch/rattle-linear-algebra.git
git -C rattle-linear-algebra checkout --detach eb08d564bb985d5bd4e84614e75591936527bed7
```

For the Machine Learning v0.6.0 release, use the Linear Algebra v0.2.1
tag instead. Running `./run` without `LINEAR_ALGEBRA_SOURCE` selects
the pinned dependency automatically.

In your application's `MODULE.bazel`, declare both modules.

```starlark
module(name = "sample")

bazel_dep(name = "rattle")
bazel_dep(name = "rattle_machine_learning", version = "0.6.0")
local_path_override(
    module_name = "rattle_machine_learning",
    path = "../rattle-machine-learning",
)
local_path_override(
    module_name = "rattle_linear_algebra",
    path = "../rattle-linear-algebra",
)
```

In `BUILD.bazel`, depend on the public library target.

```starlark
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "sample",
    proved = False,
    deps = [
        "@rattle_machine_learning//:learning",
        "@rattle//library/std",
    ],
)
```

Set `RATTLE_MODULE` to the absolute path of the upstream `rattle/` directory
that contains its `MODULE.bazel`. From an empty sample application with the
two files above, run the following commands.

```sh
mkdir -p src
cp ../rattle-machine-learning/examples/quickstart.rt src/main.rt
bazel build --override_module=rattle="$RATTLE_MODULE" //:sample
./bazel-bin/sample
```

The sample imports `learning`. The library uses Rattle's standard library,
the linear algebra library and the crates in this repository. Run `./run prove` to check its
[contracts](../CONTRIBUTING.md#proof-coverage). A project of your own can also
be proved. If it has its own model types, each `predict` must return one value
per row.

Only the [CSV workflows](README.md#use-all-three-libraries) need DataFrame and
Parallel. Their [runner](../examples/integrations/run.sh) uses the pinned commits from
sibling checkouts or fetches them with Git.

The [benchmark comparisons](../benches/protocol.md) use Python. For
`./run benchmark --forests`, use a full Git clone. The comparison reads
an earlier implementation from Git history, which the source archive omits.
