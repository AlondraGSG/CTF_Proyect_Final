import os

os.environ["MEDICORE_ARGON_TEST"] = "1"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_store() -> None:
    app.state.store.reset()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
