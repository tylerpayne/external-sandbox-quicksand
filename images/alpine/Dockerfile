# Pre-built Alpine 3.23 OCI image for external-sandbox-quicksand.
# Published to ghcr.io and pulled Dockerlessly by Quicksand 0.15.0+ with quicksand-kernel.

FROM alpine:3.23

RUN apk add --no-cache \
        bash \
        'ca-certificates>=20261020-r0' \
        curl \
        git \
        jq \
        nodejs \
        npm \
        patch \
        procps \
        python3 \
        ripgrep \
        unzip \
        uv \
    && rm -rf /var/cache/apk/* /tmp/* /var/tmp/*
