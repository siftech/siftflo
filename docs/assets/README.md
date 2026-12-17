# siftflo's logo

| File | What it's for |
|---|---|
| `siftflo-logo-light.svg`, `siftflo-logo-dark.svg` | The logo, for light and dark backgrounds. The masters: edit these. |
| `siftflo-logo-mono.svg` | The logo in one color (SIFT dark), for mid grays, where neither the purple nor the teal has contrast; the card's lines and ports are cut out of it, not drawn in white. |
| `siftflo-logo-light.png`, `siftflo-logo-dark.png` | The README's header, rendered from the SVGs at 1280 px wide. PNG because PyPI proxies README images, which works reliably for PNGs. |
| `siftflo-mark.svg`, `siftflo-mark.png` | The square mark, for avatars and favicons (the PNG is 512 px). |
| `siftflo-social-preview.png` | GitHub's social preview card, 1280×640. Not used from here: upload it under the repository's Settings → General → Social preview. |

The design draws what siftflo draws. A card (SIFT purple, `#a000aa`) with
a title bar and three rows takes three inputs, fading in from the left,
their nodes out of view, each at its row's port, as siftflo places a
card's ports. From its output port an edge leaves level, follows the curve
of the s at a steady distance, and arrives level at the i's dot: a glyph
ringed in teal (`#46a0a0`), as siftflo rings a node by its confidence, the
edge fading from one color to the other as siftflo's edges do. On dark, the
purple and teal step lighter (`#c864d7`, `#6db8b8`) and the word turns
white. The square mark is the same story in two letters: an s in the card,
plugged into an f in an inked glyph, ringed.

The letters are Montserrat SemiBold, upright and lowercase, as in the logos
of SIFT and its other projects, converted to outlines, so the SVGs need no
font. Montserrat is under the SIL Open Font License.

After editing an SVG, render its PNG again at the same size (any SVG
renderer will do), and check both on white and on GitHub's dark background
(`#0d1117`). The mark holds up as a favicon by its two shapes, a purple
block and a ringed dark dot; its letters and inputs are texture at 16 px,
which is fine.
