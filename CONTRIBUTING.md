# Contributing

Thank you for your interest in siftflo.

**Issues are welcome; pull requests aren't accepted for now.** Please
[open an issue](https://github.com/siftech/siftflo/issues) for a bug, a
question, or an idea. For a bug, say what you did, what you expected, what
happened instead, and which versions of siftflo, Python, Dash, and your
browser you're using; a few lines of code reproducing it help most.

Security problems go to private reporting instead: see [SECURITY.md](SECURITY.md).

## Working on siftflo

To run siftflo's checks on your own copy (to try a fix you then describe in
an issue, say), with Node 22 or later and Poetry:

```bash
poetry install
poetry run poe setup   # npm ci, and Chromium for the browser tests
poetry run poe check   # build, format, lint, tests
```

The [README](README.md#development) describes the tests and tools.
