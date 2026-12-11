"""Print, as a JSON list, the molecule scenarios that a change can affect.

Usage: python3 .github/molecule_scenarios.py [CHANGED_FILE ...]

The changed files are read from the arguments, or from stdin, one per line.
With --all, every scenario is printed.

A scenario depends on its own directory in extensions/molecule/, and on every
role and playbook it reaches through pypb.homelab.<name> references, followed
through roles and playbooks in turn. A filter or module plugin counts as used
where its name appears in those files. A change to anything that could affect
every scenario, such as meta/runtime.yml, the CI workflow or another kind of
plugin, selects them all. Documentation and files that molecule doesn't use select none.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "extensions" / "molecule"
REF = re.compile(r"pypb\.homelab\.([a-z0-9_]+)")

# Changes here run every scenario.
EVERYTHING = (
    ".github/workflows/ci.yml",
    ".github/molecule_scenarios.py",
    "meta/",
    "plugins/",
    "extensions/",
)
# Plugin types whose plugins are used by name in roles and playbooks.
NAMED_PLUGINS = (
    "plugins/filter/",
    "plugins/modules/",
    "plugins/lookup/",
    "plugins/test/",
)


def files_under(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return [p for p in path.rglob("*") if p.is_file()]


def read(path: Path) -> str:
    try:
        return path.read_text()
    except UnicodeDecodeError:
        return ""


def dependencies(scenario: str) -> set[str]:
    """Paths, relative to the repository, that the scenario depends on."""
    seen: set[Path] = set()
    pending = [SCENARIOS / scenario]
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        for file in files_under(path):
            if file.suffix == ".md":
                continue
            for name in REF.findall(read(file)):
                for target in (
                    ROOT / "roles" / name,
                    ROOT / "playbooks" / f"{name}.yml",
                ):
                    if target.exists():
                        pending.append(target)
    return {
        str(f.relative_to(ROOT))
        for path in seen
        for f in files_under(path)
        if f.suffix != ".md"
    }


def affected(scenario: str, deps: set[str], changed: str) -> bool:
    if changed in deps:
        return True
    if changed.startswith(f"extensions/molecule/{scenario}/"):
        return True
    if changed.startswith(NAMED_PLUGINS):
        # The plugin's name, or for a file holding several filters, any of the
        # names in its documentation files beside it.
        stem = Path(changed).stem
        return any(
            stem in read(ROOT / dep)
            for dep in deps
            if dep.startswith(("roles/", "playbooks/"))
        )
    return False


def main() -> None:
    scenarios = sorted(
        p.name for p in SCENARIOS.iterdir() if (p / "molecule.yml").is_file()
    )
    args = sys.argv[1:]
    if args == ["--all"]:
        print(json.dumps(scenarios))
        return
    lines = args or sys.stdin.read().splitlines()
    changed = [
        line.strip()
        for line in lines
        if line.strip() and not line.strip().endswith(".md")
    ]
    scenario_dirs = tuple(f"extensions/molecule/{s}/" for s in scenarios)

    for path in changed:
        if path.startswith(scenario_dirs) or path.startswith(NAMED_PLUGINS):
            continue
        if path.startswith(EVERYTHING):
            print(json.dumps(scenarios))
            return

    deps = {s: dependencies(s) for s in scenarios}
    selected = [
        s for s in scenarios if any(affected(s, deps[s], path) for path in changed)
    ]
    print(json.dumps(selected))


if __name__ == "__main__":
    main()
