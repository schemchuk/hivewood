"""Tests run on classic art unless a test says otherwise (T49).

The shipped `characters/style.yaml` is `drawn` since T49, but most tests copy only parts of the
repo (no drawn art) or read the sample episode, which uses classic scene ids. So the style file's
name is pointed at one that does not exist (a missing file means classic) for every test; a test
that writes its own style goes through `style.STYLE_YAML` and still works. A test of the file
that ships is marked `@pytest.mark.shipped_style`.
"""

from pathlib import Path

import pytest

from hivewood import style


def pytest_configure(config):
    config.addinivalue_line("markers", "shipped_style: reads the real characters/style.yaml")


CLASSIC = Path("characters/style.test-classic.yaml")
SHIPPED = style.STYLE_YAML


@pytest.fixture(scope="session", autouse=True)
def _classic_session():
    """Session-wide, so module-scoped fixtures see classic too."""
    patch = pytest.MonkeyPatch()
    patch.setattr(style, "STYLE_YAML", CLASSIC)
    yield
    patch.undo()


@pytest.fixture(autouse=True)
def _shipped_when_marked(request, monkeypatch):
    if request.node.get_closest_marker("shipped_style") is not None:
        monkeypatch.setattr(style, "STYLE_YAML", SHIPPED)


@pytest.fixture(autouse=True)
def _no_outro(request, monkeypatch):
    """Most tests build fake videos; only `test_outro.py` appends the real clip (T93)."""
    if request.module.__name__.endswith("test_outro"):
        return
    monkeypatch.setattr("hivewood.outro.append", lambda video, clip: False)
