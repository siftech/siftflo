"""tools/third_party.py, which gathers the bundled packages' licenses: which
packages a source map names, and each one's section."""

import importlib.util
import json
from pathlib import Path

_TOOL = Path(__file__).resolve().parents[1] / "tools" / "third_party.py"
_spec = importlib.util.spec_from_file_location("third_party", _TOOL)
third_party = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(third_party)


def test_packages_are_read_from_module_paths():
    sources = [
        "webpack://siftflo/./src/flow/Canvas.js",
        "webpack://siftflo/./node_modules/@xyflow/react/dist/index.js",
        "webpack://siftflo/./node_modules/@xyflow/react/dist/style.css",
        "webpack://siftflo/./node_modules/d3-zoom/src/zoom.js",
        "webpack://siftflo/./node_modules/a/node_modules/nested/index.js",
    ]
    assert third_party.bundled_packages(sources) == [
        "@xyflow/react",
        "d3-zoom",
        "nested",
    ]


def test_a_section_holds_the_license_text(tmp_path):
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "zustand", "version": "5.1.0", "license": "MIT"}),
    )
    (tmp_path / "LICENSE").write_text(
        "MIT License\n\nCopyright (c) 2019 Paul Henschel\n"
    )
    section, found = third_party.license_section("zustand", tmp_path)
    assert found
    assert "zustand 5.1.0 (MIT)" in section
    assert "Copyright (c) 2019 Paul Henschel" in section


def test_a_package_without_a_license_file_names_its_declared_one(tmp_path):
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "runtime", "version": "1.0.0", "license": "MIT"}),
    )
    section, found = third_party.license_section("runtime", tmp_path)
    assert found
    assert "License: MIT, as its package.json declares" in section


def test_a_package_with_no_license_at_all_is_a_problem(tmp_path):
    (tmp_path / "package.json").write_text(json.dumps({"name": "mystery"}))
    _, found = third_party.license_section("mystery", tmp_path)
    assert not found
