"""Browser tests: siftflo's canvas in a real Dash app, in headless Chromium,
clicked as a person would.

    poetry run poe setup         # once: the JavaScript packages, Chromium
    poetry run poe build         # the bundle and the component classes
    poetry run poe test-browser  # just these

Without Playwright, its browser, or a build, these skip, saying what to run.
"""

import importlib.util
import threading

import pytest

playwright_api = pytest.importorskip(
    "playwright.sync_api",
    reason="browser tests need Playwright: poetry install, then poetry run poe setup",
)
dash = pytest.importorskip("dash")

import siftflo

if importlib.util.find_spec("siftflo._imports_") is None:
    pytest.skip(
        "siftflo isn't built here: poetry run poe build",
        allow_module_level=True,
    )


@pytest.fixture(scope="session")
def browser():
    """Headless Chromium, for the whole session."""
    with playwright_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch()
        except Exception as problem:  # Playwright's browser isn't installed
            pytest.skip(
                f"no Chromium for Playwright; run: poetry run poe setup ({problem})",
            )
        yield launched
        launched.close()


@pytest.fixture
def page(browser):
    """A fresh page per test, wide enough for a canvas, with every page error
    kept in page.errors."""
    opened = browser.new_page(viewport={"width": 1400, "height": 900})
    opened.errors = []
    opened.on("pageerror", lambda error: opened.errors.append(str(error)))
    yield opened
    opened.close()


@pytest.fixture
def serve():
    """serve(layout, callbacks=None): start a Dash app showing `layout` on
    React 19 (which siftflo needs), in a background thread; returns its
    address. callbacks(app), if given, registers the app's callbacks."""
    from werkzeug.serving import make_server

    setter = getattr(
        getattr(dash, "_dash_renderer", None),
        "_set_react_version",
        None,
    )
    if setter is None:
        pytest.skip("this Dash can't serve React 19 (no _set_react_version)")
    setter(siftflo.REACT_VERSION)
    servers = []

    def start(layout, callbacks=None):
        app = dash.Dash(__name__)
        app.layout = layout
        if callbacks is not None:
            callbacks(app)
        server = make_server("127.0.0.1", 0, app.server, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}/"

    yield start
    for server in servers:
        server.shutdown()
