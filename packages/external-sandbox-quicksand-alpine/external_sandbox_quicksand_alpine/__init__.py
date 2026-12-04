"""Pre-packaged Alpine Linux 3.23 VM image for external-sandbox-quicksand."""
from __future__ import annotations

from pathlib import Path

from quicksand_core import PackagedImageProvider

DISTRO_VERSION = "3.23"
IMAGE_NAME = "external-sandbox-alpine"
PACKAGE_NAME = "external-sandbox-quicksand-alpine"
PREINSTALLED_PACKAGES = (
    "bash",
    "ca-certificates",
    "curl",
    "git",
    "jq",
    "nodejs",
    "npm",
    "patch",
    "procps",
    "python3",
    "ripgrep",
    "unzip",
    "uv",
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
