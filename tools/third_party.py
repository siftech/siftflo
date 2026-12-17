"""Gather the licenses of the packages webpack bundled into siftflo's bundle,
into siftflo/THIRD_PARTY_LICENSES.txt, which the wheel ships beside it.

    python tools/third_party.py

MIT, ISC, and BSD licenses ask that their text travel with copies of the
code, and webpack keeps only the few that sit in a comment. Which packages
were bundled is read from the bundle's source map (every module it holds,
by path), so the list follows the build, not a list kept by hand; each
package's license text is read from node_modules. Run after webpack (`poe
build` does); exits 1 naming any bundled package it found no license for.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parents[1]
SOURCE_MAP = TOP / "siftflo" / "siftflo.min.js.map"
OUTPUT = TOP / "siftflo" / "THIRD_PARTY_LICENSES.txt"
MODULES = TOP / "node_modules"

# A package's license file, by the names packages use for it.
LICENSE_NAMES = (
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "LICENCE",
    "LICENCE.md",
    "license",
    "license.md",
)


def bundled_packages(sources: list[str]) -> list[str]:
    """The packages a source map's sources come from, sorted: the name after
    the last node_modules/ in each path (with its scope, if it has one)."""
    found = set()
    for source in sources:
        marker = source.rfind("node_modules/")
        if marker < 0:
            continue  # siftflo's own source
        parts = source[marker + len("node_modules/") :].split("/")
        name = "/".join(parts[:2]) if parts[0].startswith("@") else parts[0]
        found.add(name)
    return sorted(found)


def license_section(name: str, folder: Path) -> tuple[str, bool]:
    """A package's section of the file, and whether its license text was
    found: its name, version, and license, then the text."""
    package = json.loads((folder / "package.json").read_text("utf-8"))
    declared = package.get("license", "unknown")
    heading = f"{name} {package.get('version', '')}".strip()
    rule = "-" * 76
    for candidate in LICENSE_NAMES:
        path = folder / candidate
        if path.is_file():
            text = path.read_text("utf-8").strip()
            return f"{rule}\n{heading} ({declared})\n{rule}\n\n{text}\n", True
    # A few packages (react-compiler-runtime, say) ship no license file; their
    # package.json still says which license, which NOTICE credits.
    note = (
        f"License: {declared}, as its package.json declares (no license file shipped)."
    )
    return f"{rule}\n{heading} ({declared})\n{rule}\n\n{note}\n", declared != "unknown"


def main() -> int:
    if not SOURCE_MAP.is_file():
        print(f"No {SOURCE_MAP.name}: run webpack first (poe build).", file=sys.stderr)
        return 1
    sources = json.loads(SOURCE_MAP.read_text("utf-8"))["sources"]
    names = bundled_packages(sources)
    sections, missing = [], []
    for name in names:
        section, found = license_section(name, MODULES / name)
        sections.append(section)
        if not found:
            missing.append(name)
    header = (
        "Licenses of the packages bundled into siftflo.min.js, gathered from\n"
        "their own distributions when the bundle was built.\n"
    )
    OUTPUT.write_text(header + "\n" + "\n".join(sections), "utf-8")
    print(f"{OUTPUT.name}: {len(names)} packages ({', '.join(names)})")
    for name in missing:
        print(f"PROBLEM {name}: no license found", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
