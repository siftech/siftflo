// Wrapping a node's text into lines, the same way Python does
// (siftflo/text.py: read its notes). Both sides wrap with one table of
// character widths (text.json), one word-by-word rule, and the same
// arithmetic, in the same order, so a card's height is known in Python
// before the browser draws it; the canvas then draws exactly these lines.
// Strings are walked by code point (Array.from), as Python walks them.

import WIDTHS from "../../siftflo/text.json";

const SPACES = /[ \t\n\r]+/;
export const ELLIPSIS = "…";

/** A line's width in px at font `size`: its characters' advances, in order. */
export function textWidth(text, size, weight = "regular") {
  const table = WIDTHS[weight];
  let total = 0;
  for (const character of text) {
    total += table[character] ?? WIDTHS.default;
  }
  return total * size;
}

/**
 * `text` as at most `maxLines` lines of at most `width` px, and whether any
 * was cut: {lines, cut}. Words go on a line while they fit; a word wider
 * than a whole line is broken where it must be; past the last line, the
 * last one ends in "…".
 */
export function wrapText(text, width, { size, weight = "regular", maxLines }) {
  const words = String(text ?? "")
    .split(SPACES)
    .filter((word) => word);
  if (!words.length || maxLines < 1) {
    return { lines: [], cut: false };
  }
  const fits = (line) => textWidth(line, size, weight) <= width;
  const lines = [];
  let current = "";
  for (const whole of words) {
    let word = Array.from(whole);
    const candidate = current ? `${current} ${whole}` : whole;
    if (fits(candidate)) {
      current = candidate;
      continue;
    }
    if (current) {
      lines.push(current);
    }
    // A word too wide for any line is broken where it must be, keeping at
    // least one character a line so it always ends.
    while (!fits(word.join("")) && word.length > 1) {
      let cut = 1;
      while (cut < word.length - 1 && fits(word.slice(0, cut + 1).join(""))) {
        cut += 1;
      }
      lines.push(word.slice(0, cut).join(""));
      word = word.slice(cut);
    }
    current = word.join("");
  }
  if (current) {
    lines.push(current);
  }
  if (lines.length <= maxLines) {
    return { lines, cut: false };
  }
  const kept = lines.slice(0, maxLines);
  let last = Array.from(kept[kept.length - 1]);
  while (last.length && !fits(last.join("") + ELLIPSIS)) {
    last = last.slice(0, -1);
  }
  kept[kept.length - 1] = last.join("").replace(/ +$/, "") + ELLIPSIS;
  return { lines: kept, cut: true };
}
