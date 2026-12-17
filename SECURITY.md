# Security

## Reporting a vulnerability

Please report vulnerabilities privately, not in a public issue, so they can be
fixed before they're known: on GitHub, the repository's Security tab, "Report a
vulnerability" ([report one](https://github.com/siftech/siftflo/security/advisories/new)).
The report stays private until a fix is released.

Say what you found, how to reproduce it, and which version. We'll acknowledge
your report, keep you posted as we fix it, and credit you when the fix is
released, unless you'd rather not be named.

## Supported versions

Fixes go into the latest release. siftflo is below 1.0, so upgrade to the
latest version for security fixes.

## What the canvas loads

A node's `image` is loaded by the viewer's browser, from wherever its address
points, with no referrer sent. A picture from a third-party site tells that
site someone viewed it: an app showing sensitive graphs can serve pictures
through its own server instead.
