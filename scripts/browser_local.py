"""Run npm run test:browser from frontend with Chrome and trusted local weights."""
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
from threading import Thread

import uvicorn

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from app import main
from app.access import Access


if __name__ == "__main__":
    if hashlib.sha256(main.detector.path.read_bytes()).hexdigest() != (
        "23f727eecda7ce69d5992d9702b2f19f7eedac43d7cad9ae290accc591562a1a"
    ):
        raise SystemExit("Checkpoint berbeda dari laporan evaluasi.")
    sample = min((root / "datasets/raw/cifake/train/REAL").glob("*.jpg"))
    password = secrets.token_urlsafe(24)
    main.app.state.access = Access({"browser": password})
    with tempfile.TemporaryDirectory() as temp, socket.socket() as sock:
        main.HISTORY_DB = Path(temp) / "browser.db"
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(main.app, access_log=False, proxy_headers=False))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]})
        thread.start()
        try:
            subprocess.run(["node", "browser.mjs"], cwd=root / "frontend", check=True,
                           env=dict(os.environ, TEST_PASSWORD=password, TEST_IMAGE=str(sample),
                                    TEST_AI=str(root / "datasets/raw/phase8/nanobanana/p001.png"),
                                    TEST_API=f"http://127.0.0.1:{port}"), timeout=120)
        finally:
            server.should_exit = True
            thread.join()
