"""The presets: well-formed, as documented, and extended as the canvas
extends them."""

import pytest

from siftflo import presets
from siftflo.presets import PRESETS, PROVENANCE, WORKFLOW, extend, preset

# The fields each section's specs may use, and the values a few may take,
# as siftflo.presets documents them (and the canvas reads them).
FIELDS = {
    "nodes": {
        "shape",
        "family",
        "icon",
        "picture",
        "border",
        "width",
        "size",
        "label",
        "titleLines",
        "portSpacing",
    },
    "ports": {"shape", "fill", "stroke", "size"},
    "edges": {
        "dash",
        "opacity",
        "mid",
        "end",
        "weight",
        "takesColor",
        "join",
        "labels",
        "label",
        "outline",
    },
    "callouts": {"icon", "accent", "label"},
    "statuses": {"icon", "label", "accent"},
    "marks": {"label", "outline", "dash", "strike", "toggle", "icon", "offer"},
}
CHOICES = {
    ("nodes", "shape"): {"card", "glyph", "container"},
    ("nodes", "family"): {"doing", "known", "judged"},
    ("nodes", "picture"): {"round", "square"},
    ("nodes", "border"): {"solid", "dashed"},
    ("ports", "shape"): {"dot", "square", "diamond", "none"},
    ("edges", "mid"): {"chevron"},
    ("edges", "end"): {"arrow", "bar", "circle"},
    ("edges", "join"): {"any"},
    ("marks", "dash"): {"dashed"},
    ("nodes", "size"): {"small"},
    ("nodes", "portSpacing"): {"top", "even"},
    ("edges", "labels"): {"always", "hover", "off"},
    ("edges", "outline"): {True, False},
}


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_each_preset_has_every_section_and_a_default(name):
    vocabulary = PRESETS[name]
    assert set(vocabulary) == set(presets.SECTIONS)
    for section in presets.SECTIONS:
        assert "default" in vocabulary[section]


@pytest.mark.parametrize("name", sorted(PRESETS))
def test_each_spec_uses_only_documented_fields_and_values(name):
    for section, kinds in PRESETS[name].items():
        for kind, spec in kinds.items():
            assert set(spec) <= FIELDS[section], (section, kind)
            for field, value in spec.items():
                allowed = CHOICES.get((section, field))
                if allowed is not None:
                    assert value in allowed, (section, kind, field, value)


def test_provenance_marks_bearing_by_shape_in_ink():
    """Round 9's decision (Scott): filled square supports, hollow counters,
    no color, so confidence keeps color to itself."""
    ports = PROVENANCE["ports"]
    assert ports["supports"] == {"shape": "square", "fill": "ink"}
    assert ports["counters"] == {"shape": "square", "fill": "none", "stroke": "ink"}
    assert ports["assumes"]["shape"] == "diamond"


def test_edges_that_carry_no_confidence_take_no_color():
    edges = PROVENANCE["edges"]
    assert edges["dependency"]["takesColor"] is False
    assert edges["flow"]["takesColor"] is False
    assert "takesColor" not in edges["usage"]  # colored by default


def test_agents_pictures_are_round_and_records_square():
    nodes = PROVENANCE["nodes"]
    for agent in ("person", "organization", "software"):
        assert nodes[agent]["picture"] == "round"
    for record in ("document", "page", "place"):
        assert nodes[record].get("picture", "square") == "square"


def test_alternatives_join_as_any_one_of_them():
    """Round 7: only "any one of these" has a mark, the arc; which edges
    are alternatives is the app's to say, by kind."""
    assert PROVENANCE["edges"]["alternative"]["join"] == "any"
    assert "join" not in PROVENANCE["edges"]["usage"]


def test_both_presets_have_containers_and_callout_kinds():
    for vocabulary in (WORKFLOW, PROVENANCE):
        assert vocabulary["nodes"]["group"]["shape"] == "container"
        assert {"default", "agent", "person"} <= set(vocabulary["callouts"])


def test_extend_adds_changes_and_removes_kinds():
    mine = extend(
        PROVENANCE,
        {
            "ports": {
                "weighs": {"shape": "diamond", "fill": "muted"},
                "supports": {"fill": "#2f8a57"},  # colored, keeping the square
            },
            "edges": {"implied": None},
        },
    )
    assert mine["ports"]["weighs"] == {"shape": "diamond", "fill": "muted"}
    assert mine["ports"]["supports"] == {"shape": "square", "fill": "#2f8a57"}
    assert "implied" not in mine["edges"]
    assert mine["nodes"] == PROVENANCE["nodes"]


def test_extend_changes_neither_argument():
    overrides = {"ports": {"supports": {"fill": "red"}}}
    before = preset("provenance")
    extend(PROVENANCE, overrides)
    assert PROVENANCE == before
    assert overrides == {"ports": {"supports": {"fill": "red"}}}


def test_extend_keeps_a_default_even_when_removed():
    mine = extend(WORKFLOW, {"edges": {"default": None}})
    assert mine["edges"]["default"] == {}


def test_extend_names_an_unknown_section():
    with pytest.raises(KeyError, match="shapes"):
        extend(WORKFLOW, {"shapes": {}})


def test_preset_copies_and_names_unknown_ones():
    copy = preset("workflow")
    copy["nodes"]["task"]["icon"] = "tool"
    assert PRESETS["workflow"]["nodes"]["task"]["icon"] == "work"
    with pytest.raises(KeyError, match="provenance, workflow"):
        preset("nonesuch")


def test_the_module_constants_are_copies():
    WORKFLOW["nodes"]["task"]["icon"] = "tool"
    try:
        assert PRESETS["workflow"]["nodes"]["task"]["icon"] == "work"
    finally:
        WORKFLOW["nodes"]["task"]["icon"] = "work"
