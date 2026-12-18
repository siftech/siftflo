// The app's vocabulary: named kinds of nodes, ports, and edges, each a small
// spec of how it looks. siftflo ships presets (presets.json, which Python
// reads too); an app picks one and extends it with kinds of its own, so a new
// kind of port is one more entry in the app's dict, not a siftflo release.

import PRESETS from "../../siftflo/presets.json";
import GEOMETRY from "../../siftflo/geometry.json";

export { PRESETS };

// The fields whose values are one of a few names, by section: a value
// outside them is reported once, for its kind, and drawn as if unset (a
// small glyph at its family's size; an edge kind's labels by edgeLabels).
// Python's check_graph reports the same (siftflo.graph.CHOICES).
export const CHOICES = {
  nodes: { size: Object.keys(GEOMETRY.glyph.sizes), portSpacing: ["top", "even"] },
  edges: { labels: ["always", "hover", "off"], outline: [true, false] },
};

/** Report each kind's field whose value isn't one of its choices. */
function checkChoices(vocabulary, problems) {
  for (const [section, fields] of Object.entries(CHOICES)) {
    for (const [kind, spec] of Object.entries(vocabulary[section])) {
      for (const [field, choices] of Object.entries(fields)) {
        const value = spec[field];
        if (value === undefined || value === null || choices.includes(value)) {
          continue;
        }
        problems.push({
          problem: "unknown choice",
          section,
          kind,
          field,
          value,
          detail: `${section} kind "${kind}": ${field} is one of ${choices.join(", ")}, not "${value}"; drawn as if unset`,
        });
      }
    }
  }
}

const SECTIONS = ["nodes", "ports", "edges", "callouts", "statuses", "marks"];

/**
 * A preset extended by an app's vocabulary, two levels deep: each section
 * (nodes, ports, edges, callouts) keeps the preset's kinds, each kind the app names is
 * the preset's spec with the app's fields over it, and a kind set to null is
 * removed. Python's siftflo.presets.extend merges the same way.
 */
export function extend(preset, overrides) {
  const merged = {};
  for (const section of SECTIONS) {
    const kinds = { ...((preset && preset[section]) || {}) };
    const changes = (overrides && overrides[section]) || {};
    for (const [name, spec] of Object.entries(changes)) {
      if (spec === null) {
        delete kinds[name];
      } else {
        kinds[name] = { ...(kinds[name] || {}), ...spec };
      }
    }
    // Every section has a default, so an unnamed kind always has a look.
    kinds.default = kinds.default || {};
    merged[section] = kinds;
  }
  return merged;
}

/**
 * The vocabulary a canvas draws with: the named preset (or the workflow one,
 * reporting an unknown name) extended by the app's own. With no preset
 * named, the app's vocabulary is the whole of it, as siftflo's Python graph
 * classes send theirs, merged already.
 */
export function resolveVocabulary(presetName, overrides, problems) {
  if (presetName === undefined || presetName === null) {
    const vocabulary = extend({}, overrides);
    checkChoices(vocabulary, problems);
    return vocabulary;
  }
  let preset = PRESETS[presetName];
  if (!preset) {
    problems.push({
      problem: "unknown preset",
      preset: presetName,
      detail: `no preset named "${presetName}"; drew with "workflow"`,
    });
    preset = PRESETS.workflow;
  }
  const vocabulary = extend(preset, overrides);
  checkChoices(vocabulary, problems);
  return vocabulary;
}

/**
 * A kind's spec in a section, or the section's default, reporting a kind
 * the vocabulary doesn't have (as a missing port is: drawn, and reported).
 */
export function kindSpec(vocabulary, section, kind, problems, where) {
  const kinds = vocabulary[section];
  if (kind === undefined || kind === null || kind === "default") {
    return kinds.default;
  }
  if (!(kind in kinds)) {
    problems.push({
      problem: "unknown kind",
      section,
      kind,
      ...where,
      detail: `no ${section} kind named "${kind}"; drew the default`,
    });
    return kinds.default;
  }
  return kinds[kind];
}

// Colors by reference: a theme's name for one, "none", or a color itself.
const THEME_COLORS = {
  ink: "var(--sf-ink)",
  muted: "var(--sf-muted)",
  line: "var(--sf-line)",
  edge: "var(--sf-edge)",
  card: "var(--sf-card)",
  ground: "var(--sf-ground)",
  glyph: "var(--sf-glyph)",
  selection: "var(--sf-selection)",
};

/**
 * A spec's color as CSS: a theme name ("ink", "muted", ...) becomes its CSS
 * variable, "data" the item's own color (or `fallback` when it has none),
 * "none" the card behind it (a hollow mark), and anything else is a color.
 */
export function colorOf(reference, itemColor, fallback = null) {
  if (reference === undefined || reference === null) {
    return fallback;
  }
  if (reference === "data") {
    return firstColor(itemColor) || fallback;
  }
  if (reference === "none") {
    return "var(--sf-card)";
  }
  return THEME_COLORS[reference] || reference;
}

/** An item's color: a string, or the first of a [from, to] pair. */
export function firstColor(color) {
  if (Array.isArray(color)) {
    return color[0] || null;
  }
  return color || null;
}
