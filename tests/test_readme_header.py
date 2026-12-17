"""The README's header: the logo and badges at the top of the README, as
GitHub and PyPI show it."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
README = (ROOT / "README.md").read_text("utf-8")
RAW_ASSETS = "https://raw.githubusercontent.com/siftech/siftflo/main/docs/assets/"


def test_the_readme_header_images_are_in_the_repository():
    # The header links its images by full URL, so PyPI can show them away
    # from the repository; each must name a file that's actually here, or
    # the header breaks on GitHub and PyPI alike, silently.
    linked = re.findall(re.escape(RAW_ASSETS) + r"([\w.-]+)", README)
    assert {"siftflo-logo-light.png", "siftflo-logo-dark.png"} <= set(linked)
    for name in linked:
        assert (ASSETS / name).is_file(), name


def test_the_logo_needs_no_font():
    # Letters are outlined, so the logo looks the same wherever it's shown.
    for name in (
        "siftflo-logo-light.svg",
        "siftflo-logo-dark.svg",
        "siftflo-logo-mono.svg",
        "siftflo-mark.svg",
    ):
        svg = (ASSETS / name).read_text("utf-8")
        assert "<text" not in svg and "font-family" not in svg, name


def test_the_check_badge_names_a_workflow_that_exists():
    # A badge for a renamed or deleted workflow shows "no status" forever.
    for workflow in re.findall(r"actions/workflows/([\w.-]+\.yml)/badge", README):
        assert (ROOT / ".github" / "workflows" / workflow).is_file(), workflow


def test_the_pypi_badges_read_siftflo_s_own_page():
    # siftflo is on PyPI (0.3.0 was the first release): its version, and
    # the Python versions its classifiers name, come from there, as
    # sifti's do.
    assert "https://img.shields.io/pypi/v/siftflo" in README
    assert "https://img.shields.io/pypi/pyversions/siftflo" in README
    assert "required-version-toml" not in README
