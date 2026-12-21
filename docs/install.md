# Install and run

## Try an example with Docker

Use a shell with Git, tar and a Docker engine that can run Linux x86-64 with AVX2.

```sh
git clone https://github.com/alexvresearch/rattle-machine-learning.git
cd rattle-machine-learning
./run
```

The first run pulls the pinned compiler image. The [example](../examples/quickstart.rt)
prints `[0, 1]`. To try new code, put a Rattle file with a `main` function
in `examples/` and pass its path to `./run`. The example runner compiles
with `--unproved` and runs offline in a disposable container.

## Add the library to a Rattle project

Use a [working Rattle Bazel toolchain](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source).
The tested compiler revision is [3237c14](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Keep your application and this checkout in sibling directories.

In your application's `MODULE.bazel`, declare the module.

```starlark
module(name = "sample")

bazel_dep(name = "rattle")
bazel_dep(name = "rattle_machine_learning")
local_path_override(
    module_name = "rattle_machine_learning",
    path = "../rattle-machine-learning",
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

The sample imports `learning`. The core library needs Rattle's standard
library and the included holdout module. Python is used only for the
[comparison](../benchmarks/protocol.md). DataFrame and Parallel are optional
for the [CSV workflow](README.md#use-all-three-libraries).
