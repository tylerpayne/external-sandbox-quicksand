# Pre-packaged Ubuntu 24.04 rootfs for external-sandbox-quicksand.
# Booted directly with the shared quicksand-kernel package.

FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update --error-on=any && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        jq \
        patch \
        procps \
        python3 \
        ripgrep \
        unzip \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* /tmp/* /var/tmp/*
