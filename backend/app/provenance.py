"""C2PA tertanam. Tidak mengunduh manifest atau mempercayai identitas penerbit."""
from io import BytesIO

AI_SOURCES = {
    f"{scheme}://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
    for scheme in ("http", "https")
}
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def declares_ai(assertions):
    for assertion in assertions:
        if assertion.get("label") not in ("c2pa.actions", "c2pa.actions.v2"):
            continue
        for item in assertion.get("data", {}).get("actions", []):
            if (item.get("action") in ("c2pa.created", "c2pa.edited") and
                    item.get("digitalSourceType") in AI_SOURCES):
                return True
    return False


def inspect_origin(data, fmt):
    # Skip the native reader for ordinary uploads without a JUMBF manifest.
    if b"jumdc2pa" not in data:
        return "no_declaration"
    try:
        import c2pa
    except (ImportError, OSError):
        return "unavailable"
    settings = {"verify": {"remote_manifest_fetch": False, "ocsp_fetch": False,
                           "verify_after_reading": True, "verify_trust": False}}
    try:
        with c2pa.Context.from_dict(settings) as context:
            with c2pa.Reader(MIME[fmt], BytesIO(data), context=context) as reader:
                if not reader.is_embedded() or reader.get_validation_state() not in ("Valid", "Trusted"):
                    return "unverified"
                active = reader.get_validation_results()["activeManifest"]
                codes = {entry["code"] for entry in active["success"]}
                if active.get("failure") or not {"claimSignature.validated", "assertion.dataHash.match"} <= codes:
                    return "unverified"
                assertions = reader.get_active_manifest()["assertions"]
                return "ai_declared" if declares_ai(assertions) else "no_declaration"
    except Exception:
        # A malformed manifest must not prevent independent pixel inference.
        return "unverified"
