"""Password hashing (PBKDF2) and HS256 JWTs, implemented on the standard library
so the auth behaviour is fully visible and dependency-light."""
import base64, hashlib, hmac, json, os, time

SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-in-production")
TOKEN_TTL_SECONDS = 24 * 3600

def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()

def verify_password(password, stored):
    try:
        salt_b64, _ = stored.split("$", 1)
        return hmac.compare_digest(hash_password(password, base64.b64decode(salt_b64)), stored)
    except Exception:
        return False

def _b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def create_token(user):
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user["id"], "email": user["email"], "role": user["role"],
               "exp": int(time.time()) + TOKEN_TTL_SECONDS}
    signing_input = _b64url(json.dumps(header).encode()) + "." + _b64url(json.dumps(payload).encode())
    signature = hmac.new(SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + _b64url(signature)

def decode_token(token):
    """Returns payload dict, or None for any invalid/expired token."""
    try:
        signing_input, signature = token.rsplit(".", 1)
        expected = _b64url(hmac.new(SECRET.encode(), signing_input.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        payload_b64 = signing_input.split(".")[1]
        payload = json.loads(base64.urlsafe_b64decode(payload_b64 + "=" * (-len(payload_b64) % 4)))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None
