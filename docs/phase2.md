# Phase 2 — Backend

Local API only. Start from `backend` with `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001`.

Endpoints: `GET /`, `GET /api/health`, `GET /api/info`, `GET /docs`, `POST /api/upload` (multipart field `file`).

Uploads accept static JPEG, PNG and WEBP, with a 10 MiB file limit, 20 million pixels and maximum side 8192. The multipart request limit is 10 MiB + 64 KiB. Validation checks detected image format, MIME consistency, dimensions, integrity and decoding. The submitted filename is never used as a path. No permanent image storage or AI prediction is performed. The framework may temporarily spool uploads to disk; configure TEMP/TMP to Drive D before starting the server. The request limit is per request, not a concurrency limit.

Install the test dependency `python -m pip install httpx` in the existing backend virtual environment. From the project root run `python -m unittest discover -s tests -p test_phase2.py -v`. A successful run is expected to report 23 tests. `python -m pip check` checks dependency consistency, not security vulnerabilities.

Not production-ready: no authentication, rate limiting, global concurrency limits or external security audit. Model loading and prediction are deferred. Do not expose the server publicly.
