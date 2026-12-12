"""Read-only compatibility audit for a local Playground profile. Never loads DLLs."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from struct import error as StructError
from zipfile import BadZipFile

from playground import local, no_link, read_leaf


def resolve_dependencies(modules):
    ready = set()
    while True:
        next_batch = {key for key, deps in modules.items()
                      if key not in ready and set(deps) <= ready}
        if not next_batch:
            return ready
        ready.update(next_batch)


def audit(folder):
    modules = {}
    failed = set()
    issues = []
    packages = sorted(folder.glob("*.leaf"))
    for path in packages:
        try:
            no_link(path)
            if not path.is_file() or path.stat().st_size >= 2**32:
                raise ValueError("Expected an ordinary Leaf file under 4 GiB")
            key, deps, _, _ = read_leaf(path)
            if key in modules or key in failed:
                modules.pop(key, None)
                failed.add(key)
                issues.append((path.name, "duplicate manifest ID: " + key))
            else:
                modules[key] = deps
        except (BadZipFile, OSError, RuntimeError, StructError, ValueError) as exc:
            issues.append((path.name, str(exc)))
    ready = resolve_dependencies(modules)
    for key in sorted(modules.keys() - ready):
        missing = set(modules[key]) - modules.keys()
        reason = ("missing valid dependencies: " + ", ".join(sorted(missing))
                  if missing else "dependency chain blocked or cyclic")
        issues.append((key, reason))
    return len(packages), ready, issues


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("leaves", help="Path to the local profile's leaves folder")
    args = parser.parse_args()
    try:
        folder = local(args.leaves)
        if not folder.is_dir():
            raise ValueError("Select a leaves folder")
        count, ready, issues = audit(folder)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    for key in sorted(ready):
        print(f"PASS {key}")
    for label, error in issues:
        print(f"FAIL {label}: {error}", file=sys.stderr)
    print(f"{len(ready)}/{count} enabled packs pass the static compatibility audit.")
    print("This does not test game startup, inputs, assets in use, or gameplay.")
    return 0 if count and not issues else 1


if __name__ == "__main__":
    sys.exit(main())
