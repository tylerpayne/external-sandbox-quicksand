import json
from importlib.metadata import PackageNotFoundError

import pytest

from external_sandbox_quicksand import images


def test_default_and_explicit_packages_always_include_requirements():
    assert images.parse_packages(None) == ("bash", "git", "python3", "ripgrep")
    assert images.parse_packages("") == ("bash", "python3")
    assert images.parse_packages(" jq, nodejs ,jq") == ("bash", "jq", "nodejs", "python3")
    for bad in ("bash;rm -rf /", "-x", "UPPER", "a b"):
        with pytest.raises(ValueError, match="Invalid Alpine package"):
            images.parse_packages(bad)


def test_identity_tracks_quicksand_image_and_packages(tmp_path, monkeypatch):
    from types import SimpleNamespace

    base = tmp_path / "image.qcow2"
    base.write_bytes(b"")
    (tmp_path / "manifest.json").write_text(json.dumps({"image_sha256": "abc123"}))
    provider = SimpleNamespace(
        IMAGE_NAME="external-sandbox-alpine",
        DISTRO_VERSION="3.23",
        image=SimpleNamespace(resolve=lambda arch, allow_auto_install=False: SimpleNamespace(chain=[base])),
    )
    monkeypatch.setattr(images, "_alpine_base_provider", lambda: (provider, "external-sandbox-quicksand-alpine"))
    monkeypatch.setattr(images, "host_image_arch", lambda: "arm64")
    monkeypatch.setattr(images, "version", lambda name: "0.2.0")

    identity = images.alpine_identity(images.parse_packages(None))
    assert identity["base"] == "external-sandbox-alpine" and identity["buildhash"] == "abc123"
    assert identity["basePackage"] == "external-sandbox-quicksand-alpine" and identity["arch"] == "arm64"
    other = images.alpine_identity(images.parse_packages("jq"))
    assert images.alpine_key(identity) == images.alpine_key(dict(identity))
    assert images.alpine_key(identity) != images.alpine_key(other)


async def test_prepackaged_alpine_boots_directly_and_installs_only_missing_delta(tmp_path, monkeypatch):
    from types import SimpleNamespace

    base = tmp_path / "image.qcow2"
    base.write_bytes(b"")
    (tmp_path / "manifest.json").write_text(json.dumps({"image_sha256": "abc123"}))
    provider = SimpleNamespace(
        IMAGE_NAME="external-sandbox-alpine",
        DISTRO_VERSION="3.23",
        PREINSTALLED_PACKAGES=("bash", "git", "jq", "nodejs", "npm", "python3", "ripgrep", "uv"),
        image=SimpleNamespace(resolve=lambda arch, allow_auto_install=False: SimpleNamespace(chain=[base])),
    )
    monkeypatch.setattr(images, "_alpine_base_provider", lambda: (provider, "external-sandbox-quicksand-alpine"))
    monkeypatch.setattr(images, "host_image_arch", lambda: "arm64")
    monkeypatch.setattr(images, "version", lambda name: "0.2.0")
    prepared = []

    async def prepare(found, target, accel):
        prepared.append(found)
        target.mkdir(parents=True)
        (target / images.METADATA).write_text(json.dumps(found))

    monkeypatch.setattr(images, "prepare_alpine", prepare)

    default = await images.resolve_image("alpine", None, tmp_path)
    assert default == images.GuestImage("external-sandbox-alpine", "alpine-3.23-prepackaged")
    subset = await images.resolve_image("alpine", "git,ripgrep,nodejs,npm,uv,jq", tmp_path)
    assert subset == default
    assert prepared == []

    delta = await images.resolve_image("alpine", "git,sqlite,jq", tmp_path)
    assert len(prepared) == 1
    assert prepared[0]["base"] == "external-sandbox-alpine"
    assert prepared[0]["packages"] == ["sqlite"]
    assert delta.label == "alpine-3.23+sqlite"


async def test_cached_alpine_save_is_reused_without_booting(tmp_path, monkeypatch):
    from types import SimpleNamespace

    fallback = SimpleNamespace(DISTRO_VERSION="3.23")
    monkeypatch.setattr(images, "_alpine_base_provider", lambda: (fallback, "quicksand-alpine"))
    identity = {"base": "alpine", "distribution": "3.23", "arch": "arm64", "packages": ["bash", "python3"], "schema": 2}
    monkeypatch.setattr(images, "alpine_identity", lambda packages: identity)
    prepared = []

    async def prepare(found, target, accel):
        prepared.append(target)
        target.mkdir(parents=True)
        (target / images.METADATA).write_text(json.dumps(found))

    monkeypatch.setattr(images, "prepare_alpine", prepare)
    first = await images.resolve_image("alpine", "", tmp_path)
    second = await images.resolve_image("alpine", "", tmp_path)
    assert first == second and len(prepared) == 1
    assert first.reference.startswith(str(tmp_path / "images" / "alpine-3.23-arm64-"))
    assert first.label == "alpine-3.23+bash,python3"


async def test_cached_ubuntu_save_is_reused_without_booting(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    identity = {"base": "ubuntu", "distribution": "24.04", "arch": "arm64", "packages": ["python3"], "schema": 2}
    monkeypatch.setattr(images, "version", lambda name: "0.11.1")
    monkeypatch.setattr(images, "host_image_arch", lambda: "arm64")
    fake_ubuntu = SimpleNamespace(image=SimpleNamespace(resolve=lambda arch, allow_auto_install=False: None))
    monkeypatch.setitem(sys.modules, "quicksand_ubuntu", fake_ubuntu)
    monkeypatch.setattr(images, "ubuntu_identity", lambda: identity)
    prepared = []

    async def prepare(found, target, accel):
        prepared.append(target)
        target.mkdir(parents=True)
        (target / images.METADATA).write_text(json.dumps(found))

    monkeypatch.setattr(images, "prepare_ubuntu", prepare)
    first = await images.resolve_image("ubuntu", None, tmp_path)
    second = await images.resolve_image("ubuntu", None, tmp_path)
    assert first == second and len(prepared) == 1
    assert first.reference.startswith(str(tmp_path / "images" / "ubuntu-24.04-arm64-"))
    assert first.label == "ubuntu-24.04+python3"


def test_read_image_digest_prefers_manifest_over_legacy_buildhash(tmp_path):
    base = tmp_path / "image.qcow2"
    base.write_bytes(b"")
    (tmp_path / "image.qcow2.buildhash").write_text("legacy-hash\n")
    assert images._read_image_digest(base, "arm64") == "legacy-hash"

    (tmp_path / "manifest-arm64.json").write_text(json.dumps({"image_sha256": "arch-hash"}))
    assert images._read_image_digest(base, "arm64") == "arch-hash"

    (tmp_path / "manifest.json").write_text(json.dumps({"image_sha256": "manifest-hash"}))
    assert images._read_image_digest(base, "arm64") == "manifest-hash"


async def test_ubuntu_is_optional_and_takes_no_packages(monkeypatch):
    with pytest.raises(ValueError, match="only to the Alpine image"):
        await images.resolve_image("ubuntu", "git")

    def missing(name):
        raise PackageNotFoundError(name)

    monkeypatch.setattr(images, "version", missing)
    with pytest.raises(ValueError, match=r"external-sandbox-quicksand\[ubuntu\]"):
        await images.resolve_image("ubuntu")


async def test_other_images_pass_through(tmp_path):
    assert (await images.resolve_image("my-save")).reference == "my-save"
    save = tmp_path / "save"
    save.mkdir()
    assert (await images.resolve_image(str(save))).reference == str(save)


def test_cache_root_honours_override_and_xdg(monkeypatch, tmp_path):
    assert images.cache_root(tmp_path) == tmp_path
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert images.cache_root() == tmp_path / "xdg" / "external-sandbox-quicksand"
