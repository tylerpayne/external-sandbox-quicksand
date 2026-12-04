# Pre-built Ubuntu 24.04 OCI image for external-sandbox-quicksand.
# Published to ghcr.io and pulled Dockerlessly by Quicksand 0.15.0+ with quicksand-kernel.
# Unlike PyPI wheels (100 MiB cap), GHCR allows shipping the full toolset including
# nodejs, npm, and uv alongside bash, python3, git, ripgrep, and jq.

FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update --error-on=any && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        iproute2 \
        iputils-ping \
        jq \
        nodejs \
        npm \
        patch \
        procps \
        python3 \
        ripgrep \
        unzip \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' ca-certificates)" ge 20260816ubuntu0.24.04.1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/* /tmp/* /var/tmp/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
