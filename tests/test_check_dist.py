"""tools/check_dist.py, which checks a build's wheel before it's published:
run against wheels made here, a complete one and broken ones."""

import importlib.util
import zipfile
from pathlib import Path

_TOOL = Path(__file__).resolve().parents[1] / "tools" / "check_dist.py"
_spec = importlib.util.spec_from_file_location("check_dist", _TOOL)
check_dist = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_dist)

COMPLETE = [
    "siftflo/__init__.py",
    "siftflo/presets.py",
    "siftflo/presets.json",
    "siftflo/geometry.json",
    "siftflo/siftflo.min.js",
    "siftflo/siftflo.min.js.map",
    "siftflo/siftflo.min.js.LICENSE.txt",
    "siftflo/THIRD_PARTY_LICENSES.txt",
    "siftflo/Flow.py",
    "siftflo/_imports_.py",
    "siftflo/metadata.json",
    "siftflo-0.1.0.dist-info/METADATA",
    "siftflo-0.1.0.dist-info/licenses/LICENSE",
    "siftflo-0.1.0.dist-info/licenses/NOTICE",
]


def built(folder, names):
    """A dist folder with a wheel holding `names`, and a source archive."""
    with zipfile.ZipFile(folder / "siftflo-0.1.0-py3-none-any.whl", "w") as wheel:
        for name in names:
            wheel.writestr(name, "")
    (folder / "siftflo-0.1.0.tar.gz").write_bytes(b"")
    return folder


def test_a_complete_build_passes(tmp_path):
    assert check_dist.check(built(tmp_path, COMPLETE)) == []
    assert check_dist.main([str(tmp_path)]) == 0


def test_a_wheel_built_without_the_bundle_fails(tmp_path):
    """The bundle and generated classes are ignored by git: a wheel built
    without running the build first would import but draw nothing."""
    names = [
        name
        for name in COMPLETE
        if name not in ("siftflo/siftflo.min.js", "siftflo/Flow.py")
    ]
    problems = "\n".join(check_dist.check(built(tmp_path, names)))
    assert "siftflo/siftflo.min.js: 0 found, 1 needed" in problems
    assert "siftflo/Flow.py: 0 found, 1 needed" in problems
    assert check_dist.main([str(tmp_path)]) == 1


def test_sources_packages_and_caches_are_named(tmp_path):
    names = COMPLETE + [
        "src/flow/Canvas.js",
        "node_modules/@xyflow/react/package.json",
        "tests/test_presets.py",
        "siftflo/__pycache__/presets.cpython-312.pyc",
    ]
    problems = "\n".join(check_dist.check(built(tmp_path, names)))
    assert "src/flow/Canvas.js: shouldn't be in the wheel" in problems
    assert "node_modules/@xyflow/react/package.json" in problems
    assert "tests/test_presets.py: shouldn't be in the wheel" in problems
    assert "__pycache__" in problems


def test_a_folder_without_a_build_says_so(tmp_path):
    problems = check_dist.check(tmp_path)
    assert any("0 wheels" in problem for problem in problems)
    assert any("0 source archives" in problem for problem in problems)
