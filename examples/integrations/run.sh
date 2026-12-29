#!/bin/sh
# Resolve published sources with Git. The compiler and example run offline.
set -eu
. "$(dirname "$0")/../../toolchain.sh"
cd "$(dirname "$0")/../.."
. ./crates.sh
case "${1-train}" in
    train)
        frame=aafc03bde613f8493f01a4a024314c98a634fe70
        parallel=278191467d9c008f739502002d8f487b140d3ad3
        entry=examples/integrations/train.rt
        set -- examples/integrations/parts.csv
        ;;
    forecast)
        frame=b24ac41580ed9272b56ddbc02e6c6eb18f4808e9
        parallel=c122ac372e23176e9cbf4382ac66cf694b437bba
        entry=examples/integrations/forecast/main.rt
        fixtures=examples/integrations/forecast
        set -- "$fixtures/hours.csv" "$fixtures/counts.csv" "$fixtures/upcoming.csv"
        ;;
    scoring)
        frame=d575b16e92a823c17772a0c3848bf2c3d63da4dd
        parallel=c122ac372e23176e9cbf4382ac66cf694b437bba
        entry=examples/integrations/scoring/main.rt
        fixtures=examples/integrations/scoring
        set -- "$fixtures/homes.csv" "$fixtures/upcoming.csv"
        ;;
    *) echo "Usage: sh examples/integrations/run.sh [train|forecast|scoring]" >&2; exit 2 ;;
esac
mkdir -p .work/links
fetch_packages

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

snapshot rattle-dataframe "$frame" \
    crates.sh src lz4/src zstd/src dataframe_calendar/src dataframe_codecs/src \
    dataframe_floats/src dataframe_frame/src dataframe_texts/src
snapshot rattle-parallel "$parallel" \
    src layout/src mapping/src inplace/src owning/src searching/src sorting/src streams/src
COPYFILE_DISABLE=1 tar -cf - crates.sh src $sources "$entry" "$@" \
    .work/links/rattle-dataframe.tar .work/links/rattle-parallel.tar "$package" |
    with_rattle sh -ec '
        tar --no-same-owner --warning=no-unknown-keyword -xf -
        . ./crates.sh
        tar -xf .work/links/rattle-dataframe.tar
        tar -xf .work/links/rattle-parallel.tar
        tar -xf "$1"
        entry=$2
        compiler=$RATTLE_HOME/rattle/compiler
        lib=$PWD/rattle-parallel
        set -- build --unproved --crate-name app --output "$PWD/app" \
            --library-crates core,os,access,heap,global,alloc,std
        for dep in core os access heap global alloc std; do
            set -- "$@" "$dep=$RATTLE_HOME/lib/std/$dep/$dep.rti"
        done
        rattle "$@" \
            "limits=$compiler/limits/src/lib.rt,core,os,std" \
            "pool=$compiler/pool/src/lib.rt,core,os,std,limits" \
            "layout=$lib/layout/src/lib.rt,core,os,std" \
            "mapping=$lib/mapping/src/lib.rt,core,os,std,pool" \
            "inplace=$lib/inplace/src/lib.rt,core,os,std,pool" \
            "owning=$lib/owning/src/lib.rt,core,os,std,pool,inplace" \
            "searching=$lib/searching/src/lib.rt,core,os,std,pool,layout" \
            "sorting=$lib/sorting/src/lib.rt,core,os,std,pool,inplace" \
            "streams=$lib/streams/src/lib.rt,core,os,std,pool,mapping" \
            "parallel=$lib/src/lib.rt,core,os,std,pool,layout,mapping,inplace,owning,searching,sorting,streams" \
            $(cd rattle-dataframe && . ./crates.sh && links) \
            $(links) \
            "app=$PWD/$entry,core,os,std,learning,parallel,dataframe"
        case "$entry" in
            */train.rt) exec timeout -k 3s 120s "$PWD/app" ;;
        esac
        program="$PWD/app"
        cd "$(dirname "$entry")"
        timeout -k 3s 120s "$program" train
        case "$entry" in
            */forecast/*) needed="orders.rml upcoming.csv counts.csv" ;;
            *) needed="rent.rml upcoming.csv" ;;
        esac
        mkdir fresh
        cp $needed fresh/
        cd fresh
        exec timeout -k 3s 120s "$program" score
    ' sh "$package" "$entry"
