// The canvas's few words: the level buttons' names, and a note mark's and
// a status's spoken labels. English by default; an app in another language passes its
// own through the `labels` prop.

import { createContext, useContext } from "react";

export const DEFAULT_LABELS = {
  full: "Full",
  compact: "Compact",
  glyph: "Glyph",
  // Templates: {level} is one of the three names above, {text} a note's.
  detail: "{level} detail",
  note: "Note: {text}",
  status: "Status: {label}",
};

export const LabelsContext = createContext(DEFAULT_LABELS);

/** The labels in use: the app's over the defaults. */
export function useLabels() {
  return useContext(LabelsContext);
}

/** A template with its {names} filled in. */
export function fill(template, values) {
  return String(template).replace(/\{(\w+)\}/g, (whole, name) =>
    name in values ? String(values[name]) : whole,
  );
}
