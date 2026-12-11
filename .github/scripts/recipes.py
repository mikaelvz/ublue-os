#!/usr/bin/env python3

from datetime import datetime
import json
import subprocess

def rpm_build_timestamp(rpm_url: str) -> int:
    result = subprocess.run(
        ["rpm", "-qp", "--nosignature", "--qf", "%{BUILDTIME}", rpm_url],
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout)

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
silverblue_kled_timestamp = image_created_timestamp("ghcr.io/mikaelvz/silverblue-kled", "latest")

discord_timestamp = rpm_build_timestamp("https://discord.com/api/download?platform=linux&format=rpm")
vscode_timestamp = rpm_build_timestamp("https://code.visualstudio.com/sha/download?build=stable&os=linux-rpm-x64")

if base_bazzite_timestamp > bazzite_timestamp:
    recipes.append("recipe-bazzite-gnome.yml")

if base_bluefin_timestamp > bluefin_kled_timestamp:
    recipes.append("recipe-bluefin-kled.yml")

if discord_timestamp > bazzite_timestamp:
    recipes.append("recipe-bazzite-gnome.yml")

if vscode_timestamp > bazzite_timestamp:
    recipes.append("recipe-bazzite-gnome.yml")

if discord_timestamp > bluefin_kled_timestamp:
    recipes.append("recipe-bluefin-kled.yml")

if vscode_timestamp > bluefin_kled_timestamp:
    recipes.append("recipe-bluefin-kled.yml")

if discord_timestamp > silverblue_kled_timestamp:
    recipes.append("recipe-silverblue-kled.yml")

if vscode_timestamp > silverblue_kled_timestamp:
    recipes.append("recipe-silverblue-kled.yml")

print(json.dumps(recipes))
