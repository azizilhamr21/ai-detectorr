"""AI Detector Phase 2: local REST API and bounded image uploads."""
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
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
        if not (scope["type"] == "http" and scope["method"] == "POST" and scope["path"] == "/api/upload"):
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
app.add_middleware(UploadBodyLimitMiddleware)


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
    return {"status": "healthy", "backend": "online", "model": "not_loaded"}


@app.get("/api/info")
def system_info():
    return {"project": "AI Detector", "supported_media": ["image"],
            "supported_formats": list(ALLOWED_FORMATS), "image_validation": "available",
            "image_detection": "in_development", "video_detection": "planned", "model_loaded": False,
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
