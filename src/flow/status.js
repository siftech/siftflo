// A node's status (how it's doing: pending, running, done, ...) and its
// marks (set apart without changing what it means: new, proposed, removed,
// ...), from the vocabulary's `statuses` and `marks`.
//
// Both are ink by default (round 11b): a status's icon, like a kind's,
// says it by its shape, its word shown at once on hover; a mark is a chip
// with its word, right-justified above the node, where the status sits.
// Color is the view's to give: a card's border and a glyph's ring may
// already be a confidence, so a status or a mark takes a color only when
// the app gives it one (a status's `accent`, a mark's `outline`).

import { createContext, useContext } from "react";
import { fill, useLabels } from "./labels";
import { colorOf } from "./vocabulary";
import { ICON_DATA } from "./geometry";

// The built-in status icons, in a 14 x 14 box, stroked (icons.json, which
// Python's legend reads too); "dot" is a status the vocabulary gives no icon.
export const STATUS_ICONS = ICON_DATA.statuses;

// How statuses show: "icon" (the default), "word", "both", or "none".
export const StatusStyleContext = createContext("icon");

function iconPath(spec, name) {
  if (spec.icon && typeof spec.icon === "object") {
    return spec.icon.path;
  }
  return STATUS_ICONS[spec.icon || name] || STATUS_ICONS.dot;
}

/** A status's color: its accent, when the app gives one; else ink. */
function accentOf(spec) {
  return spec.accent ? colorOf(spec.accent, null, "var(--sf-ink)") : "var(--sf-ink)";
}

function StatusIcon({ spec, name, size }) {
  return (
    <svg
      className={name === "running" ? "sf-status-icon sf-spinning" : "sf-status-icon"}
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 14 14"
    >
      <path
        d={iconPath(spec, name)}
        fill="none"
        stroke={accentOf(spec)}
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** A card's status, at its title row's right: its icon (its word on
 * hover), its word, or both. */
export function CardStatus({ status, spec }) {
  const style = useContext(StatusStyleContext);
  const labels = useLabels();
  if (!spec || style === "none") {
    return null;
  }
  const word = spec.label || status;
  return (
    <span
      className={`sf-status sf-status-as-${style}`}
      data-word={style === "icon" ? word : undefined}
      role="img"
      aria-label={fill(labels.status, { label: word })}
      style={{ "--sf-accent": accentOf(spec) }}
    >
      {style === "word" ? null : <StatusIcon spec={spec} name={status} size={14} />}
      {style === "icon" ? null : <span className="sf-status-word">{word}</span>}
    </span>
  );
}

/** A glyph's status: a small mark at its lower left (the badge keeps the
 * upper right), its word on hover. */
export function GlyphStatus({ status, spec }) {
  const style = useContext(StatusStyleContext);
  const labels = useLabels();
  if (!spec || style === "none") {
    return null;
  }
  const word = spec.label || status;
  return (
    <span
      className="sf-glyph-status sf-status"
      data-word={word}
      role="img"
      aria-label={fill(labels.status, { label: word })}
    >
      <StatusIcon spec={spec} name={status} size={11} />
    </span>
  );
}

/** A running card's progress: a thin line along its title row's foot. */
export function Progress({ progress, spec }) {
  if (progress === undefined || progress === null) {
    return null;
  }
  const share = Math.max(0, Math.min(1, Number(progress) || 0));
  return (
    <span className="sf-progress" style={{ "--sf-accent": accentOf(spec || {}) }}>
      <span style={{ width: `${share * 100}%` }} />
    </span>
  );
}

/** A mark's color: its outline, when the app gives one. */
export function markColor(mark, fallback) {
  return mark.outline ? colorOf(mark.outline, null, fallback) : fallback;
}

/** A node's marks: chips with their words, right-justified above it (on
 * a glyph, centered), in the order given. */
export function MarkChips({ marks }) {
  if (!marks || !marks.length) {
    return null;
  }
  return (
    <span className="sf-mark-chips">
      {marks.map((mark) => (
        <span
          key={mark.name}
          className="sf-mark-chip"
          style={{
            borderColor: markColor(mark, "var(--sf-line)"),
            borderStyle: mark.dash === "dashed" ? "dashed" : "solid",
          }}
        >
          {mark.label || mark.name}
        </span>
      ))}
    </span>
  );
}
