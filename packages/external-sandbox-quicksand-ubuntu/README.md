# external-sandbox-quicksand-ubuntu

Pre-packaged Ubuntu 24.04 VM rootfs wheel for `external-sandbox-quicksand`,
booted with the shared `quicksand-kernel` package.

Includes `bash`, `python3`, `git`, `ripgrep`, `curl`, `ca-certificates`, `jq`,
`patch`, `unzip`, and `procps` (~70 MiB platform wheel, under PyPI's 100 MiB
limit).

## Building locally (requires Docker)

```sh
uv build --wheel packages/external-sandbox-quicksand-ubuntu
```
