#!/usr/bin/env bash
#
# Builds the docker image 'micropython/build-micropython-zephyr:<ZEPHYR_VERSION>-<IMAGE_REVISION>'.
#
set -euox pipefail

# Keep in sync with 'ZEPHYR_VERSION' in micropython/tools/ci.sh
export ZEPHYR_VERSION=v4.5.0
# Keep in sync with 'build_api.py'
export IMAGE_REVISION=2
export IMAGE=micropython/build-micropython-zephyr:${ZEPHYR_VERSION}-${IMAGE_REVISION}

cd "$(dirname "$0")"

docker build \
    --build-arg ZEPHYR_VERSION=${ZEPHYR_VERSION} \
    -t ${IMAGE} \
    .

# docker push ${IMAGE}
