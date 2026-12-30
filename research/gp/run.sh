#!/bin/sh
# Keep this research target separate from the learning crate and its public exports.
set -eu
cd "$(dirname "$0")/../.."
. ./toolchain.sh
case "${1-test}" in
    test) python3 -B research/gp/reference.py ;;
    prove) ;;
    *) echo "usage: sh research/gp/run.sh [test|prove]" >&2; exit 2 ;;
esac
fetch_packages
if [ "${1-test}" = test ]; then
    COPYFILE_DISABLE=1 tar -cf - research/gp/src research/gp/tests.rt "$package" |
        with_rattle sh -ec '
            tar --no-same-owner --warning=no-unknown-keyword -xf -
            tar -xf "$1"
            set -- build --unproved --crate-name app --output "$PWD/app" \
                --library-crates core,os,access,heap,global,alloc,std
            for dep in core os access heap global alloc std; do
                set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
            done
            rattle "$@" \
                "matrices=$PWD/linear-algebra/matrices/src/lib.rt,core,os,std" \
                "factors=$PWD/linear-algebra/factors/src/lib.rt,core,os,std,matrices" \
                "gp=$PWD/research/gp/src/lib.rt,core,os,std,matrices,factors" \
                "app=$PWD/research/gp/tests.rt,core,os,std,matrices,gp"
            exec timeout -k 3s 120s "$PWD/app"
        ' sh "$package"
elif [ -n "${RATTLE_SOURCE-}" ]; then
    unpacked=$(mktemp -d)
    trap 'rm -rf "$unpacked"' EXIT
    tar -xf "$package" -C "$unpacked"
    prove_from_source --override_module=rattle_linear_algebra="$unpacked/linear-algebra" //research/gp:gp
else
    COPYFILE_DISABLE=1 tar -cf - MODULE.bazel BUILD.bazel research/gp "$package" |
        with_rattle sh -ec '
            work=$(mktemp -d)
            mkdir "$work/app"
            cd "$work/app"
            tar --no-same-owner --warning=no-unknown-keyword -xf -
            tar -xf "$1" -C "$work"
            cp "$RATTLE_HOME/cache/MODULE.bazel.lock" .
            exec bazel --batch build --override_module=rattle="$RATTLE_HOME/rattle" \
                --override_module=rattle_linear_algebra="$work/linear-algebra" //research/gp:gp
        ' sh "$package"
fi
