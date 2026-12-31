import sys
from copy import deepcopy
from pathlib import Path

import yaml


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def deep_merge(target, patch):
    for key, value in patch.items():
        if isinstance(target.get(key), dict) and isinstance(value, dict):
            deep_merge(target[key], value)
        else:
            target[key] = deepcopy(value)
    return target


if __name__ == "__main__":
    patch_file, target_file = sys.argv[1], sys.argv[2]
    target = load_yaml(target_file)
    patch = load_yaml(patch_file)
    deep_merge(target, patch)
    with open(target_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(target, f, sort_keys=False)
    print(f"Merged {patch_file} into {target_file}")
