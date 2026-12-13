"""AI Detector Phase 2: local REST API and bounded image uploads."""
from contextlib import closing, contextmanager
from .access import Access, LocalAccess
from .detector import detector
from .research import combined, texture
from .provenance import inspect_origin
from .mark import visible_mark
import logging
import sqlite3
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .image_validation import (
    ALLOWED_FORMATS, MAX_DIMENSION, MAX_FILE_BYTES, MAX_PIXELS,
    ImageValidationError, validate_image,
)

# Allow multipart framing in addition to the maximum image size.
MAX_REQUEST_BYTES = MAX_FILE_BYTES + 64 * 1024


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


class UploadBodyLimitMiddleware:
    """Enforce a request-body limit before the multipart parser runs."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if not (scope["type"] == "http" and scope["method"] == "POST" and scope["path"] in {"/api/upload", "/api/predict"}):
            await self.app(scope, receive, send)
            return

        lengths = [v for k, v in scope.get("headers", []) if k.lower() == b"content-length"]
        if lengths:
            try:
                if len(lengths) != 1 or not lengths[0].isdigit():
                    raise ValueError
                declared_length = int(lengths[0])
            except ValueError:
                await error_response(400, "invalid_content_length", "Invalid Content-Length header.")(scope, receive, send)
                return
            if declared_length > MAX_REQUEST_BYTES:
                await error_response(413, "request_too_large", "Upload request exceeds the allowed limit.")(scope, receive, send)
                return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_REQUEST_BYTES:
                await error_response(413, "request_too_large", "Upload request exceeds the allowed limit.")(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                payload = bytes(body)
                body.clear()
                return {"type": "http.request", "body": payload, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


app = FastAPI(title="AI Detector API", description="AI-generated image and video detection system", version="0.1.0")
app.state.access = Access({})
app.add_middleware(UploadBodyLimitMiddleware)
app.add_middleware(LocalAccess)

WEB_ROOT = Path(__file__).resolve().parents[2] / "frontend" / "dist"
WEB_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}


@app.get("/app/", include_in_schema=False)
@app.get("/app/{asset}", include_in_schema=False)
def web_ui(asset: str = "index.html"):
    if asset not in {"index.html", "app.css", "app.js"}:
        return error_response(404, "not_found", "Resource not found.")
    if not (WEB_ROOT / asset).is_file():
        return error_response(503, "frontend_missing", "Jalankan npm run build di frontend.")
    return FileResponse(WEB_ROOT / asset, headers=WEB_HEADERS)


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request: Request, exc: RequestValidationError):
    return error_response(422, "invalid_request", "A valid multipart field named 'file' is required.")


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    messages = {400: "Malformed request.", 404: "Endpoint not found.", 405: "Method not allowed."}
    return JSONResponse(status_code=exc.status_code, headers=exc.headers,
                        content={"error": {"code": f"http_{exc.status_code}",
                                           "message": messages.get(exc.status_code, "Request failed.")}})


@app.get("/")
def root():
    return {"project": "AI Detector", "version": "0.1.0", "status": "running"}


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "backend": "online", "model": "loaded" if detector.model is not None else "not_loaded"}


@app.get("/api/info")
def system_info():
    loaded = detector.model is not None
    readiness = 'loaded' if loaded else ('unchecked' if detector.path.is_file() else 'missing')
    return {"project": "AI Detector", "supported_media": ["image"],
            "supported_formats": list(ALLOWED_FORMATS), "image_validation": "available",
            "image_detection": "unavailable" if readiness == "missing" else "available",
            "model_status": readiness, "video_detection": "planned", "model_loaded": loaded,
            "limits": {"max_file_bytes": MAX_FILE_BYTES, "max_pixels": MAX_PIXELS,
                       "max_dimension": MAX_DIMENSION}}


@app.post("/api/upload")
def upload_image(file: UploadFile = File(...)):
    # Sync endpoint: image decoding runs in the framework's thread pool.
    # Do not use the user-supplied filename as a filesystem path.
    try:
        data = file.file.read(MAX_FILE_BYTES + 1)
        metadata = validate_image(data, file.content_type)
    except ImageValidationError as exc:
        return error_response(exc.status, exc.code, exc.message)
    finally:
        file.file.close()
    return {"status": "validated", "image": metadata,
            "detection": {"status": "not_available", "label": None, "confidence": None},
            "stored": False}


HISTORY_DB = Path(__file__).resolve().parents[2] / 'storage/results/history.sqlite3'

@contextmanager
def history_connection():
    HISTORY_DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(HISTORY_DB, timeout=5)) as db, db:
        db.execute('''CREATE TABLE IF NOT EXISTS account_history (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, created TEXT NOT NULL, result TEXT NOT NULL)''')
        db.execute('CREATE INDEX IF NOT EXISTS recent ON account_history(owner, created DESC, id DESC)')
        yield db


@app.post('/api/predict')
def predict_image(request: Request, file: UploadFile = File(...), compare_texture: bool = False,
                  compare_combined: bool = False):
    try:
        data = file.file.read(MAX_FILE_BYTES + 1)
        metadata = validate_image(data, file.content_type)
    except ImageValidationError as exc:
        return error_response(exc.status, exc.code, exc.message)
    finally:
        file.file.close()
    if compare_texture and compare_combined:
        return error_response(400, "comparison_conflict", "Choose one comparison model.")
    try:
        result = detector.predict(data)
    except Exception:
        logging.exception('Inference failed')
        return error_response(503, 'inference_unavailable', 'Model unavailable or inference failed.')
    result = {**result, "provenance": inspect_origin(data, metadata["format"]),
              "corner_mark": visible_mark(data)}
    if compare_texture or compare_combined:
        try:
            result = {**result, "research": (combined if compare_combined else texture).predict(data)}
        except Exception:
            logging.exception("Research comparison failed")
            return error_response(503, "research_unavailable", "Research model unavailable.")
    entry = {'id':str(uuid.uuid4()), 'created_at':datetime.now(timezone.utc).isoformat(), 'image':metadata, 'detection':result}
    try:
        owner = request.state.owner
        with history_connection() as db:
            db.execute('INSERT INTO account_history VALUES (?,?,?,?)',
                       (entry['id'], owner, entry['created_at'], json.dumps(entry, allow_nan=False)))
            db.execute('''DELETE FROM account_history WHERE id IN (
                SELECT id FROM account_history WHERE owner=? ORDER BY created DESC, id DESC
                LIMIT -1 OFFSET 100)''', (owner,))
    except (OSError, sqlite3.Error):
        logging.exception('History storage failed')
        return error_response(503, 'storage_unavailable', 'Result storage unavailable.')
    return {'status':'completed', **entry, 'stored':True, 'image_stored':False}

@app.get('/api/history')
def history(request: Request):
    try:
        with history_connection() as db:
            rows = db.execute('''SELECT result FROM account_history WHERE owner=?
                               ORDER BY created DESC, id DESC LIMIT 100''', (request.state.owner,)).fetchall()
        return {'items':[json.loads(r[0]) for r in rows]}
    except (OSError, sqlite3.Error):
        return error_response(503, 'storage_unavailable', 'Result storage unavailable.')


@app.delete('/api/history')
def clear_history(request: Request):
    try:
        with history_connection() as db:
            count = db.execute('DELETE FROM account_history WHERE owner=?', (request.state.owner,)).rowcount
        return {'deleted': count}
    except (OSError, sqlite3.Error):
        return error_response(503, 'storage_unavailable', 'Result storage unavailable.')
