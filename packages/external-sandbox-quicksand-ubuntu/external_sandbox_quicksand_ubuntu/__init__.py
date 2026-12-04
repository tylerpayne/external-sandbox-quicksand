"""Pre-packaged Ubuntu 24.04 VM image for external-sandbox-quicksand."""
from __future__ import annotations

from pathlib import Path

from quicksand_core import PackagedImageProvider

DISTRO_VERSION = "24.04"
IMAGE_NAME = "external-sandbox-ubuntu"
PACKAGE_NAME = "external-sandbox-quicksand-ubuntu"
PREINSTALLED_PACKAGES = (
    "bash",
    "ca-certificates",
    "curl",
    "git",
    "jq",
    "patch",
    "procps",
    "python3",
    "ripgrep",
    "unzip",
)

_IMAGES_DIR = Path(__file__).parent / "images"

image = PackagedImageProvider(IMAGE_NAME, PACKAGE_NAME, _IMAGES_DIR)


def image_path(arch: str) -> Path:
    return _IMAGES_DIR / arch / "image.qcow2"


def is_available(arch: str) -> bool:
    return image_path(arch).is_file() and (_IMAGES_DIR / arch / "manifest.json").is_file()


__all__ = [
    "DISTRO_VERSION",
    "IMAGE_NAME",
    "PACKAGE_NAME",
    "PREINSTALLED_PACKAGES",
    "image",
    "image_path",
    "is_available",
]
