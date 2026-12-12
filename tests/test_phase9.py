import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from local_client import local_client

sys.path.insert(0, str(Path("backend").resolve()))
from app import main
from app.access import Access


class AccessTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(main, "HISTORY_DB", Path(temp) / "history.db"))
        self.client = self.enterContext(local_client(self, main.app))

    def test_auth_before_body_and_assets(self):
        self.client.auth = None
        for path in ("/app/", "/app/app.js", "/api/history", "/docs"):
            self.assertEqual(self.client.get(path).status_code, 401)
        self.client.auth = ("alice", "wrong")
        self.assertEqual(self.client.post("/api/predict").status_code, 401)
        self.assertFalse(main.HISTORY_DB.exists())
        with patch.object(main.app.state, "access", Access({})):
            self.assertEqual(self.client.get("/api/history").status_code, 503)

    def test_cross_site(self):
        for headers in ({"Origin": "https://example.org"}, {"Host": "example.org"},
                        {"Sec-Fetch-Site": "cross-site"}):
            self.assertEqual(self.client.delete("/api/history", headers=headers).status_code, 403)

    def test_limits_and_recovery(self):
        access = main.app.state.access
        with patch("app.access.monotonic", return_value=10):
            for _ in range(30):
                self.assertTrue(access.allow(("alice", True), 30))
            self.assertEqual(self.client.post("/api/upload").status_code, 429)
        with patch("app.access.monotonic", return_value=71):
            with patch.object(access, "active", 2):
                r = self.client.post("/api/predict")
                self.assertEqual(r.json()["error"]["code"], "server_busy")
            self.assertEqual(self.client.post("/api/upload").status_code, 422)
            self.assertEqual(access.active, 0)

    def test_isolated_read_and_delete(self):
        with main.history_connection() as db:
            db.execute("CREATE TABLE history (id TEXT)")
            db.execute("INSERT INTO history VALUES ('legacy')")
            for name in ("alice", "bob"):
                db.execute("INSERT INTO account_history VALUES (?,?,?,?)",
                           (name, name, "2026", main.json.dumps({"id": name})))
        self.assertEqual(self.client.get("/api/history").json()["items"], [{"id": "alice"}])
        self.assertEqual(self.client.delete("/api/history").json(), {"deleted": 1})
        self.assertEqual(self.client.get("/api/history").json()["items"], [])
        self.client.auth = ("bob", "test-b")
        self.assertEqual(self.client.get("/api/history").json()["items"], [{"id": "bob"}])
        with main.history_connection() as db:
            self.assertEqual(db.execute("SELECT id FROM history").fetchone(), ("legacy",))

    def test_third_upload_rejected_while_two_decode(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier, Event

        entered = Barrier(3, timeout=10)
        release = Event()
        validate = main.validate_image

        def hold(*args):
            entered.wait()
            release.wait(timeout=10)
            return validate(*args)

        def post():
            return self.client.post("/api/upload", files={"file": ("bad.png", b"bad", "image/png")})

        with patch.object(main, "validate_image", hold), ThreadPoolExecutor(2) as pool:
            pending = [pool.submit(post) for _ in range(2)]
            try:
                entered.wait()
                self.assertEqual(self.client.post("/api/predict").status_code, 429)
            finally:
                release.set()
            self.assertEqual([job.result().status_code for job in pending], [415, 415])
        self.assertEqual(post().status_code, 415)
