#!/usr/bin/env python3

import json

recipes = [
    "recipe-bazzite-gnome.yml",
    "recipe-bluefin-kled.yml",
    "recipe-silverblue-kled.yml",
]

print(json.dumps(recipes))
