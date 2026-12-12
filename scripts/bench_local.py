"""Windows local benchmark. Run from project root with python -m scripts.bench_local."""
import hashlib
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path("backend").resolve()))
from app import main
from app.access import Access


def measure():
    with TestClient(main.app, base_url="http://127.0.0.1") as client:
        client.auth = ("bench", "local-test")
        times = []
        for _ in range(10):
            start = perf_counter()
            response = client.post("/api/predict", files={"file": ("sample.jpg", sample, "image/jpeg")})
            response.raise_for_status()
            times.append(1000 * (perf_counter() - start))
        return times


if __name__ == "__main__":
    if hashlib.sha256(main.detector.path.read_bytes()).hexdigest() != (
        "23f727eecda7ce69d5992d9702b2f19f7eedac43d7cad9ae290accc591562a1a"
    ):
        raise SystemExit("Checkpoint berbeda dari laporan evaluasi.")
    sample = min(Path("datasets/raw/cifake/train/REAL").glob("*.jpg")).read_bytes()
    main.app.state.access = Access({"bench": "local-test"})
    with tempfile.TemporaryDirectory() as temp:
        main.HISTORY_DB = Path(temp) / "bench.db"
        main.detector.predict(sample)
        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(measure) for _ in range(2)]
            times = sorted(t for f in futures for t in f.result())
        with main.history_connection() as db:
            assert db.execute("SELECT COUNT(*) FROM account_history").fetchone()[0] == 20
        peak = int(subprocess.check_output(["powershell.exe", "-NoProfile", "-Command",
                                            f"(Get-Process -Id {os.getpid()}).PeakWorkingSet64"]))
        p95 = times[math.ceil(.95 * len(times)) - 1]
        print(main.detector.device, len(times), "p95 ms", round(p95, 2), "peak MiB", round(peak / 2**20))
        if peak >= 2**31 or p95 >= 500:
            raise SystemExit("Anggaran terlampaui")
