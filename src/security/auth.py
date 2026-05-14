# src/security/auth.py
"""
JWT-based authentication for the Enterprise RAG API.
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from pydantic import BaseModel
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from config.settings import settings

security = HTTPBearer()


class TokenData(BaseModel):
    email: str
    roles: list[str] = []


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Demo users (in production, use a real database)
DEMO_USERS = {
    "alice.johnson@acme.com": {"password": "finance123", "roles": ["executive", "finance_team"]},
    "bob.chen@acme.com": {"password": "eng123", "roles": ["engineering", "it_ops"]},
    "carol.white@acme.com": {"password": "hr123", "roles": ["hr_admin", "hr_viewer"]},
    "david.kim@acme.com": {"password": "sec123", "roles": ["security_team", "auditor"]},
    "eve.martinez@acme.com": {"password": "prod123", "roles": ["product_team"]},
    "demo.user@acme.com": {"password": "demo123", "roles": ["*"]},
}


def create_access_token(email: str, roles: list[str]) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": email, "roles": roles, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        roles: list = payload.get("roles", [])
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
        return TokenData(email=email, roles=roles)
    except JWTError:
        raise HTTPException(status_code=401, detail="Token expired or invalid")


def authenticate_user(email: str, password: str) -> Optional[dict]:
    user = DEMO_USERS.get(email)
    if user and user["password"] == password:
        return {"email": email, "roles": user["roles"]}
    return None


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> TokenData:
    return verify_token(credentials.credentials)
