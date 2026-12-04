import json

import pytest

from external_sandbox_quicksand import images


def test_default_and_explicit_packages_always_include_requirements():
    assert images.parse_packages(None) == ("bash", "git", "python3", "ripgrep")
    assert images.parse_packages("") == ("bash", "python3")
    assert images.parse_packages(" jq, nodejs ,jq") == ("bash", "jq", "nodejs", "python3")
    for bad in ("bash;rm -rf /", "-x", "UPPER", "a b"):
        with pytest.raises(ValueError, match="Invalid Alpine package"):
            images.parse_packages(bad)


def test_identity_tracks_base_image_and_packages(monkeypatch):
    monkeypatch.setattr(images, "host_image_arch", lambda: "arm64")
    identity = images.alpine_identity(("sqlite",))
    assert identity["base"] == images.ALPINE_OCI_IMAGE
    assert identity["distribution"] == images.ALPINE_DISTRO_VERSION
    assert identity["arch"] == "arm64"
    other = images.alpine_identity(("make",))
    assert images.alpine_key(identity) == images.alpine_key(dict(identity))
    assert images.alpine_key(identity) != images.alpine_key(other)


async def test_ghcr_alpine_boots_directly_for_default_and_preinstalled_subset(tmp_path, monkeypatch):
    async def should_not_prepare(*args, **kwargs):
        raise AssertionError("prepare_alpine should not run for pre-installed packages")

    monkeypatch.setattr(images, "prepare_alpine", should_not_prepare)

    default = await images.resolve_image("alpine", None, tmp_path)
    assert default == images.GuestImage(images.ALPINE_OCI_IMAGE, "alpine-3.23-ghcr")

    subset = await images.resolve_image("alpine", "git,ripgrep,nodejs,npm,uv,jq", tmp_path)
    assert subset == default

    monkeypatch.setenv("EXTERNAL_SANDBOX_ALPINE_IMAGE", "oci://ghcr.io/example/custom-alpine:latest")
    overridden = await images.resolve_image("alpine", None, tmp_path)
    assert overridden.reference == "oci://ghcr.io/example/custom-alpine:latest"


async def test_ghcr_alpine_prepares_only_missing_delta_packages(tmp_path, monkeypatch):
    monkeypatch.setattr(images, "host_image_arch", lambda: "arm64")
    prepared = []

    async def prepare(found, target, accel):
        prepared.append(found)
        target.mkdir(parents=True)
        (target / images.METADATA).write_text(json.dumps(found))

    monkeypatch.setattr(images, "prepare_alpine", prepare)
    first = await images.resolve_image("alpine", "git,sqlite,jq", tmp_path)
    second = await images.resolve_image("alpine", "git,sqlite,jq", tmp_path)
    assert first == second and len(prepared) == 1
    assert prepared[0]["base"] == images.ALPINE_OCI_IMAGE
    assert prepared[0]["packages"] == ["sqlite"]
    assert first.reference.startswith(str(tmp_path / "images" / "alpine-3.23-arm64-"))
    assert first.label == "alpine-3.23+sqlite"


async def test_ghcr_ubuntu_boots_directly_and_rejects_packages(monkeypatch):
    default = await images.resolve_image("ubuntu")
    assert default == images.GuestImage(images.UBUNTU_OCI_IMAGE, "ubuntu-24.04-ghcr")

    monkeypatch.setenv("EXTERNAL_SANDBOX_UBUNTU_IMAGE", "oci://ghcr.io/example/custom-ubuntu:latest")
    overridden = await images.resolve_image("ubuntu")
    assert overridden.reference == "oci://ghcr.io/example/custom-ubuntu:latest"

    with pytest.raises(ValueError, match="only to the Alpine image"):
        await images.resolve_image("ubuntu", "git")


async def test_oci_and_pypi_image_refs_pass_through_and_reject_packages():
    for ref in ("python:3.12-slim", "docker://python:3.12-slim", "oci://ghcr.io/org/app:v1", "pypi://quicksand-ubuntu"):
        assert await images.resolve_image(ref) == images.GuestImage(ref, ref)
        with pytest.raises(ValueError, match="only to the Alpine image"):
            await images.resolve_image(ref, "git")


async def test_other_images_pass_through(tmp_path):
    assert (await images.resolve_image("my-save")).reference == "my-save"
    save = tmp_path / "save"
    save.mkdir()
    assert (await images.resolve_image(str(save))).reference == str(save)


def test_cache_root_honours_override_and_xdg(monkeypatch, tmp_path):
    assert images.cache_root(tmp_path) == tmp_path
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert images.cache_root() == tmp_path / "xdg" / "external-sandbox-quicksand"
