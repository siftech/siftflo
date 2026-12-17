"""Check what `poetry build` made before it goes to PyPI: a wheel and a source
archive, the wheel holding every file siftflo needs at run time besides its
hand-written code (the bundle, its license notices, the generated component
classes, the presets) and its license files, and nothing it shouldn't
(tests, caches, the JavaScript's source or packages).

    python tools/check_dist.py dist

The bundle and the generated classes are ignored by git, built in the
publish job, and shipped by pyproject.toml's `include`: a wheel built
without them imports but draws nothing, so this runs in the publish
workflow, between building and uploading. (webpack's output isn't
byte-for-byte reproducible, so this checks the files are there, not their
hashes.) Prints what it found; exits 1 naming whatever is wrong.
"""

from __future__ import annotations

import fnmatch
import sys
import zipfile
from pathlib import Path

# Files the wheel must hold, as patterns over its member names, each with how
# many must match (a catalog per shipped language, both map resolutions).
REQUIRED = {
    "siftflo/__init__.py": 1,
    "siftflo/presets.py": 1,
    "siftflo/presets.json": 1,
    "siftflo/geometry.json": 1,
    "siftflo/siftflo.min.js": 1,
    # The bundled packages' licenses (React Flow's, zustand's, ...), as
    # tools/third_party.py gathers them; NOTICE names them too.
    "siftflo/THIRD_PARTY_LICENSES.txt": 1,
    "siftflo/Flow.py": 1,
    "siftflo/_imports_.py": 1,
    "siftflo/metadata.json": 1,
    "siftflo-*.dist-info/licenses/LICENSE": 1,
    "siftflo-*.dist-info/licenses/NOTICE": 1,
}

# Members no wheel should hold.
FORBIDDEN = [
    "tests/*",
    "src/*",
    "node_modules/*",
    "*/node_modules/*",
    "*/__pycache__/*",
    "*.pyc",
    "*/.DS_Store",
]


def wheel_problems(names: list[str]) -> list[str]:
    """What's wrong with a wheel holding these members: each required file
    missing (or too few of them), and each forbidden one present."""
    problems = []
    for pattern, wanted in REQUIRED.items():
        found = fnmatch.filter(names, pattern)
        if len(found) < wanted:
            problems.append(f"{pattern}: {len(found)} found, {wanted} needed")
    for pattern in FORBIDDEN:
        for name in fnmatch.filter(names, pattern):
            problems.append(f"{name}: shouldn't be in the wheel")
    return problems


def check(folder: Path) -> list[str]:
    """Problems with the distributions in `folder`: there must be one wheel
    and one source archive, and the wheel must pass wheel_problems."""
    wheels = sorted(folder.glob("*.whl"))
    archives = sorted(folder.glob("*.tar.gz"))
    problems = []
    if len(wheels) != 1:
        problems.append(f"{len(wheels)} wheels in {folder}, expected 1")
    if len(archives) != 1:
        problems.append(f"{len(archives)} source archives in {folder}, expected 1")
    for wheel in wheels:
        with zipfile.ZipFile(wheel) as archive:
            names = archive.namelist()
        size = wheel.stat().st_size / 1e6
        print(f"{wheel.name}: {len(names)} files, {size:.1f} MB")
        problems += [f"{wheel.name}: {problem}" for problem in wheel_problems(names)]
    return problems


def main(arguments: list[str]) -> int:
    folder = Path(arguments[0] if arguments else "dist")
    problems = check(folder)
    for problem in problems:
        print(f"PROBLEM {problem}")
    if not problems:
        print("The distributions hold what siftflo needs.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
