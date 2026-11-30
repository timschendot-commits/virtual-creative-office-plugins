"""Validate package manifests without importing or executing package code."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / "packages"


def validate(folder):
    if folder.is_symlink() or any(path.is_symlink() for path in folder.rglob("*")):
        raise ValueError("symlinks cannot be packaged")
    manifest = json.loads((folder / "plugin.json").read_text(encoding="utf-8"))
    if manifest["schema"] != 1 or manifest["id"] != folder.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", folder.name):
        raise ValueError("invalid schema or package ID")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", manifest["version"]):
        raise ValueError("expected a major.minor.patch version")
    if manifest["kind"] not in ("tool", "document", "project") or manifest["scope"] not in ("personal", "terminal", "shared"):
        raise ValueError("unknown kind or scope")
    for key in ("license", "name"):
        if not isinstance(manifest[key], str) or not manifest[key].strip():
            raise ValueError("missing " + key)
    permissions = manifest["permissions"]
    if not isinstance(permissions, list) or any(not isinstance(p, str) or not p.strip() for p in permissions):
        raise ValueError("permissions must be a list of names")
    path = Path(manifest["entry"])
    if path.is_absolute() or ".." in path.parts or not (folder / path).resolve().is_relative_to(folder.resolve()):
        raise ValueError("entry must be a relative path inside its package")
    if not (folder / path).is_file() or not (folder / "README.md").is_file():
        raise ValueError("missing entry or README")


if __name__ == "__main__":
    failures = []
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        try:
            validate(folder)
            print("OK", folder.name)
        except (KeyError, OSError, ValueError, TypeError) as error:
            failures.append(f"{folder.name}: {error}")
    for failure in failures:
        print(failure, file=sys.stderr)
    sys.exit(bool(failures))
