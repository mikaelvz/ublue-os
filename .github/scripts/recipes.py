#!/usr/bin/env python3

from datetime import datetime
import json
import subprocess

def image_created_timestamp(base_image: str, image_version: str) -> int:
    result = subprocess.run(
        ["skopeo", "inspect", "--no-tags", f"docker://{base_image}:{image_version}"],
        capture_output=True,
        text=True,
        check=True,
    )
    created = json.loads(result.stdout)["Created"]
    return int(datetime.fromisoformat(created).timestamp())

recipes = []

base_bazzite_timestamp = image_created_timestamp("ghcr.io/ublue-os/bazzite-gnome", "stable")
base_bluefin_timestamp = image_created_timestamp("ghcr.io/ublue-os/bluefin", "stable")

bazzite_timestamp = image_created_timestamp("ghcr.io/mikaelvz/bazzite-gnome", "latest")
bluefin_kled_timestamp = image_created_timestamp("ghcr.io/mikaelvz/bluefin-kled", "latest")

if base_bazzite_timestamp > bazzite_timestamp:
    recipes.append("recipe-bazzite-gnome.yml")

if base_bluefin_timestamp > bluefin_kled_timestamp:
    recipes.append("recipe-bluefin-kled.yml")

print(json.dumps(recipes))
