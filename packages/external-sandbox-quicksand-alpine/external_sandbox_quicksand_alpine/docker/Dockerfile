# Pre-packaged Alpine 3.23 rootfs for external-sandbox-quicksand.
# Booted directly with the shared quicksand-kernel package.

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
