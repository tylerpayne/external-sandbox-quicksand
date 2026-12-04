# external-sandbox-quicksand

A Python execution server for coding agents that runs commands inside a [Quicksand](https://microsoft.github.io/quicksand/) QEMU virtual machine. It implements the shared [External Sandbox protocol](https://github.com/prime-radiant-inc/external-sandbox/blob/main/PROTOCOL.md), alongside [external-sandbox-v86](https://github.com/prime-radiant-inc/external-sandbox-v86) and [external-sandbox-container](https://github.com/prime-radiant-inc/external-sandbox-container): the same buffered and streaming shell APIs, Codex endpoint, browser terminal, host mounts, and allow-listed HTTP(S) proxy, with a full virtual machine as the sandbox.

## Start

Requirements: [`uv`](https://docs.astral.sh/uv/) and a host supported by Quicksand. This release is tested on Apple silicon macOS with HVF acceleration; Quicksand publishes no QEMU wheel for Intel Macs. QEMU and the Alpine image arrive as Python wheels; no Homebrew, Docker or separate VM tooling is needed.

```sh
uvx external-sandbox-quicksand --preserve-paths \
  --mount-rw project=/absolute/path/to/project \
  --mount-ro reference=/absolute/path/to/reference
```

`uvx` downloads and runs the latest release from PyPI, including about 100 MB of QEMU and Alpine image wheels on first use. To install the command permanently, use `uv tool install external-sandbox-quicksand`. From a source checkout, use `uv run external-sandbox-quicksand` instead.

The server listens on `127.0.0.1:8688`, so it can run beside the v86 (`8686`) and container (`8687`) servers. Mounts appear at `/mnt/project` and `/mnt/reference`; `--preserve-paths` also binds them at their original absolute host paths for clients that send host paths. The first mount is the default working directory; without mounts it is `/workspace`. Stop the server with Ctrl-C to shut down and discard the VM. Files in writable mounts persist on the host; all other guest changes are disposable.

The VM gets two CPUs and 1 GiB of memory by default (`--cpus`, `--memory`). `--accel tcg` forces software emulation when hardware acceleration is unavailable. Run `uvx external-sandbox-quicksand --help` for every option.

## Guest images

**Alpine 3.23 (default, GHCR OCI image).** The default image is published as a multi-arch OCI image at `ghcr.io/prime-radiant-inc/external-sandbox-quicksand-alpine:3.23` (built from `images/alpine/Dockerfile`) and pulled directly by Quicksand 0.15.0+ without a local Docker daemon, cached locally, and booted with `quicksand-kernel`. It already includes `bash`, `python3`, `git`, `ripgrep`, `nodejs`, `npm`, `uv`, `jq`, `curl`, `patch`, `unzip`, `procps`, and `ca-certificates`, so default runs and `--packages` subsets need no first-run `apk add`:

```sh
uvx external-sandbox-quicksand
uvx external-sandbox-quicksand --packages git,ripgrep,nodejs,npm,uv,jq  # already pre-installed
uvx external-sandbox-quicksand --packages git,sqlite                   # installs only missing delta
```

When `--packages` requests packages not already in the GHCR image, the server boots the base image once, installs only the missing delta packages from `https://dl-cdn.alpinelinux.org` through its own allow-listed proxy (only GET/HEAD to that origin), and caches the result under `~/.cache/external-sandbox-quicksand/images/`. Set `EXTERNAL_SANDBOX_ALPINE_IMAGE` to override the OCI reference (for example, to pin a digest or test a fork image), and set `--cache-dir` or `XDG_CACHE_HOME` to move the cache.

**Ubuntu 24.04 (GHCR OCI image).** `--image ubuntu` boots `ghcr.io/prime-radiant-inc/external-sandbox-quicksand-ubuntu:24.04` (built from `images/ubuntu/Dockerfile`) with no optional Python extra and no first-run `apt-get`. Unlike PyPI wheels (100 MB cap), GHCR carries the full toolset (`bash`, `python3`, `git`, `ripgrep`, `nodejs`, `npm`, `uv`, `jq`, `curl`, `patch`, `unzip`, `procps`, and `ca-certificates`):

```sh
uvx external-sandbox-quicksand --image ubuntu
```

Set `EXTERNAL_SANDBOX_UBUNTU_IMAGE` to override the Ubuntu OCI reference.

**OCI and PyPI images.** Quicksand 0.15.0+ can pull OCI registry images directly without a local Docker daemon — using schemeless refs (`python:3.12-slim`, `ghcr.io/org/app:v1`) or explicit `oci://` / `docker://` / `pypi://` schemes — and boot them with its bundled kernel, provided the image contains `/bin/bash` and `python3`:

```sh
uvx external-sandbox-quicksand --image python:3.12-slim
uvx external-sandbox-quicksand --image oci://ghcr.io/org/dev-sandbox:latest
```

`--image` also accepts a Quicksand save directory, provided it has `/bin/bash` and `python3`.

## How it works

```text
host: external-sandbox-quicksand (aiohttp)                    guest: Quicksand VM
  /exec, /exec/ws, /codex ── virtio-serial port ───────────▶ guest_agent.py (python3)
  9p fsdev (readonly=on for ro mounts) ─────────────────────▶ /mnt/<name>
  host proxy ◀── bridge ◀── QEMU guestfwd stream ◀── guest-mux ◀── 127.0.0.1:3128 ◀── HTTP(S)_PROXY
```

Quicksand boots the VM and its own guest agent installs this server's agent from the Python package. The private agent speaks length-prefixed JSON over a dedicated virtio-serial port, separate from Quicksand's agent channel and unreachable through guest networking. It runs each command as `/bin/bash -c` in its own process group, streams binary output, and performs Codex filesystem operations inside the guest. These modules, the HTTP/WebSocket/Codex adapters, and the proxy engine are shared with `external-sandbox-container`; see [PROVENANCE.md](https://github.com/prime-radiant-inc/external-sandbox-quicksand/blob/main/PROVENANCE.md).

Host directories use QEMU virtio-9p mounts. Read-only mounts set QEMU's `readonly=on`, so the host rejects writes regardless of guest privileges. The VM starts with Quicksand's `NetworkMode.NONE`, which removes its default NIC, host agent port forward and SMB relay.

## Browser terminal

Open `http://127.0.0.1:8688/` to run commands through the streaming WebSocket API, with stdin, EOF, cancel, history and **Copy session**. Each run starts a new Bash process; files persist for the VM's lifetime. The terminal uses pipes, not a PTY. The HTML, CSS and JavaScript are a pinned bundle of [`external-sandbox-ui`](https://github.com/prime-radiant-inc/external-sandbox-ui) 0.3.0; update it with that repository's `scripts/sync.py`, as described in its README.

## Controlled network access

Without `--proxy` or `--proxy-config` the VM has no network interface. With either option, it gets exactly one: a QEMU user-mode NIC with `restrict=on` and a single `guestfwd` rule, `10.0.2.101:3128`, connected to a host stream. Save this starter policy as `proxy.json`; it allows only GET and HEAD requests to `https://example.com`:

```json
{
  "allow": [
    {"origin": "https://example.com", "methods": ["GET", "HEAD"]}
  ]
}
```

```sh
uvx external-sandbox-quicksand --proxy-config proxy.json
```

To start with every destination denied and add allow rules from the `/proxy` page as you need them, pass `--proxy` in place of a policy file. When both options are given, the file supplies the policy. `guestEnv` cannot be changed on the page, so placeholder variables for credential rules need a policy file.

```sh
uvx external-sandbox-quicksand --proxy
```

QEMU's `guestfwd` TCP backend is one persistent byte stream, so a small static Go helper ([`guest-mux`](https://github.com/prime-radiant-inc/external-sandbox-quicksand/blob/main/guest-mux/guest_mux.go), from the Quicksand proxy prototype) listens on guest `127.0.0.1:3128` and multiplexes each connection over that stream. The host [bridge](https://github.com/prime-radiant-inc/external-sandbox-quicksand/blob/main/src/external_sandbox_quicksand/proxy_bridge.py) opens one connection per channel to the embedded host proxy and nowhere else. Commands receive standard proxy variables, `NODE_USE_ENV_PROXY=1`, and a CA bundle containing the proxy's public certificate.

The proxy, policy format, management page and API are the same as the container server's and follow the protocol's proxy profile: exact-origin allow rules with optional methods, paths and CIDRs; public addresses only by default; credential placeholders replaced on the host; upstream certificates verified against the host operating system's trust store; secret redaction; and live policy edits at `http://127.0.0.1:8688/proxy` that close existing connections. [examples/proxy.json](https://github.com/prime-radiant-inc/external-sandbox-quicksand/blob/main/examples/proxy.json) demonstrates credential substitution and needs `OPENAI_API_KEY` in the server's environment. Literal redaction cannot prevent an allowed upstream from transforming and echoing a credential, so use credential rules only with trusted services and narrow their methods and paths. Removing proxy variables cannot open another route: QEMU drops everything except the guestfwd stream. If the guestfwd stream fails, proxy access fails closed until restart; `/health` reports `proxyTransport`.

## Agents

Agent integrations are maintained in [external-sandbox](https://github.com/prime-radiant-inc/external-sandbox):

- [Claude Code](https://github.com/prime-radiant-inc/external-sandbox/tree/main/claude-code): set `EXTERNAL_SANDBOX_API_URL=http://127.0.0.1:8688` and start this server with `--preserve-paths --mount-rw project=$PWD`.
- [Codex](https://github.com/prime-radiant-inc/external-sandbox/tree/main/codex): use executor URL `ws://127.0.0.1:8688/codex`.
- [Pi](https://github.com/prime-radiant-inc/external-sandbox/tree/main/pi): use `--sandbox-url http://127.0.0.1:8688`. The default Alpine image includes the Python and ripgrep its tools need.

## Scope

- Commands and Codex filesystem operations run in the VM as guest root. The VM is the isolation boundary; guest root cannot change QEMU's mount modes or network restrictions.
- Mounts deliberately expose host directories. Read-write mounts change host files immediately; host changes are visible in the guest. Guest root can follow symlinks only within the guest view. A pre-existing host hardlink in a writable mount remains editable even if another name for the same file is in a read-only mount; avoid that alias if the file must stay unchanged. This backend does not reproduce v86's hardlink checks.
- The guest agent and proxy helper are not trusted by the host. The host bounds frame sizes and validates messages; a compromised guest can disrupt its own commands or proxy access. The host does not provision real credentials to the VM, but an allowed upstream can transform and echo one in its response.
- Quicksand's own guest agent remains in the VM and is used only by the host for setup.
- Agent processes, model traffic and host-side tools remain on the host; routing shell commands into the VM does not constrain those tools.
- The execution listener is for trusted local clients, with the same browser token, Origin, Fetch Metadata and Host checks as the other servers. It is not authentication between mutually untrusted host users or a remote multi-user service.

## Test

```sh
uv run pytest -m 'not integration'
node --test tests/test_terminal_js.mjs
uv run ruff check .
```

Tests marked `integration` boot real VMs and are opt-in:

```sh
RUN_QUICKSAND_TESTS=1 uv run pytest -m integration
RUN_QUICKSAND_TESTS=1 SANDBOX_TEST_IMAGE=ubuntu uv run --group ubuntu pytest -m integration
RUN_QUICKSAND_TESTS=1 RUN_SANDBOX_TOOL_IMAGE_TESTS=1 uv run pytest tests/test_proxy_integration.py
EXTERNAL_SANDBOX_CLIENT=/absolute/path/to/external-sandbox/claude-code/external_sandbox_exec.py \
  RUN_QUICKSAND_TESTS=1 uv run pytest tests/test_legacy_client.py tests/test_real_clients.py
```

The tool-image tests prepare an Alpine image with Node, npm and uv and check they reach a synthetic HTTPS service only through the proxy. The mux bridge tests also compile `guest-mux` for the host when Go is installed. To rebuild the bundled helpers, run `guest-mux/build.sh`; Go 1.27.2 reproduces the committed binaries exactly.

See [verification](https://github.com/prime-radiant-inc/external-sandbox-quicksand/blob/main/docs/verification.md) for recorded results, including the shared conformance suite.
