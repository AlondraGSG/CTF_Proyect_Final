import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings
from medicore_common.tokens import generate_keypair


@pytest.fixture
def client() -> tuple[TestClient, object]:
    private, public = generate_keypair()
    application = create_app(Settings(public_key=public))
    return TestClient(application), private
