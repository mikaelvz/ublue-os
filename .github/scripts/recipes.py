#!/usr/bin/env python3

import json
import os
import subprocess
from functools import cache
from pathlib import Path
from typing import Literal, TypedDict, overload

import yaml

github_repository_owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
if not github_repository_owner:
    raise SystemExit(
        "Error: GITHUB_REPOSITORY_OWNER environment variable is not set."
    )
REGISTRY = f"ghcr.io/{github_repository_owner.lower()}"
SUBPROCESS_TIMEOUT = 300
RECIPES_DIR = Path(__file__).resolve().parents[2] / "recipes"
GITHUB_EVENT_NAME = os.environ.get("GITHUB_EVENT_NAME")


class ImageInfo(TypedDict, total=False):
    Digest: str
    Labels: dict[str, str] | None


RecipeInfo = TypedDict(
    "RecipeInfo",
    {
        "name": str,
        "base-image": str,
        "image-version": str,
    },
)


def recipes_yaml(recipes_dir: Path) -> list[str]:
    """Return a list of recipe YAML files in a directory."""
    return [path.name for path in recipes_dir.glob("recipe-*.yml")
            if path.is_file()]


def recipe_info(recipe_file: str) -> RecipeInfo:
    """Load the recipe YAML file and return its contents as a dictionary."""
    with (Path(recipe_file)).open(encoding="utf-8") as f:
        return yaml.safe_load(f)


@overload
def skopeo_inspect(
    image: str, generated: Literal[True]
) -> ImageInfo | None:
    ...


@overload
def skopeo_inspect(
    image: str, generated: Literal[False] = False
) -> ImageInfo:
    ...


@cache
def skopeo_inspect(image: str, generated: bool = False) -> ImageInfo | None:
    """Run skopeo inspect on an image and return the output as a dictionary."""
    result = subprocess.run(
        ["skopeo", "inspect", "--no-tags", f"docker://{image}"],
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT,
    )
    if result.returncode != 0:
        if generated:
            return None
        raise RuntimeError(
            f"Failed to inspect source image {image}:\n{result.stderr.strip()}"
        )
    return json.loads(result.stdout)


def recipes_list() -> list[str]:
    """Return recipes list to build."""
    recipe_files: list[str] = recipes_yaml(RECIPES_DIR)

    if GITHUB_EVENT_NAME != "schedule":
        return [Path(recipe).name for recipe in recipe_files]

    recipes: list[str] = []
    for recipe_file in recipe_files:
        """Load the recipe YAML file."""
        recipe = recipe_info(f"{RECIPES_DIR}/{recipe_file}")

        """Generated and source image names."""
        generated_image = f"{REGISTRY}/{recipe['name']}:latest"
        source_image = f"{recipe['base-image']}:{recipe['image-version']}"

        """Get generated image info."""
        generated_image_info = skopeo_inspect(generated_image, generated=True)
        if generated_image_info is None:
            recipes.append(recipe_file)
            continue
        labels = generated_image_info.get("Labels") or {}

        """Compare base image name."""
        base_image = labels.get("org.opencontainers.image.base.name")
        if base_image != source_image:
            recipes.append(recipe_file)
            continue

        """Get source image info."""
        source_digest = skopeo_inspect(source_image).get("Digest")

        """Compare base image digest."""
        base_digest = labels.get("org.opencontainers.image.base.digest")
        if base_digest != source_digest:
            recipes.append(recipe_file)
            continue

    return recipes


if __name__ == "__main__":
    print(json.dumps(recipes_list()))
