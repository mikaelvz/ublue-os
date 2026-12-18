#!/usr/bin/env python3

import json
import os
import subprocess
from datetime import datetime
from functools import cache
from pathlib import Path

import yaml

SUBPROCESS_TIMEOUT = 300

RECIPES_DIR = Path(__file__).resolve().parents[2] / "recipes"

github_repository_owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
if not github_repository_owner:
    raise SystemExit(
        "Error: GITHUB_REPOSITORY_OWNER environment variable is not set."
    )
REGISTRY = f"ghcr.io/{github_repository_owner.lower()}"
FORCE_BUILD = os.getenv("FORCE_BUILD") == "1"


@cache
def image_created_timestamp(image: str, generated: bool = False) -> int:
    """Return the Unix timestamp of an OCI image with skopeo."""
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


def recipes_to_build(recipes_list: list[str]) -> list[str]:
    recipes: list[str] = []

    for recipe_file in recipes_list:
        with (RECIPES_DIR / recipe_file).open(encoding="utf-8") as f:
            recipe = yaml.safe_load(f)

        generated_image = f"{REGISTRY}/{recipe['name']}:latest"
        source_image = f"{recipe['base-image']}:{recipe['image-version']}"
        if image_created_timestamp(source_image) > image_created_timestamp(
            generated_image, generated=True
        ):
            recipes.append(recipe_file)
    return recipes


recipes_list = [
    path.name for path in RECIPES_DIR.glob("recipe-*.yml") if path.is_file()
]

if FORCE_BUILD:
    recipes = recipes_list
else:
    recipes = recipes_to_build(recipes_list)

print(json.dumps(recipes))
