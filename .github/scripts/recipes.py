#!/usr/bin/env python3

import json
import os
import subprocess
from datetime import datetime
from functools import cache
from typing import TypedDict


SUBPROCESS_TIMEOUT = 300


@cache
def rpm_build_timestamp(rpm_url: str) -> int:
    """Return the Unix timestamp of an RPM package build."""
    result = subprocess.run(
        ["rpm", "-qp", "--nosignature", "--qf", "%{BUILDTIME}", rpm_url],
        capture_output=True,
        text=True,
        check=True,
        timeout=SUBPROCESS_TIMEOUT,
    )
    return int(result.stdout)


@cache
def image_created_timestamp(image: str, generated: bool = False) -> int:
    """Return the Unix timestamp of an OCI image creation via skopeo.
    If `generated` is True return 0 in case of an error or raise an exception.
    """
    result = subprocess.run(
        ["skopeo", "inspect", "--no-tags", f"docker://{image}"],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT,
    )
    if result.returncode != 0:
        if generated:
            return 0
        raise RuntimeError(
            f"Failed to inspect source image {image}:\n{result.stderr.strip()}"
        )
    created = json.loads(result.stdout)["Created"]
    return int(datetime.fromisoformat(created).timestamp())


def dep_timestamp(dep: str) -> int:
    """Return the timestamp of a dependency (RPM URL or OCI image)."""
    if dep.startswith("http"):
        return rpm_build_timestamp(dep)
    return image_created_timestamp(dep)


BASE = {
    "bazzite-gnome": "ghcr.io/ublue-os/bazzite-gnome:stable",
    "bluefin": "ghcr.io/ublue-os/bluefin:stable",
    "silverblue": "quay.io/fedora/fedora-silverblue:latest"
}

PKG = {
    "discord": "https://discord.com/api/download?platform=linux&format=rpm",
    "vscode": (
        "https://code.visualstudio.com/sha/download"
        "?build=stable&os=linux-rpm-x64"
    ),
}

class ImageConfig(TypedDict):
    image: str
    deps: list[str]


IMAGES: dict[str, ImageConfig] = {
    "recipe-bazzite-gnome.yml": {
        "image": "ghcr.io/mikaelvz/bazzite-gnome:latest",
        "deps": [BASE["bazzite-gnome"], PKG["discord"], PKG["vscode"]],
    },
    "recipe-bluefin-kled.yml": {
        "image": "ghcr.io/mikaelvz/bluefin-kled:latest",
        "deps": [BASE["bluefin"], PKG["vscode"]],
    },
    "recipe-silverblue-kled.yml": {
        "image": "ghcr.io/mikaelvz/silverblue-kled:latest",
        "deps": [BASE["silverblue"], PKG["vscode"]],
    },
}

force_build = os.getenv("FORCE_BUILD") == "1"

recipes = [
    recipe
    for recipe, cfg in IMAGES.items()
    if force_build
    or any(
        dep_timestamp(dep) > image_created_timestamp(cfg["image"], True)
        for dep in cfg["deps"]
    )
]

print(json.dumps(recipes))
