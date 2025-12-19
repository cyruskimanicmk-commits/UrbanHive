import hmac
import hashlib


def verify_hmac_signature(secret: str, body: bytes, signature_header: str) -> bool:
    try:
        provided = signature_header.strip()
    except Exception:
        return False
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, provided)


