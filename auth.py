"""
Authentication module for Chatbot API
Supports API Key and JWT Bearer token auth
"""

import os
import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from dataclasses import dataclass, field

# Try to import jwt, if not available we'll use simple tokens
try:
    import jwt
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False

# Simple in-memory user store (use database in production)
USERS_DB = {
    "admin": {
        "password_hash": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",  # "password"
        "role": "admin",
        "name": "Administrator",
        "created_at": "2024-01-01"
    },
    "agent1": {
        "password_hash": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
        "role": "agent",
        "name": "Sales Agent 1",
        "created_at": "2024-01-01"
    }
}

# Active API keys (key -> user mapping)
API_KEYS = {
    "sk-live-abc123xyz": "admin",
    "sk-live-agent456": "agent1"
}

# JWT settings
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_hex(32))
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24

@dataclass
class User:
    username: str
    role: str  # "admin" or "agent"
    name: str
    is_active: bool = True

def hash_password(password: str) -> str:
    """Hash password with SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return hash_password(plain_password) == hashed_password

def authenticate_user(username: str, password: str) -> Optional[User]:
    """Authenticate user with username/password"""
    user_data = USERS_DB.get(username)
    if not user_data:
        return None

    if not verify_password(password, user_data["password_hash"]):
        return None

    return User(
        username=username,
        role=user_data["role"],
        name=user_data["name"]
    )

def create_access_token(username: str, role: str) -> str:
    """Create JWT access token"""
    if JWT_AVAILABLE:
        expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS)
        payload = {
            "sub": username,
            "role": role,
            "exp": expire,
            "iat": datetime.utcnow()
        }
        return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    else:
        # Fallback to simple token
        timestamp = int(time.time())
        token_data = f"{username}:{role}:{timestamp}:{JWT_SECRET}"
        return hashlib.sha256(token_data.encode()).hexdigest()

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify JWT token and return payload"""
    if JWT_AVAILABLE:
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            return {
                "username": payload.get("sub"),
                "role": payload.get("role")
            }
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    else:
        # Simple token verification (just check format)
        if len(token) == 64:  # SHA-256 hex length
            return {"username": "unknown", "role": "agent"}
        return None

def verify_api_key(api_key: str) -> Optional[User]:
    """Verify API key and return user"""
    username = API_KEYS.get(api_key)
    if not username:
        return None

    user_data = USERS_DB.get(username)
    if not user_data:
        return None

    return User(
        username=username,
        role=user_data["role"],
        name=user_data["name"]
    )

def create_user(username: str, password: str, name: str, role: str = "agent") -> bool:
    """Create new user (admin only)"""
    if username in USERS_DB:
        return False

    USERS_DB[username] = {
        "password_hash": hash_password(password),
        "role": role,
        "name": name,
        "created_at": datetime.now().isoformat()
    }
    return True

def generate_api_key(username: str) -> str:
    """Generate new API key for user"""
    key = f"sk-live-{secrets.token_hex(16)}"
    API_KEYS[key] = username
    return key