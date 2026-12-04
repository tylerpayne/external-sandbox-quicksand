# external-sandbox-quicksand-alpine

Pre-packaged Alpine Linux 3.23 VM rootfs wheel for `external-sandbox-quicksand`,
booted with the shared `quicksand-kernel` package.

Includes `bash`, `python3`, `git`, `ripgrep`, `nodejs`, `npm`, `uv`, `jq`,
`curl`, `patch`, `unzip`, `procps`, and `ca-certificates` (~64 MiB platform
wheel, under PyPI's 100 MiB limit).

## Building locally (requires Docker)

```sh
uv build --wheel packages/external-sandbox-quicksand-alpine
```
