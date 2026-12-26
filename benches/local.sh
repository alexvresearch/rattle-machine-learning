#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export COPYFILE_DISABLE=1
python=python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
. ./crates.sh
. ./toolchain.sh
rattle=$image
compiler=
if test -n "${RATTLE_SOURCE-}"; then
    rattle=
    checksum=$(sha256sum < "$RATTLE_SOURCE/build/rattle")
    compiler=${checksum%% *}
fi
deps=rattle-machine-learning-py312-$(cksum < benches/requirements.txt | awk '{print $1}')
rev=$(git rev-parse --verify HEAD 2>/dev/null || echo unversioned)
if test -n "$(git status --porcelain -- src $sources crates.sh toolchain.sh run benches 2>/dev/null)"; then
    rev="$rev-dirty"
fi
case "$(uname -s)" in
    Darwin) cpu=$(sysctl -n machdep.cpu.brand_string) ;;
    Linux) cpu=$(sed -n 's/^model name[[:space:]]*: //p' /proc/cpuinfo | head -n1) ;;
    *) cpu=$(uname -m) ;;
esac
worker=learn
driver=compare
baseline=
baseline_image=
extra=
if test "${1-}" = --workflows; then
    shift
    worker=workflows
    driver=workflows
elif test "${1-}" = --seeding; then
    shift
    worker=seeding
    driver=seeding
elif test "${1-}" = --forests; then
    shift
    worker=workflows
    driver=forests
    baseline=e41030a8b76519f60ea68ec150daa83f6b0cc81d
    if ! git cat-file -e "$baseline^{commit}" 2>/dev/null; then
        echo "Missing the baseline. Run git fetch --depth=1 origin $baseline" >&2
        exit 2
    fi
    # Use today's worker for both source revisions.
    mkdir -p .work/bench
    old=$(mktemp -d .work/bench/baseline.XXXXXX)
    trap 'rm -rf "$old"' EXIT
    baseline_image=$(git show "$baseline:run" | sed -n 's/^image=//p')
    git archive "$baseline" run src holdout/src | tar -xf - -C "$old"
    mkdir "$old/benchmarks"
    cp benches/workflows.rt "$old/benchmarks/"
    "$old/run" build-benchmark workflows >&2
    extra=.work/bench/baseline
    mv "$old/.work/bench/workflows" "$extra"
fi
./run build-benchmark "$worker" >&2
docker run --rm -i --platform linux/amd64 --cap-drop ALL -v "$deps:/deps" "$python" sh -ec '
    cat > /tmp/requirements.txt
    if test ! -f /deps/ready; then
        python -m pip install --disable-pip-version-check --only-binary=:all: --no-cache-dir \
            --upgrade --target /deps -r /tmp/requirements.txt
        touch /deps/ready
    fi
' < benches/requirements.txt >&2
tar -cf - ".work/bench/$worker" ${extra:+"$extra"} benches/compare.py benches/workflows.py \
    benches/timing.py benches/seeding.py benches/forests.py |
    docker run --rm -i --platform linux/amd64 --network none --cap-drop ALL \
        -v "$deps:/deps:ro" -e PYTHONPATH=/deps -e HOST_CPU="$cpu" -w /src \
        -e PYTHON_IMAGE="$python" -e RATTLE_IMAGE="$rattle" -e RATTLE_COMPILER_SHA256="$compiler" \
        -e BASELINE_RATTLE_IMAGE="$baseline_image" -e REVISION="$rev" -e DRIVER="$driver" -e BASELINE="$baseline" \
        "$python" sh -ec '
            tar --no-same-owner --warning=no-unknown-keyword -xf -
            exec python -B "benches/$DRIVER.py" "$@"
        ' sh "$@"
