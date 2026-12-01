import os
import time
from functools import lru_cache

import jwt
from fastapi import HTTPException


def verify_bearer(authorization: str | None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    issuer = os.getenv("SUPABASE_JWT_ISSUER", "")
    audience = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated")
    jwks_url = os.getenv("SUPABASE_JWKS_URL", "")
    try:
        if jwks_url:
            signing_key = jwt.PyJWKClient(jwks_url).get_signing_key_from_jwt(token)
            claims = jwt.decode(token, signing_key.key, algorithms=["RS256", "ES256"], audience=audience, issuer=issuer or None)
        else:
            secret = os.getenv("SUPABASE_JWT_SECRET")
            if not secret:
                raise HTTPException(status_code=401, detail="JWT verification is not configured")
            claims = jwt.decode(token, secret, algorithms=["HS256"], audience=audience, issuer=issuer or None)
    except HTTPException:
        raise
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    sub = claims.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token has no subject")
    return claims
