#!/bin/sh
# Resolve published sources with Git. The compiler and example run offline.
set -eu
cd "$(dirname "$0")/../.."
image=$(sed -n 's/^image=//p' run)
mkdir -p .work/links

snapshot() {
    project=$1
    revision=$2
    shift 2
    checkout="../$project"
    if ! git -C "$checkout" cat-file -e "$revision^{commit}" 2>/dev/null; then
        checkout=".work/links/$project.git"
        if ! test -d "$checkout"; then git init -q --bare "$checkout"; fi
        if ! git -C "$checkout" cat-file -e "$revision^{commit}" 2>/dev/null; then
            git -C "$checkout" fetch -q --depth=1 "https://github.com/alexvresearch/$project.git" "$revision"
        fi
    fi
    git -C "$checkout" archive --prefix="$project/" "$revision" "$@" > ".work/links/$project.tar"
}

snapshot rattle-dataframe a4267de554d44ce812761d25c24771edf348a535 src
snapshot rattle-parallel 627475c5dbdb7f38cf2d1c8ac1ef0fa949f4d62a src layout/src gather/src
COPYFILE_DISABLE=1 tar -cf - src holdout/src examples/integrations/train.rt examples/integrations/parts.csv \
    .work/links/rattle-dataframe.tar .work/links/rattle-parallel.tar |
    docker run --rm -i --network none --cap-drop ALL --platform linux/amd64 "$image" sh -ec '
        tar --no-same-owner --warning=no-unknown-keyword -xf -
        tar -xf .work/links/rattle-dataframe.tar
        tar -xf .work/links/rattle-parallel.tar
        compiler=$RATTLE_HOME/rattle/compiler
        lib=$PWD/rattle-parallel
        set -- build --unproved --crate-name app --output /tmp/app \
            --library-crates core,os,access,heap,global,alloc,std
        for dep in core os access heap global alloc std; do
            set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
        done
        rattle "$@" \
            "limits=$compiler/limits/src/lib.rt,core,os,std" \
            "pool=$compiler/pool/src/lib.rt,core,os,std,limits" \
            "layout=$lib/layout/src/lib.rt,core,os,std" \
            "gather=$lib/gather/src/lib.rt,core,os,std" \
            "parallel=$lib/src/lib.rt,core,os,std,pool,layout,gather" \
            "dataframe=$PWD/rattle-dataframe/src/lib.rt,core,os,std" \
            "holdout=$PWD/holdout/src/lib.rt,core,os,std" \
            "learning=$PWD/src/lib.rt,core,os,std,holdout" \
            "app=$PWD/examples/integrations/train.rt,core,os,std,learning,parallel,dataframe"
        exec timeout -k 3s 120s /tmp/app
    '
