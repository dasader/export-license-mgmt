# backend/tests/conftest.py
import sys
import os

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


@pytest.fixture
def make_client():
    """Build a TestClient bound to a given items.json path, with cache isolation."""
    import main as m

    original = os.environ.get("DATA_PATH")

    def _make(data_path: str) -> TestClient:
        os.environ["DATA_PATH"] = data_path
        m._reset_cache()
        return TestClient(m.app)

    yield _make
    m._reset_cache()
    if original is None:
        os.environ.pop("DATA_PATH", None)
    else:
        os.environ["DATA_PATH"] = original
