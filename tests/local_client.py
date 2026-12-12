from unittest.mock import patch
from fastapi.testclient import TestClient


def local_client(case, app):
    from app.access import Access
    access = Access({"alice": "test-a", "bob": "test-b"})
    case.enterContext(patch.object(app.state, "access", access))
    client = TestClient(app, base_url="http://127.0.0.1")
    client.auth = ("alice", "test-a")
    return client
