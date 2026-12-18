// A node's text drawn as the lines worked out for it (geometry.nodeText,
// and siftflo.geometry.node_text in Python), never wrapped again by the
// browser: each line is its own block, cut short with "…" only if the real
// font runs wider than the width table says (rare: the table leans wide).
// So a card is exactly as tall as Python said it would be.

/** Lines in a block (a description, a note). */
export function Lines({ lines, className, title }) {
  return (
    <div className={className} title={title}>
      {lines.map((line, index) => (
        <span key={index} className="sf-line">
          {line}
        </span>
      ))}
    </div>
  );
}

/**
 * A card's or container's title: one line cut short by the browser (its
 * kind's default), or the lines worked out for it (`titleLines` above 1).
 * Its tooltip is the whole title, and, where the description isn't shown
 * (a compact card), the description under it.
 */
export function TitleText({ title, lines, struck, tooltip }) {
  const classes = ["sf-card-title-text"];
  if (struck) {
    classes.push("sf-struck");
  }
  if (!lines) {
    return (
      <span className={classes.join(" ")} title={tooltip}>
        {title}
      </span>
    );
  }
  classes.push("sf-title-lines");
  return (
    <span className={classes.join(" ")} title={tooltip}>
      {lines.map((line, index) => (
        <span key={index} className="sf-line">
          {line}
        </span>
      ))}
    </span>
  );
}

/** A tooltip: the title, then the description when it isn't shown. */
export function tooltipOf(data, descriptionShown) {
  if (!data.description || descriptionShown) {
    return data.title;
  }
  return data.title ? `${data.title}\n${data.description}` : data.description;
}
